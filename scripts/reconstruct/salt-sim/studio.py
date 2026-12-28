"""Bake object-space visibility for the fixed rig and sample the Blender display transform.
Run with Blender 5.2 --background --factory-startup --python studio.py.
"""
from pathlib import Path
import bpy
import numpy as np
import PyOpenColorIO as ocio
from mathutils.bvhtree import BVHTree
from mathutils import Vector

root = Path(__file__).resolve().parents[3]
out = root / 'portfolio/realtime/data/salt-circuit/sim'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root / 'site/media/pixal.glb'))
mesh = bpy.context.object.data
vertices = [v.co for v in mesh.vertices]
tree = BVHTree.FromPolygons(vertices, [p.vertices[:] for p in mesh.polygons], all_triangles=True)
floor = min(v.z for v in vertices) - .0005
lights = [((-1.6, -1.2, 2.8), 1), ((1.1, .8, 1.65), .625), ((.6, -1.6, .4), .6)]

def disk(center, radius, count):
    origin = Vector(center)
    right = origin.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(origin).normalized()
    for i in range(count):
        a = i * 2.399963229728653
        yield origin + radius * ((i + .5) / count)**.5 * (right * np.cos(a) + up * np.sin(a))

def visibility(points, count, ground):
    fields = []
    for center, radius in lights:
        sources = list(disk(center, radius, count))
        values = []
        for p in points:
            hits = sum(tree.ray_cast(p, q - p)[0] is None for q in sources)
            values.append(hits / count)
        fields.append(values)
    # Cosine-weighted ambient occlusion, with the ground treated as a secondary bounce.
    dirs = [Vector((np.cos(i*2.4)*np.sqrt((i+.5)/count), np.sin(i*2.4)*np.sqrt((i+.5)/count),
                    np.sqrt(1-(i+.5)/count))) for i in range(count)]
    ambient = []
    for p in points:
        normal = Vector((0,0,1)) if ground else (p - Vector((0,0,0))).normalized()
        if not ground:
            normal = normals[len(ambient)]
        rotation = Vector((0,0,1)).rotation_difference(normal)
        ambient.append(sum(tree.ray_cast(p, rotation @ ray)[0] is None for ray in dirs) / count)
    fields.append(ambient)
    return np.round(255*np.stack(fields,axis=1)).astype('u1')

if '--display-only' not in __import__('sys').argv:
    normals = [v.normal for v in mesh.vertices]
    visibility([v + .001*n for v,n in zip(vertices,normals)], 48, False).tofile(out / 'housing.bin')
    grid = np.linspace(-.85, .85, 256)
    visibility([Vector((x,y,floor)) for y in grid for x in grid], 96, True).tofile(out / 'floor.bin')
config = ocio.GetCurrentConfig()
transform = ocio.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX')
pipeline = ocio.LegacyViewingPipeline()
pipeline.setDisplayViewTransform(transform)
pipeline.setLooksOverride('AgX - Medium High Contrast')
pipeline.setLooksOverrideEnabled(True)
cpu = pipeline.getProcessor(config).getDefaultCPUProcessor()
levels = np.exp2(np.linspace(-12, 4, 48))
blue, green, red = np.meshgrid(levels, levels, levels, indexing='ij')
rgb = np.stack([red, green, blue], axis=-1).astype('f4')
cpu.applyRGB(rgb)
np.round(np.clip(rgb,0,1)*255).astype('u1').tofile(out / 'display.bin')
