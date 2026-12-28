"""Pack editable object geometry and sparse bone motion. Source frames never ship."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial.transform import Rotation

from complete import complete
from paths import CACHE, ROOT, observations
from surfaces import shell, fill_static
from loft import lathe
from register import registered, project, raster, read_glb, metric_fit
from rig import identify,rigid_section,fruit_faces
from scipy.spatial import cKDTree
from gaze import inspect_eyes
from face import eyelid,split_jaw,cavity,jaw_motion,mouth_lining
from tracking import camera_and_tracks, estimate_depth, intrinsics, skeleton, unproject, tracks, sample

S = np.diag([1.,-1.,-1.])


class Binary:
    def __init__(self):
        self.result=bytearray()

    def write(self, data, dtype):
        array=np.asarray(data,dtype=dtype).ravel()
        while len(self.result)%4:
            self.result.append(0)
        start=len(self.result)
        self.result.extend(array.tobytes())
        return [start,len(array)]


def area_filter(mask,threshold):
    count,idx,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    good=stats[:,cv2.CC_STAT_AREA]>=threshold
    good[0]=False
    return good[idx]


def split_parts(config,masks):
    parts=[]
    taken=np.zeros_like(next(iter(masks.values())))
    for name,box,*_ in config["parts"]:
        part=masks[name]
        # Arbitrary shot authors can prescribe true internal joint and paint contours.
        for edit in config.get("edits",{}).get(name,[]):
            poly=np.asarray(edit[1],np.int32)
            work=part.astype(np.uint8)
            cv2.fillPoly(work,[poly],int(edit[0]=="add"))
            part=work.astype(bool)
        if name in config.get("largest",[]):
            _,connected,sizes,_=cv2.connectedComponentsWithStats(part.astype(np.uint8))
            if len(sizes)>1:part=connected==(1+np.argmax(sizes[1:,cv2.CC_STAT_AREA]))
        visible=area_filter(part & ~taken,12)
        if visible.sum()<15:
            continue
        taken |= visible
        parts.append((name,visible))
    return parts


def background_geometry(rgb,depth,parts,config,images,frames,K,cache):
    occupied=np.logical_or.reduce([p for _,p in parts])
    # A support hull prevents small unlabelled toes, calyces and subpixel fringes from
    # becoming stationary copies of moving surfaces in the environment's paint.
    hull=occupied.astype(np.uint8)
    for n,m in parts:
        if n in ("courier","head","berry","near-berry","ground-berry","near-hindleg","near-foreleg","snail"):
            points=cv2.findNonZero(m.astype(np.uint8))
            if points is not None:cv2.fillConvexPoly(hull,cv2.convexHull(points),1)
    padded=cv2.dilate(hull,np.ones((9,9),np.uint8)).astype(bool)
    paint,z=fill_static(rgb,depth,padded)
    h,w=depth.shape
    # Recover the low-frequency illumination field by solving inside the whole
    # occlusion at a coarse scale. Supply texture from the neighboring material.
    low=cv2.resize(rgb,(max(1,w//8),max(1,h//8)),interpolation=cv2.INTER_AREA)
    hole=cv2.resize(padded.astype(np.uint8),(low.shape[1],low.shape[0]),interpolation=cv2.INTER_AREA)
    low=cv2.inpaint(low,hole,4,cv2.INPAINT_NS)
    smooth=cv2.resize(low,(w,h),interpolation=cv2.INTER_CUBIC)
    detail=paint.astype(float)-cv2.GaussianBlur(paint,(0,0),5).astype(float)
    inferred=np.uint8(np.clip(smooth+detail*.36,0,255))
    dist=cv2.distanceTransform(padded.astype(np.uint8),cv2.DIST_L2,3)
    mix=np.minimum(1,dist/8)[...,None]
    paint=np.uint8(paint*(1-mix)+inferred*mix)
    actor_clean=cache/f"clean-actor-{config['key']}.png"
    cached=cache/f"clean-stage-{config['key']}.png"
    if not cached.is_file() or not actor_clean.is_file():
        actors=np.zeros_like(padded,dtype=np.uint8)
        foliage=np.zeros_like(actors);log=np.zeros_like(actors)
        for n,m in parts:
            if n=="moss-covered-log":log[m]=1
            elif n.startswith(("east-","west-")):foliage[m]=1
            else:actors[m]=1
        # Keep concealed gaps between the limbs as a single clearance in the landscape.
        actors=cv2.morphologyEx(actors,cv2.MORPH_CLOSE,np.ones((17,17),'u1'))
        def grow(m,r):return cv2.dilate(m,np.ones((r,r),'u1'))>0
        no_actors=complete(rgb,[grow(actors,13)])
        if no_actors is not None:
            Image.fromarray(no_actors).save(actor_clean)
            inferred=complete(no_actors,[grow(foliage,11),grow(log,13)]) if not cached.is_file() else None
        else: inferred=None
        if inferred is not None: Image.fromarray(inferred).save(cached)
    if cached.is_file():
        clean=np.array(Image.open(cached).convert("RGB"))
        paint[padded]=clean[padded]
    # A vertical profile fixes the floor/canopy gauge. Smooth the hidden depth and
    # prevent boundary mixtures from introducing spikes into the empty forest.
    row=[]
    for y in range(h):
        visible=~padded[y]
        row.append(np.median(depth[y,visible]) if visible.any() else np.median(depth[y]))
    row=cv2.GaussianBlur(np.float32(row)[:,None],(1,0),sigmaY=8,sigmaX=1)
    z=np.clip(cv2.GaussianBlur(z,(0,0),4),row*.83,row*1.17)
    if config.get("woodland"):
        # Survey the floor as a continuous physical surface at the fitted camera height.
        # The woodland beyond it occupies its own deep layer; the smooth join is distant.
        yy,xx=np.mgrid[:h,:w]
        camera_height=1.23
        ground=camera_height*K[1,1]/np.maximum(1,yy-K[1,2])
        canopy=np.clip(cv2.GaussianBlur(z,(0,0),23),10.2,16.2)
        z=(ground**(-9)+canopy**(-9))**(-1/9)
        z=z.astype('f')
    ix=np.argwhere(padded)
    sample_xy=ix[:,::-1]
    xyz=unproject(sample_xy,z[ix[:,0],ix[:,1]],K)
    filled=np.zeros(len(xyz),bool)
    for t in sorted(frames,key=lambda t: abs(t-config["key"])):
        if t==config["key"]: continue
        file=cache/f"{t:04}-masks.npz"
        if not file.exists(): continue
        target_masks=np.load(file)
        excluded=np.logical_or.reduce([target_masks[n] for n in target_masks.files])
        target_hull=excluded.astype(np.uint8)
        for n in ("courier","head","berry","near-berry","ground-berry","snail"):
            if n in target_masks:
                pixels=cv2.findNonZero(target_masks[n].astype(np.uint8))
                if pixels is not None:cv2.fillConvexPoly(target_hull,cv2.convexHull(pixels),1)
        for manual in config.get("solids",[]):
            cv2.fillPoly(target_hull,[np.array(manual["contour"],np.int32)],1)
        excluded=cv2.dilate(target_hull,np.ones((13,13),np.uint8))>0
        f=frames[t];cam=xyz@f["rot"].T+f["trans"]
        project=cam[:,:2]/cam[:,2,None]*np.diag(K)[:2]+K[:2,2]
        pixels=np.rint(project).astype(int)
        valid=(pixels[:,0]>=0)&(pixels[:,0]<w)&(pixels[:,1]>=0)&(pixels[:,1]<h)&~filled
        pixels[:,0]=pixels[:,0].clip(0,w-1);pixels[:,1]=pixels[:,1].clip(0,h-1)
        valid &= ~excluded[pixels[:,1],pixels[:,0]]
        colors=images[t][pixels[:,1],pixels[:,0]]
        good=ix[valid]
        # Soft confidence at an exposure boundary avoids copying a fragment of a moving object.
        measured=colors[valid].astype(float)
        baseline=paint[good[:,0],good[:,1]].astype(float)
        confidence=.9*np.exp(-(np.abs(measured-baseline).mean(axis=1)/55)**2)
        paint[good[:,0],good[:,1]]=np.uint8(baseline+(measured-baseline)*confidence[:,None])
        filled|=valid
    # Extend the floor and far woodland laterally as measured curved terrain. The
    # return uses a separate patch of the same material, laid continuously in world space.
    ex=max(24,w//2);ey=max(12,h//6)
    outer=cv2.copyMakeBorder(paint,ey,ey,ex,ex,cv2.BORDER_REFLECT)
    depth_ext=cv2.copyMakeBorder(z,ey,ey,ex,ex,cv2.BORDER_REPLICATE)
    # Continue ground height through the near edge of the measured view.
    # Constant optical depth here would form a vertical wall on a downward orbit.
    for j in range(ey):
        source_row=h-1; actual_row=h+j
        depth_ext[ey+h+j]=depth_ext[ey+h-1]*(source_row-K[1,2])/(actual_row-K[1,2])
    if 'terrain' in config: terrain=config['terrain']
    else: terrain=[["woodland-terrain",0,1]]
    solids=[]
    for j,(name,low,high) in enumerate(terrain):
        mask=np.zeros(outer.shape[:2],bool)
        start=0 if j==0 else round(low*h)+ey
        stop=len(mask) if j==len(terrain)-1 else round(high*h)+ey+1
        mask[start:stop]=True
        solids.append((name,mask,outer,depth_ext,"environment",True,[ex,ey]))
    return solids


def build(slug,shot,prompts_only=False):
    source=observations(slug)
    key=shot["key"];start,end=shot["start"],shot["end"]
    cache=CACHE/slug
    out=ROOT/"portfolio/realtime/data"/slug/str(key)
    out.mkdir(exist_ok=True,parents=True)
    images={};raw={}
    for f in sorted(source):
        if not start<=f<end or f in shot.get('exclude',[]): continue
        dep=cache/f"{f:04}-depth.npy"
        if not dep.exists(): continue
        rgb=np.array(Image.open(source[f]).convert("RGB"))
        if end==240 and f>226:
            rgb=np.uint8(np.clip(rgb.astype(float)*(14/(240-f)),0,255))
        if start==0 and 0<f<5:
            rgb=np.uint8(np.clip(rgb.astype(float)*5/f,0,255))
        raw[f]=np.load(dep).astype(np.float32)
        images[f]=rgb
    if key not in images: raise ValueError(f"Missing calibration {key}")
    ref=images[key]; h,w=ref.shape[:2]
    lo,hi=np.percentile(raw[key],[2,98])
    depths={f:estimate_depth(d,lo,hi) for f,d in raw.items()}
    del raw
    masks=dict(np.load(cache/f"{key:04}-masks.npz"))
    if "shelter" in masks:
        hsv=cv2.cvtColor(ref,cv2.COLOR_RGB2HSV)
        leaf=(hsv[:,:,0]<103) & (hsv[:,:,0]>44)
        leaf |= (hsv[:,:,2]<52) & (hsv[:,:,1]<200)
        near=cv2.dilate(leaf.astype("u1"),np.ones((3,3),"u1"))>0
        seeds=leaf | (ref[:,:,1]>116) | (near & (hsv[:,:,2]>125))
        seeds=cv2.morphologyEx(seeds.astype("u1"),cv2.MORPH_CLOSE,np.ones((3,3),"u1"))>0
        masks["shelter"] &= seeds
    parts=split_parts(shot,masks)
    decomposed=[]
    for name,m in parts:
        if name=="head" and "mouth" in shot:
            m,jaw=split_jaw(m,shot["mouth"])
            decomposed.append(("lower-jaw",jaw))
        if "berry" in name:
            green=m & (ref[:,:,1].astype(float)>ref[:,:,0]*.88)
            if green.sum()>30:
                decomposed.append((name+"-calyx",green))
                m=m&~green
        decomposed.append((name,m))
    parts=decomposed
    for manual in shot.get("solids",[]):
        m=np.zeros((h,w),np.uint8)
        cv2.fillPoly(m,[np.array(manual["contour"],np.int32)],1)
        if manual.get("behind"):
            for _,v in parts:m[v]=0
        parts.append((manual["name"],m.astype(bool)))
    is_static=lambda name: name in shot.get("static",[]) or name.startswith(("west-","east-","ground-"))
    mov=np.logical_or.reduce([p for n,p in parts if not is_static(n)])
    K=intrinsics(w,h,shot["fov"])
    xy,world,frames=camera_and_tracks(images,depths,key,cv2.dilate(mov.astype('uint8'),np.ones((9,9),np.uint8)),K)
    prompts={}
    for t,f in sorted(frames.items()):
        if t==key or (t not in (min(frames),max(frames)) and t%8!=0): continue
        moved=[]
        for name,mask in parts:
            ix=(mask[xy[:,1].astype(int),xy[:,0].astype(int)] & f["valid"])
            if ix.sum()<3: continue
            d=f["pixels"][ix]-xy[ix]
            shift=np.median(d,axis=0)
            bx,by,bw,bh=cv2.boundingRect(mask.astype(np.uint8))
            box=np.array([bx,by,bx+bw,by+bh])+np.tile(shift,2)
            moved.append([name,np.rint(box).astype(int).tolist()])
        prompts[t]=moved
    (cache/f"{key:04}-prompts.json").write_text(json.dumps(prompts))
    if prompts_only:return
    cameras=[]
    for t,f in sorted(frames.items()):
        r,tr=f['rot'],f['trans']
        pos=S@(-r.T@tr)
        quat=Rotation.from_matrix(S@r.T@S).as_quat()
        cameras.append([t,*np.round(pos,7),*np.round(quat,7)])
    focus=shot["focus"]
    target = S @ unproject(np.array([focus]),np.array([depths[key][focus[1],focus[0]]]),K)[0]
    pack=Binary()
    meta={"key":key,"start":start,"end":end,"width":w,"height":h,"fov":shot["fov"],
          "target":target.tolist(),"cameras":cameras,"objects":[],"version":1}
    solids=background_geometry(ref,depths[key],parts,shot,images,frames,K,cache)
    for name,m in parts:
        if name=="moss-covered-log" and (cache/f"clean-actor-{key}.png").exists():
            m=np.zeros_like(m,dtype=np.uint8)
            manual=next(s for s in shot["solids"] if s["name"]==name)
            cv2.fillPoly(m,[np.array(manual["contour"],np.int32)],1)
            clean_log=np.array(Image.open(cache/f"clean-actor-{key}.png").convert("RGB"))
            solids.append((name,m.astype(bool),clean_log,depths[key],"object",True,[0,0]))
            continue
        if name in ("near-eye","far-eye") and "blink" in shot:
            solids.append((name+"-lid",m,ref,depths[key],"lid",False,[0,0]))
        if name=="lower-jaw":
            solids.append(("mouth-interior",m,ref,depths[key],"cavity",False,[0,0]))
        solids.append((name,m,ref,depths[key],"object",is_static(name),[0,0]))
    extra={}
    embedded=None
    # One connected generated mesh carries the unseen body and far limbs. At each
    # observed surface, the graph binds to that point's actual registered 3D depth.
    if "hero" in shot:
        obj=shot["hero"]; model=cache/"inputs"/obj["model"]
        folder=cache/f"pixal-{key}-{model.stem}"
        mask=np.logical_or.reduce([m for n,m in parts if n in obj["parts"]])
        if not (folder/"mesh.npz").exists():
            generated=registered(model,ref,mask,depths[key],K,folder)
            np.savez_compressed(folder/"mesh.npz",**{n:v for n,v in generated.items() if n!="paint"})
        generated=dict(np.load(folder/"mesh.npz"))
        generated["paint"]=np.array(Image.open(folder/"registered-material.webp").convert("RGB"))
        generated["vertices"]=metric_fit(generated["vertices"],generated["faces"],mask,depths[key],K)
        actual_z,face_ids,_=raster(project(generated["vertices"],K),generated["vertices"][:,2],
                                   generated["faces"],h,w)
        eligible=mask & (face_ids>=0)
        gx,gy=xy[:,0].astype(int),xy[:,1].astype(int)
        true_z=np.where(eligible[gy,gx],actual_z[gy,gx],depths[key][gy,gx])
        body_rest=unproject(xy,true_z,K)
        labels=np.zeros((h,w),np.int16)
        for part_id,(n,m) in enumerate(parts):
            if n in obj["parts"]:labels[m]=part_id+1
        solids=[item for item in solids if item[0] not in obj["parts"] and item[0]!="mouth-interior"]
        solids.append(("courier-model",eligible,ref,depths[key],"registered",False,[0,0]))
        embedded=(generated,body_rest,labels)
        if "eyes" in shot:
            meta["eyes"]=inspect_eyes(shot["eyes"],images,frames,xy,actual_z,K,S,masks)
        if "gape" in shot:
            jaw=next(m for n,m in parts if n=="lower-jaw")
            head=masks["head"]
            generated["closed"]=jaw_motion(generated["vertices"],K,shot["mouth"],head,shot["gape"]["pixels"])
            solids.append(("mouth-vault",jaw,ref,actual_z,"vault",False,[0,0]))
    arm=shot.get("arm",{})
    if arm and arm.get("include",True):
        other=arm["frame"];m=np.load(cache/f"{other:04}-arm.npy")
        f=frames[other]
        w_ref=(unproject(xy,sample(depths[other],xy)[:,0],K)-f["trans"])@f["rot"]
        obs={}
        for t,(pixels,valid) in tracks(images,other,xy).items():
            camera_pose=frames[t]
            zvals=sample(depths[t],pixels)[:,0]
            obs[t]={**camera_pose,"pixels":pixels,"valid":valid,"z":zvals,
                    "world":(unproject(pixels,zvals,K)-camera_pose["trans"])@camera_pose["rot"]}
        extra["far-arm"]=(other,w_ref,obs)
        solids.append(("far-arm",m,images[other],depths[other],"object",False,[0,0]))
    for name,mask,img,dep,kind,fixed,offset in solids:
        properties=shot.get('materials',{}).get(name,{})
        thickness=properties.get('thickness',.22 if "fern" in name or name=="shelter" else 1.0)
        spacing=properties.get('spacing',8 if kind=="environment" else 4)
        lens=K.copy();lens[:2,2]+=offset
        shape=properties.get("shape")
        if kind=="registered":
            geometry=embedded[0]
        elif kind=="vault":
            geometry=mouth_lining(dep,lens,shot["mouth"],shot["gape"]["pixels"],mask)
        elif kind=="lid":
            geometry=eyelid(mask,img,dep,lens,shot["materials"][name[:-4]]["depthOffset"])
        elif kind=="cavity":
            geometry=cavity(mask,img,dep,lens)
        elif shape=="log":
            transposed=lens.copy();transposed[:2,2]=lens[:2,2][::-1]
            geometry=lathe(mask.T,img.transpose(1,0,2),dep.T,transposed,shape)
            geometry["vertices"]=geometry["vertices"][:,[1,0,2]]
            geometry["faces"]=geometry["faces"][:,::-1]
        elif shape:
            geometry=lathe(mask,img,dep,lens,shape)
        else:
            geometry=shell(mask,img,dep,lens,kind,thickness,spacing)
        if geometry is None: continue
        verts=geometry["vertices"]
        if "depthOffset" in properties:
            verts *= (1+properties["depthOffset"]/verts[:,2,None])
        fit_key,rest,tracked=extra.get(name,(key,world,frames))
        if name in extra:
            basecam=frames[fit_key]
            verts=(verts-basecam["trans"])@basecam["rot"]
        faces=geometry["faces"];uv=geometry["uvs"]
        groups=[]
        if kind=="registered":
            sk=skeleton(verts,xy,embedded[1],tracked,mask,False,geometry['centre'],fit_key,embedded[2],world)
            part_label=identify(geometry,xy,embedded[1],embedded[2],mask)
            lf=part_label[faces]
            by_face=np.where(lf[:,1]==lf[:,2],lf[:,1],lf[:,0])
            names={i+1:n for i,(n,m) in enumerate(parts)}
            rigid_ids=[i for i,n in names.items() if n in ("berry","near-berry","berry-calyx","near-berry-calyx")]
            region=np.isin(embedded[2],rigid_ids)
            held=fruit_faces(geometry,read_glb(model)[-1],region,K) if region.any() else np.zeros(len(faces),bool)
            if held.any():
                # Preserve continuous, independently driven anatomy on the released side
                # of the contact even when red fruit previously occupied that position.
                body=np.flatnonzero(~np.isin(sk["nodeLabels"],rigid_ids))
                ds,idx=cKDTree(sk["nodes"][body]).query(verts,k=min(4,len(body)))
                sk["near"]=body[idx]
                weights=1/np.maximum(.035,ds)**3;sk["weights"]=weights/weights.sum(axis=1,keepdims=True)
                by_face[held]=rigid_ids[0]
            verts,faces,uv,_=rigid_section(sk,held,~held,verts,faces,uv,xy,embedded[1],frames,K,region,fit_key)
            order=np.argsort(by_face,kind="stable");faces=faces[order]
            for i in np.unique(by_face):
                group=np.flatnonzero(by_face[order]==i)
                groups.append({"name":names.get(i,"body"),"start":int(group[0])*3,"count":len(group)*3})
        else:
            sk=skeleton(verts,xy,rest,tracked,mask,fixed,geometry['centre'],fit_key)
        surf={"name":name,"fixed":bool(fixed),"kind":kind,"roughness":properties.get("roughness",.7),
              "metalness":properties.get("metalness",0.),"vertices":pack.write(verts@S,'<f4'),
              "uv":pack.write(np.rint(uv*65535),'<u2'),"triangles":pack.write(faces,'<u4')}
        if groups:surf["groups"]=groups
        if "closed" in geometry:
            surf["morph"]={"offset":pack.write((geometry["closed"]-verts)@S,"<f4"),"keys":shot["blink"] if kind=="lid" else shot["gape"]["keys"]}
        if name=="moss-covered-log":
            soil=np.asarray(Image.open(cache/f"clean-stage-{key}.png").convert("RGB")) if (cache/f"clean-stage-{key}.png").is_file() else ref
            patch=soil[round(h*.79):round(h*.96),round(w*.18):round(w*.32)]
            # Mirrored edges match in both axes; the coarse grain integrates into the forest floor.
            tile=np.vstack([np.hstack([patch,patch[:,::-1]]),np.hstack([patch[::-1],patch[::-1,::-1]])])
            Image.fromarray(tile).save(out/"soil.webp",quality=90)
            # A band of distant defocused forest colors wraps the far enclosure.
            # Near subjects and their occluded material islands have already been removed.
            pano=soil[:round(h*.61)]
            pano=cv2.GaussianBlur(pano,(0,0),5)
            panoramic=np.hstack([pano,pano[:,::-1],pano,pano[:,::-1]])
            Image.fromarray(cv2.resize(panoramic,(1536,280),interpolation=cv2.INTER_AREA)).save(out/"woods.webp",quality=87)
            actual,tri_id,_=raster(project(verts,K),verts[:,2],faces,h,w)
            yy,xx=np.mgrid[:h,:w]
            zone=(tri_id>=0)&(yy<h*.79)&(img[:,:,1]>img[:,:,0]*.77)&(img[:,:,1]>img[:,:,2]*1.3)
            candidates=np.argwhere(zone)
            rng=np.random.default_rng(42)
            moss=[]
            if len(candidates):
                hits=candidates[rng.choice(len(candidates),min(720,len(candidates)),replace=False)]
                xyz=unproject(hits[:,::-1],actual[hits[:,0],hits[:,1]],K)@S
                tint=img[hits[:,0],hits[:,1]]
                for pt,rgb_ in zip(xyz,tint):moss.append([*np.round(pt,4),*map(int,rgb_),round(float(rng.uniform(.010,.022)),4)])
            meta["dressing"]={"moss":moss}
        if sk:
            # Convert CV camera axes to Three basis for bone translations and rotations.
            keys=np.array(sk['keys'])
            data=keys[:,1:].reshape(len(keys),-1,7)
            data[:,:,:3]*=[1,-1,-1]
            data[:,:,3:6]*=[1,-1,-1]
            surf['skin']={"nodes":pack.write(sk["nodes"]@S,'<f4'),"near":pack.write(sk["near"],'u1'),
                          "weights":pack.write(np.rint(sk["weights"]*255),'u1'),"stride":sk["near"].shape[1],
                          "times":keys[:,0].astype(int).tolist(),"poses":pack.write(data,'<f4')}
        path=name+".webp"
        Image.fromarray(geometry["paint"]).save(out/path,quality=94,method=5)
        surf["albedo"]=path
        meta["objects"].append(surf)
    (out/"mesh.bin").write_bytes(pack.result)
    (out/"shot.json").write_text(json.dumps(meta,separators=(',',':')),encoding="utf8")
    print(slug,key,len(meta["objects"]),"surfaces",len(cameras),"camera samples",len(pack.result),"geometry bytes",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("slug");p.add_argument("--key",type=int)
    p.add_argument("--prompts-only",action="store_true")
    args=p.parse_args()
    for shot in json.loads((Path(__file__).parent/f"{args.slug}.json").read_text(encoding="utf-8-sig")):
        if args.key is None or shot["key"]==args.key:
            build(args.slug,shot,args.prompts_only)
