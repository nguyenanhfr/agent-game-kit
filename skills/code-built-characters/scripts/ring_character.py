"""A rigged, coloured figure built entirely by code: the smallest useful version of the method.
usage: blender -b --factory-startup -P ring_character.py -- [out_dir]   -> figure.blend, figure.glb
Coordinates here are game style, metres: (right, up, forward)."""
import sys
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '.').resolve()

verts, faces, colors, weights = [], [], [], []
joints = {}


def world(p):
    return (p[0], -p[2], p[1])          # Blender is Z up and faces -Y; glTF export turns it back


def bone(name, head, parent=None):
    joints[name] = (head, parent)
    return name


def tube(joint, color, rows, n=14):
    """rows: (x, y, z, radius_x, radius_z). Each row is one horizontal ring; neighbours are joined.
    joint is a bone name, or a function of the row index that returns {bone: weight}."""
    start = len(verts)
    for i, (x, y, z, rx, rz) in enumerate(rows):
        w = joint(i) if callable(joint) else {joint: 1.0}
        for j in range(n):
            a = 2 * pi * j / n
            verts.append(world((x + rx * sin(a), y, z + rz * cos(a))))
            colors.append((*color, 1.0))
            weights.append(w)
            if i:
                k, right = start + i * n + j, start + i * n + (j + 1) % n
                faces.append((k - n, right - n, right, k))
    faces.append(tuple(reversed(range(start, start + n))))          # bottom cap
    faces.append(tuple(range(len(verts) - n, len(verts))))          # top cap


def ball(joint, color, centre, radius, steps=8):
    x, y, z = centre
    tube(joint, color, [(x, y + radius * sin(a), z, radius * cos(a), radius * cos(a))
                        for a in [-1.5 + 3.0 * i / steps for i in range(steps + 1)]])


SKIN, CLOTH, LEATHER = (.55, .30, .18), (.02, .16, .17), (.07, .04, .025)

# 1. bones first: the game finds them by name
bone('Hips', (0, .95, 0))
bone('Chest', (0, 1.30, 0), 'Hips')
bone('Head', (0, 1.58, 0), 'Chest')
for side, s in (('Right', -1), ('Left', 1)):
    bone(side + 'Arm', (s * .22, 1.42, 0), 'Chest')
    bone(side + 'Fore', (s * .30, 1.13, 0), side + 'Arm')
    bone(side + 'Thigh', (s * .10, .93, 0), 'Hips')
    bone(side + 'Shin', (s * .11, .50, 0), side + 'Thigh')

# 2. body from rings; weights are decided while each ring is made
tube(lambda i: ({'Hips': 1.0}, {'Hips': .5, 'Chest': .5}, {'Chest': 1.0}, {'Chest': 1.0})[i], CLOTH,
     [(0, .92, 0, .17, .12), (0, 1.12, 0, .14, .10), (0, 1.34, 0, .20, .12), (0, 1.48, 0, .12, .08)])
tube('Hips', LEATHER, [(0, .72, 0, .25, .19), (0, .97, 0, .17, .12)])          # a coat hem is just a wider ring
ball('Head', SKIN, (0, 1.64, 0), .13)
for side, s in (('Right', -1), ('Left', 1)):
    tube(side + 'Arm', CLOTH, [(s * .30, 1.13, 0, .050, .050), (s * .22, 1.43, 0, .065, .065)])
    tube(side + 'Fore', SKIN, [(s * .36, .84, 0, .032, .032), (s * .30, 1.14, 0, .048, .048)])
    tube(side + 'Thigh', LEATHER, [(s * .11, .50, 0, .065, .065), (s * .10, .95, 0, .085, .085)])
    tube(side + 'Shin', LEATHER, [(s * .12, .02, .02, .050, .060), (s * .11, .51, 0, .065, .065)])

# 3. scene, mesh, rig
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rig = bpy.data.objects.new('Figure_Rig', bpy.data.armatures.new('figure'))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, (head, parent) in joints.items():
    b = rig.data.edit_bones.new(name)
    b.head = world(head)
    b.tail = b.head + Vector((0, 0, .05))
    if parent:
        b.parent = rig.data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

mesh = bpy.data.meshes.new('figure')
mesh.from_pydata(verts, [], faces)
mesh.update()
skin = bpy.data.objects.new('Figure_Skin', mesh)
scene.collection.objects.link(skin)
material = bpy.data.materials.new('pigment')
material.use_nodes = True
shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
shader.inputs['Roughness'].default_value = .65
paint = material.node_tree.nodes.new('ShaderNodeVertexColor')
paint.layer_name = 'Pigment'
material.node_tree.links.new(paint.outputs[0], shader.inputs['Base Color'])
mesh.materials.append(material)
layer = mesh.color_attributes.new('Pigment', 'FLOAT_COLOR', 'POINT')
for item, color in zip(layer.data, colors):
    item.color = color

groups = {name: skin.vertex_groups.new(name=name) for name in joints}
for i, w in enumerate(weights):
    assert len(w) <= 4 and abs(sum(w.values()) - 1) < 1e-5, f'bad weights on vertex {i}'
    for name, value in w.items():
        groups[name].add([i], value, 'REPLACE')
skin.parent = rig
skin.modifiers.new('Skin', 'ARMATURE').object = rig

OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'figure.blend'))
bpy.ops.export_scene.gltf(filepath=str(OUT / 'figure.glb'), export_format='GLB', export_yup=True, export_skins=True,
                          export_animations=False, export_vertex_color='ACTIVE')
print('BUILT figure:', len(joints), 'bones,', sum(len(f) - 2 for f in faces), 'triangles')
