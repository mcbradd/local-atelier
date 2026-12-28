"""Render an original GLB or maps under a three-light rig. Run with Blender --background --factory-startup."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
src,out=map(Path,args[:2])
count=int(args[2]) if len(args)>2 else 1
width=int(args[3]) if len(args)>3 else 1200
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12 if count>4 else 24
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.render.resolution_percentage=100
s.render.resolution_x=width
s.render.resolution_y=width*9//16
s.render.image_settings.file_format='PNG'
s.render.threads_mode='FIXED'
s.render.threads=12
s.world=bpy.data.worlds.new('Studio')
s.world.color=(.32,.34,.37)
s.view_settings.look='AgX - Medium High Contrast'
if count>4:
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):s.cycles.device='GPU'
if src.is_file():
    bpy.ops.import_scene.gltf(filepath=str(src))
    objects=[o for o in s.objects if o.type=='MESH']
    z=min((o.matrix_world@Vector(v)).z for o in objects for v in o.bound_box)
else:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256,ring_count=128,radius=.41)
    o=bpy.context.object
    bpy.ops.object.shade_smooth()
    mat=bpy.data.materials.new('Coating')
    mat.use_nodes=True
    o.data.materials.append(mat)
    n=mat.node_tree.nodes
    l=mat.node_tree.links.new
    p=n.get('Principled BSDF')
    uv=n.new('ShaderNodeTexCoord')
    mapping=n.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value=(3.,1.5,1.)
    l(uv.outputs['UV'],mapping.inputs[0])
    def tex(name):
        t=n.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(str(src/(name+'.png')))
        if name!='color':t.image.colorspace_settings.name='Non-Color'
        l(mapping.outputs[0],t.inputs[0])
        return t.outputs[0]
    l(tex('color'),p.inputs['Base Color'])
    normal=n.new('ShaderNodeNormalMap')
    l(tex('normal'),normal.inputs['Color'])
    l(normal.outputs[0],p.inputs['Normal'])
    parts=n.new('ShaderNodeSeparateColor')
    l(tex('orm'),parts.inputs[0])
    l(parts.outputs[1],p.inputs['Roughness'])
    l(parts.outputs[2],p.inputs['Metallic'])
    z=-.41
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,z-.0005))
floor=bpy.data.materials.new('Stage')
floor.diffuse_color=(.078,.113,.132,1)
bpy.context.object.data.materials.append(floor)
def aim(obj,t=(0,0,0)):obj.rotation_euler=(Vector(t)-obj.location).to_track_quat('-Z','Y').to_euler()
for xyz,size,power,c in [((-1.6,-1.2,2.8),2,175,(1,.87,.72)),((1.1,.8,1.65),1.25,180,(.6,.82,1)),((.6,-1.6,.4),1.2,27,(1,.67,.46))]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    o=bpy.context.object
    o.data.energy=power
    o.data.shape='DISK'
    o.data.size=size
    o.data.color=c
    aim(o)
bpy.ops.object.camera_add()
cam=bpy.context.object
s.camera=cam
cam.data.lens=59
out.mkdir(parents=True,exist_ok=True)
for i in range(count):
    a=math.radians(0)+i*math.tau/count
    r=2.58 if src.is_file() else 2.88
    cam.location=(r*math.sin(a),-r*math.cos(a),.78)
    aim(cam,(0,0,-.025))
    s.render.filepath=str(out/f'{i:04}.png')
    bpy.ops.render.render(write_still=True)
