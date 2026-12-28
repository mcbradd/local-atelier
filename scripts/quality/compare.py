"""Native registered source comparison. See docs/real-time-validation.md."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

FILMS = {
    "forest-delivery": (912, 608, 240, 16), "last-orders": (912, 608, 240, 16),
    "contour": (912, 608, 240, 16), "still-water": (960, 544, 240, 16),
    "salt-circuit": (1280, 720, 447, 24),
}
CATEGORIES = ("models", "effects", "physics", "camera control", "lighting", "sound")
LIMIT = 5.0


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def row(category, name, frame, delta, scale, units, reason=None):
    require(category in (*CATEGORIES, "registered image", "motion"), "Unknown category")
    require(np.isfinite(scale) and scale > 0, f"Invalid reference scale for {name}")
    if reason is None:
        require(np.isfinite(delta) and delta >= 0, f"Invalid difference for {name}")
        error = 100 * float(delta) / float(scale)
    else:
        error = None
    return dict(category=category, name=name, frame=frame, delta=None if reason else float(delta),
                scale=float(scale), units=units, percent=error, passed=error is not None and error < LIMIT,
                reason=reason)


def rgb_rows(frame, name, a, b, category):
    require(a.shape == b.shape and a.size and a.shape[-1] == 3, "Missing color region")
    diff = a.astype(np.float32) - b.astype(np.float32)
    axes = tuple(range(diff.ndim - 1))
    for channel, value in zip("RGB", np.abs(diff).mean(axis=axes)):
        yield row(category, f"{name}.{channel}", frame, value, 255, "display code")
    luma = np.sum(diff * np.array([.2126, .7152, .0722], np.float32), axis=-1)
    yield row(category, name+".Y", frame, np.abs(luma).mean(), 255, "display code")


def pixel_point(xy, image):
    return np.rint(np.asarray(xy) * (np.array(image.shape[1::-1]) - 1) / 1000).astype(int)


def rectangle(box, shape, divisor=1):
    h, w = shape[:2]
    x0, y0, x1, y1 = np.rint(np.array(box) * np.array([w,h,w,h]) / divisor).astype(int)
    require(0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h, f"Invalid rectangle {box}")
    return np.s_[y0:y1, x0:x1]


def locate(source, candidate, xy, span):
    """Photometric correspondence in a fixed search neighborhood, never a warp.

    A textured patch with weak or competing peaks has no reliable match.
    Registration uses native integer pixels and cannot produce subpixel precision.
    """
    x, y = xy
    h, w = source.shape[:2]
    half = max(4, min(15, round(span * .12)))
    search = max(12, min(96, round(span * .65)))
    l, r = max(0, x-half), min(w, x+half+1)
    t, b = max(0, y-half), min(h, y+half+1)
    patch = source[t:b,l:r]
    if np.std(patch.astype(np.float32), axis=(0, 1)).max() < 3:
        return None, "source patch has insufficient texture"
    x0, x1 = max(0,l-search), min(w,r+search)
    y0, y1 = max(0,t-search), min(h,b+search)
    score = cv2.matchTemplate(candidate[y0:y1,x0:x1], patch, cv2.TM_CCOEFF_NORMED)
    _, best, _, (bx, by) = cv2.minMaxLoc(score)
    if not np.isfinite(best) or best < .90:
        return None, "required correspondence undetected"
    separation = max(3, half//2)
    score[max(0,by-separation):by+separation+1,max(0,bx-separation):bx+separation+1] = -1
    if best - score.max() < .025:
        return None, "ambiguous competing correspondence"
    return np.array([x0+bx+(x-l), y0+by+(y-t)]), None


def mark_rows(frame, source, candidate, category, name, ends):
    ends = [np.rint(xy).astype(int) for xy in ends]
    scale = float(np.linalg.norm(ends[1]-ends[0]))
    if scale < 1:
        yield row(category, name, frame, None, 1, "source px", "collapsed source span needs review")
        return
    residuals = []
    for i, xy in enumerate(ends):
        found, error = locate(source, candidate, xy, scale)
        delta = np.linalg.norm(found-xy) if found is not None else None
        residuals.append(delta)
        yield row(category, f"{name}.endpoint{i+1}", frame, delta, scale, "source px", error)
    if all(d is not None for d in residuals):
        yield row(category, name+".rms", frame, np.sqrt(np.mean(np.square(residuals))), scale, "source px")


def points(frame, source, candidate, label):
    for category, regions in label["groups"].items():
        for region in regions:
            if category == "lighting":
                roi = rectangle(region["rect"], source.shape, 1000)
                yield from rgb_rows(frame,region["name"],source[roi],candidate[roi],category)
            else:
                ends = [pixel_point(p,source) for p in region["ends"]]
                yield from mark_rows(frame,source,candidate,category,region["name"],ends)


def chroma_mask(hsv, low, high):
    if low[0] <= high[0]:
        return cv2.inRange(hsv, tuple(low), tuple(high)) > 0
    upper = cv2.inRange(hsv, tuple(low), (179, *high[1:]))
    lower = cv2.inRange(hsv, (0, *low[1:]), tuple(high))
    return (upper | lower) > 0


def feature_shape(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) < 4:
        return None
    # Fixed tails suppress isolated color hits. These are percentile envelopes.
    return np.array([*np.percentile(xs,[2,98]), *np.percentile(ys,[2,98]),
                     np.mean(xs), np.mean(ys), len(xs)])


def color_observations(frame, source, candidate, specs, exclusions):
    hsva = cv2.cvtColor(source,cv2.COLOR_RGB2HSV)
    hsvb = cv2.cvtColor(candidate,cv2.COLOR_RGB2HSV)
    out = {}
    for name, category, box, low, high in specs:
        roi = rectangle(box, source.shape)
        a, b = [chroma_mask(img[roi],low,high) for img in (hsva,hsvb)]
        ra, rb = feature_shape(a), feature_shape(b)
        out[name] = (ra,rb)
        if ra is None:
            exclusions.append({"frame":frame,"region":name,"reason":"source class below four pixels"})
            if rb is not None:
                yield row(category,name+".presence",frame,1,1,"presence discrepancy")
            continue
        if rb is None:
            yield row(category,name+".presence",frame,None,1,"detected mask","required visible class absent")
            continue
        width, height = max(1,ra[1]-ra[0]), max(1,ra[3]-ra[2])
        for i, (measure,span) in enumerate(zip(
                ("left","right","top","bottom","centerX","centerY","area"),
                (width,width,height,height,width,height,ra[6]))):
            yield row(category,name+"."+measure,frame,abs(ra[i]-rb[i]),span,"pixels" if i==6 else "source px")
        yield from rgb_rows(frame,name+".sourceMask",source[roi][a],candidate[roi][a],"lighting")
    return out


def digest_manifest(manifest, folder, slug, indices, width, height, fps, revision, shots):
    require(manifest.get("schema")==1 and manifest.get("complete") is True and manifest.get("errors")==[],
            "Incomplete capture or browser error")
    require((manifest["width"],manifest["height"],manifest["fps"],manifest["film"])==(width,height,fps,slug),
            "Capture format/film mismatch")
    require(manifest["revision"] == revision and len(revision)==40 and all(c in "0123456789abcdef" for c in revision),
            "Revision mismatch")
    require(manifest["browser"] and manifest["renderer"] and manifest["assets"], "Missing served asset or browser evidence")
    numbers = [r["frame"] for r in manifest["frames"]]
    require(numbers==sorted(set(numbers)) and all(i in numbers for i in indices), "Missing, duplicate or unordered frame")
    result = {}
    for r in manifest["frames"]:
        n=r["frame"]
        require(type(n) is int and 0<=n<FILMS[slug][2], "Out-of-range index")
        require(r["file"]==f"{n:04d}.png", "Unexpected image filename")
        require(np.isfinite(r["time"]) and abs(r["time"]-n/fps)<1e-9,"Presentation time mismatch")
        j=next(j for j,(start,end) in enumerate(shots) if start<=n<end)
        require((r["shot"],r["localFrame"])==(j,n-shots[j][0]),"Shot mapping differs")
        require((r["pass"],r["yaw"],r["pitch"],r["light"])==("final",0,0,0),"Directed control state mismatch")
        if n in indices:
            path=folder/r["file"]
            require(sha(path)==r["sha256"],"Changed capture "+str(n))
            result[n]=path
    return result


def decoded(path, width, height, count):
    args=["ffmpeg","-nostdin","-v","error","-i",str(path),"-map","0:v:0","-vf",
          "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24",
          "-fps_mode","passthrough","-f","rawvideo","-"]
    with subprocess.Popen(args,stdout=subprocess.PIPE) as proc:
        size=width*height*3
        for i in range(count):
            data=proc.stdout.read(size)
            require(len(data)==size,f"Truncated source at {i}")
            yield np.frombuffer(data,np.uint8).reshape(height,width,3)
        require(not proc.stdout.read(1) and proc.wait()==0,"Reference frame count/decode mismatch")


def validate_video(path, width, height, count, fps):
    probe=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_streams",
        "-show_entries","frame=best_effort_timestamp_time","-show_frames","-of","json",str(path)])
    data=json.loads(probe)
    st=data["streams"][0]
    require((st["width"],st["height"],st["color_range"],st["color_space"],st["color_transfer"])==
            (width,height,"tv","bt709","iec61966-2-1"),"Unexpected source dimensions or transfer")
    times=np.array([float(f["best_effort_timestamp_time"]) for f in data["frames"]])
    require(len(times)==count and np.allclose(times,np.arange(count)/fps,atol=1e-6,rtol=0),
            "Nonmonotonic or unexpected source presentation timestamps")


def summarize(rows):
    result={}
    for cat in sorted({r["category"] for r in rows}):
        group=[r for r in rows if r["category"]==cat]
        valid=[r for r in group if r["percent"] is not None]
        values=[r["percent"] for r in valid]
        worst=max(valid,key=lambda r:r["percent"]) if valid else None
        result[cat]=dict(observations=len(group),missing=len(group)-len(valid),misses=sum(not r["passed"] for r in group),
                         median=float(np.median(values)) if values else None,p95=float(np.percentile(values,95)) if values else None,
                         max=worst["percent"] if worst else None,worst=worst)
    return result


def compare(opts):
    slug=opts.film
    width,height,count,fps=FILMS[slug]
    contract=opts.private/"manifest.json"
    contract_hash=sha(contract)
    require(contract_hash==opts.contract,"Frozen contract digest mismatch")
    for filename,digest in read(contract).items():
        require(Path(filename).name==filename and sha(opts.private/filename)==digest,"Changed private reference artifact")
    gate=read(opts.private/"freeze.json")[slug]
    labels=read(opts.private/"key-labels.json")[slug]
    colors=read(opts.private/"color-labels.json")[slug]
    from events import candidate_times, project
    events=read(opts.private/"events.json")[slug]
    event_values=[{} for _ in events]
    tracks=read(opts.private/(slug+"-tracks.json"))
    require(tracks["sourceSha256"]==gate["sha256"] and tracks["labelSha256"]==sha(opts.private/"key-labels.json"),"Stale tracks")
    shots=gate["shots"]
    source=Path(gate["file"])
    require(sha(source)==gate["sha256"] and gate["frames"]==count,"Source/revision differs")
    validate_video(source,width,height,count,fps)
    blocks=gate["reserve"].values()
    hidden={i for pair in blocks for block in pair for i in block}
    if opts.selection=="calibration":
        indices=set(gate["calibration"])
    elif opts.selection=="all":
        indices=set(range(count))
    elif opts.selection in ("holdout","spare"):
        select=0 if opts.selection=="holdout" else 1
        indices={i for pair in blocks for i in pair[select]}
    else:
        indices=set(read(Path(opts.selection)))
        guarded={gate["ancestry"][k] for i in hidden for k in range(max(0,i-2),min(count,i+3))}
        require(all(type(i) is int and 0<=i<count and gate["ancestry"][i] not in guarded for i in indices),
                "Iteration selection contains protected samples")
    if opts.shot is not None:
        require(0<=opts.shot<len(shots),"Invalid zero-based shot")
        l,r=shots[opts.shot]
        indices={i for i in indices if l<=i<r}
    require(indices,"Empty selection")
    if opts.selection in ("holdout","spare","all"):
        require(opts.open_reserve,"Reserved evidence: explicit evaluator release required")
    folder=opts.capture
    manifest=read(folder/"capture.json")
    paths=digest_manifest(manifest,folder,slug,indices,width,height,fps,opts.revision,shots)
    rows=[];excluded=[]
    prev=None
    for n,src in enumerate(decoded(source,width,height,count)):
        if n not in indices:
            prev=None
            continue
        shot=next(j for j,(a,b) in enumerate(shots) if a<=n<b)
        with Image.open(paths[n]) as im:
            require(im.format=="PNG" and im.size==(width,height) and im.mode in ("RGB","RGBA"),"Invalid capture image")
            if im.mode=="RGBA":
                require(im.getchannel("A").getextrema()==(255,255),"Transparent capture")
            cand=np.asarray(im.convert("RGB"))
        rows.extend(rgb_rows(n,"picture",src,cand,"registered image"))
        event=events[shot]
        if event["start"]<=n<event["stop"]:
            event_values[shot][n-event["start"]]=project(cand,colors[shot][event["spec"]],event["field"])
        gen=color_observations(n,src,cand,colors[shot],excluded)
        while True:
            try:rows.append(next(gen))
            except StopIteration as done:
                shapes=done.value
                break
        if str(n) in labels:
            rows.extend(points(n,src,cand,labels[str(n)]))
        else:
            for trace in tracks["frames"][str(n)]:
                if trace["ends"] is None:
                    excluded.append(dict(frame=n,region=trace["name"],reason="source optical track unresolved; manual visibility review required"))
                else:
                    rows.extend(mark_rows(n,src,cand,trace["category"],trace["name"]+".tracked",trace["ends"]))
        if prev and prev[0]==shot:
            for name,(ra,rb) in shapes.items():
                pa,pb=prev[1][name]
                if any(v is None for v in (ra,rb,pa,pb)):
                    continue
                # Class-centroid displacement is directly observable; no inference about world forces.
                va,vb=ra[4:6]-pa[4:6],rb[4:6]-pb[4:6]
                magnitude=np.linalg.norm(va)
                if magnitude>=1:
                    rows.append(row("motion",name+".centroidDisplacement",n,np.linalg.norm(vb-va),magnitude,"source px/frame"))
        prev=(shot,shapes)
    for shot,(event,sampled) in enumerate(zip(events,event_values)):
        if not sampled:
            continue
        left=max(0,event["left"]-1);right=min(event["stop"]-event["start"]-1,event["right"]+1)
        if not all(i in sampled for i in range(left,right+1)):
            excluded.append(dict(shot=shot,region=event["name"],reason="event window not continuously sampled"))
            continue
        sample=[sampled.get(i,np.nan) for i in range(event["stop"]-event["start"])]
        found=candidate_times(sample,event)
        for i,(expected,actual) in enumerate(zip(event["times"],found)):
            reason=None if actual is not None else "required event threshold not crossed"
            rows.append(row(event["category"],event["name"]+"."+("onset","recovery")[i],
                            round(expected+event["start"]),abs(actual-expected) if actual is not None else None,
                            event["durationFrames"],"presentation frames",reason))
        if event["status"]=="subframe ambiguity":
            excluded.append(dict(shot=shot,region=event["name"],reason="one-frame source uncertainty exceeds 5% event tolerance"))
    summary=summarize(rows)
    return dict(film=slug,revision=opts.revision,selection=opts.selection,shot=opts.shot,frames=len(indices),
                calibrationOnly=opts.selection not in ("holdout","spare","all"),sourceSha256=gate["sha256"],
                contractSha256=contract_hash,captureSha256=sha(folder/"capture.json"),summary=summary,observations=rows,excluded=excluded,
                thresholdsMet=all(r["passed"] for r in rows),acceptance="UNVERIFIED",
                outstanding=["independent source/candidate part and contact traces, visibility, onset/duration and shaded contours",
                             "diagnostic passes, off-axis inspection, playback, cue and physical evidence per contract",
                             "independent continuous visual review and exact published asset verification"])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("film",choices=FILMS)
    p.add_argument("capture",type=Path)
    p.add_argument("revision")
    p.add_argument("output",type=Path)
    p.add_argument("--private",type=Path,default=Path(".git/atelier-quality"))
    p.add_argument("--contract",default="1ec75d2e591fcd02410c36473c6cba20ca01c96b1e40bc6318189e91ce11cdae",
                   help="pinned evaluator reference manifest SHA-256")
    p.add_argument("--selection",default="calibration",help="calibration, JSON indices, holdout, spare or all")
    p.add_argument("--shot",type=int,help="optional zero-based shot for calibration iteration")
    p.add_argument("--open-reserve",action="store_true",help="evaluator-only access on a frozen candidate")
    opts=p.parse_args()
    try:
        require(not opts.output.exists(),"Refusing to overwrite evidence")
        report=compare(opts)
        opts.output.parent.mkdir(parents=True,exist_ok=True)
        with opts.output.open("x",encoding="utf8") as out:json.dump(report,out,allow_nan=False)
        print(json.dumps({k:report[k] for k in ("film","frames","summary","thresholdsMet","acceptance")},indent=2))
        return 0 if report["thresholdsMet"] else 1
    except (ValueError,KeyError,IndexError,OSError,subprocess.SubprocessError) as error:
        print(f"Invalid evidence: {error}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
