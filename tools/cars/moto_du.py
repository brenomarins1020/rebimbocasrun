"""Rebimbocas Run — scooter elétrica preta (Evomax 1000W) com o Du Terrível montado.
Modelagem procedural em bpy. Convenção dos carros: Z pra cima, frente em -X, metros.
Rodas exportadas como wheel_FL (dianteira) e wheel_RL (traseira), eixo ao longo de Y.
Uso: python moto_du.py saida.glb
"""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

out = sys.argv[-1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def mat(name, hexc, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    h = hexc.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m

M = dict(
    body=mat('body', '#121316', 0.2, 0.25), trim=mat('trim', '#2b2d31', 0.1, 0.5),
    seat=mat('seat', '#1d1e21', 0, 0.8), rim_chrome=mat('rim_chrome', '#c9ccd1', 1, 0.2),
    tire=mat('tire', '#141414', 0, 0.9), disc=mat('disc', '#9da2a8', 1, 0.3),
    light=mat('light', '#fff4d6', 0, 0.1), amber=mat('amber', '#ff9a1f', 0, 0.3),
    red=mat('red', '#d4141c', 0, 0.3), plate=mat('plate', '#e9e9e9', 0, 0.6),
    skin=mat('skin', '#e8b996', 0, 0.6), hair=mat('hair', '#4a3222', 0, 0.9),
    beard=mat('beard', '#2a1c14', 0, 0.9), pants=mat('pants', '#101012', 0, 0.85),
    shoe=mat('shoe', '#f0f0f0', 0, 0.7), eye=mat('eye', '#1a1210', 0, 0.3),
    eyewhite=mat('eyewhite', '#f4f1ea', 0, 0.4), gold=mat('chain', '#e8d9a8', 1, 0.25),
    mouth=mat('mouth', '#8a3b34', 0, 0.6),
)

parts = []
def put(o, m, smooth=True, sub=0):
    o.data.materials.append(M[m])
    if sub:
        md = o.modifiers.new('s', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    parts.append(o); return o

def box(m, size, loc, rot=(0, 0, 0), bevel=0.0, sub=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return put(o, m, smooth=bool(bevel or sub), sub=sub)

def sphere(m, r, loc, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.scale = scale; bpy.ops.object.transform_apply(scale=True)
    return put(o, m)

def tube(m, a, b, r, r2=None, seg=16):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length,
                                    location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return put(o, m)

def limb(m, a, b, r, r2=None):
    """membro arredondado: tubo + esferas nas juntas"""
    tube(m, a, b, r, r2); sphere(m, r, a, seg=16); sphere(m, r2 or r, b, seg=16)

# ---------------- rodas ----------------
R, TW = 0.235, 0.11
XF, XR = -0.66, 0.62
def wheel(name, x, front):
    objs = []
    bpy.ops.mesh.primitive_torus_add(major_radius=R - 0.055, minor_radius=0.058, major_segments=40, minor_segments=14,
                                     location=(x, 0, R), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.scale = (1, 1, 1.0); objs.append(put(t, 'tire'))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=R - 0.1, depth=TW * 0.85, location=(x, 0, R),
                                        rotation=(math.pi / 2, 0, 0))
    objs.append(put(bpy.context.object, 'trim', smooth=False))
    for k in range(5):  # raios
        a = k * 2 * math.pi / 5
        p = Vector((x + math.cos(a) * 0.075, 0, R + math.sin(a) * 0.075))
        bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=(0, -a, 0))
        s = bpy.context.object; s.scale = (0.11, TW * 0.9, 0.028); bpy.ops.object.transform_apply(scale=True)
        objs.append(put(s, 'rim_chrome', smooth=False))
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.035, depth=TW * 1.05, location=(x, 0, R),
                                        rotation=(math.pi / 2, 0, 0))
    objs.append(put(bpy.context.object, 'rim_chrome'))
    if front:
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.105, depth=0.008, location=(x, -0.068, R),
                                            rotation=(math.pi / 2, 0, 0))
        objs.append(put(bpy.context.object, 'disc', smooth=False))
    for o in objs: parts.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    w = bpy.context.object; w.name = name
    # origem no cubo da roda
    bpy.context.scene.cursor.location = (x, 0, R)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return w

wf = wheel('wheel_FL', XF, True)
wr = wheel('wheel_RL', XR, False)

# ---------------- scooter ----------------
# assoalho (onde vão os pés)
box('body', (0.62, 0.30, 0.07), (-0.08, 0, 0.30), bevel=0.025)
box('trim', (0.60, 0.27, 0.012), (-0.08, 0, 0.342))                 # tapete
# saia inferior
box('body', (0.70, 0.22, 0.12), (-0.05, 0, 0.22), bevel=0.03)
# corpo traseiro sob o banco, inclinado
box('body', (0.62, 0.30, 0.30), (0.38, 0, 0.50), rot=(0, math.radians(-8), 0), bevel=0.06)
box('body', (0.36, 0.26, 0.16), (0.70, 0, 0.56), rot=(0, math.radians(-14), 0), bevel=0.05)  # rabeta
box('trim', (0.08, 0.24, 0.06), (0.86, 0, 0.53), rot=(0, math.radians(-14), 0), bevel=0.02)
box('red', (0.03, 0.20, 0.035), (0.885, 0, 0.555), rot=(0, math.radians(-14), 0))           # lanterna
for s in (-1, 1): box('amber', (0.04, 0.05, 0.03), (0.87, s * 0.13, 0.53))
# para-lama traseiro + placa
box('body', (0.30, 0.13, 0.03), (0.74, 0, 0.42), rot=(0, math.radians(20), 0), bevel=0.01)
box('plate', (0.015, 0.16, 0.10), (0.88, 0, 0.40), rot=(0, math.radians(15), 0))
# banco e encosto
box('seat', (0.62, 0.29, 0.08), (0.36, 0, 0.71), rot=(0, math.radians(-4), 0), bevel=0.035)
tube('trim', (0.74, 0, 0.70), (0.80, 0, 0.92), 0.018)
box('seat', (0.07, 0.27, 0.17), (0.81, 0, 0.98), rot=(0, math.radians(-12), 0), bevel=0.03)
# escudo frontal (protetor de pernas) e carenagem
box('body', (0.10, 0.36, 0.62), (-0.42, 0, 0.62), rot=(0, math.radians(18), 0), bevel=0.04)
box('trim', (0.06, 0.30, 0.50), (-0.37, 0, 0.62), rot=(0, math.radians(18), 0), bevel=0.02)
box('body', (0.22, 0.34, 0.20), (-0.55, 0, 0.92), rot=(0, math.radians(22), 0), bevel=0.06)  # bico
box('light', (0.03, 0.18, 0.07), (-0.66, 0, 0.93), rot=(0, math.radians(22), 0), bevel=0.012)
for s in (-1, 1):
    box('amber', (0.04, 0.04, 0.03), (-0.62, s * 0.17, 0.98))
    box('light', (0.03, 0.06, 0.035), (-0.57, s * 0.15, 0.56), rot=(0, math.radians(18), 0))
# garfo e para-lama dianteiro
for s in (-1, 1): tube('trim', (XF, s * 0.075, R), (-0.55, s * 0.07, 0.80), 0.022)
box('body', (0.36, 0.13, 0.04), (XF + 0.02, 0, R + 0.2), rot=(0, math.radians(-5), 0), bevel=0.015)
# guidão
box('body', (0.16, 0.38, 0.10), (-0.47, 0, 1.08), rot=(0, math.radians(15), 0), bevel=0.04)
tube('trim', (-0.46, -0.36, 1.10), (-0.46, 0.36, 1.10), 0.017)
for s in (-1, 1):
    tube('seat', (-0.46, s * 0.27, 1.10), (-0.46, s * 0.38, 1.10), 0.024)       # manoplas
    tube('trim', (-0.47, s * 0.22, 1.14), (-0.50, s * 0.30, 1.38), 0.01)        # haste do retrovisor
    box('trim', (0.03, 0.10, 0.07), (-0.505, s * 0.32, 1.40), bevel=0.012)
box('trim', (0.08, 0.14, 0.04), (-0.44, 0, 1.15), rot=(0, math.radians(30), 0), bevel=0.01)  # painel

# ---------------- Du Terrível ----------------
HIP = (0.26, 0, 0.84)
# quadril e pernas (calça preta, tênis branco)
box('pants', (0.24, 0.32, 0.16), (0.28, 0, 0.84), bevel=0.06)
for s in (-1, 1):
    hip = (0.24, s * 0.10, 0.84); knee = (-0.12, s * 0.15, 0.90); foot = (-0.18, s * 0.13, 0.42)
    limb('pants', hip, knee, 0.075, 0.065)
    limb('pants', knee, foot, 0.062, 0.052)
    box('shoe', (0.24, 0.10, 0.08), (-0.24, s * 0.13, 0.385), bevel=0.035)
# tronco sem camisa, levemente inclinado pra frente
SH = 1.36
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0.20, 0, 1.10), segments=24, ring_count=14)
t = bpy.context.object; t.scale = (0.13, 0.19, 0.27); t.rotation_euler = (0, math.radians(-12), 0)
bpy.ops.object.transform_apply(scale=True, rotation=True); put(t, 'skin')
box('pants', (0.22, 0.31, 0.05), (0.26, 0, 0.90), bevel=0.02)          # cós da calça
tube('gold', (0.07, -0.07, 1.33), (0.10, 0, 1.24), 0.004); tube('gold', (0.07, 0.07, 1.33), (0.10, 0, 1.24), 0.004)
box('gold', (0.012, 0.025, 0.03), (0.075, 0, 1.225))                   # pingente
for s in (-1, 1):  # peitoral e ombros
    sphere('skin', 0.08, (0.095, s * 0.075, 1.25), scale=(0.2, 1.1, 0.55))
    sh = (0.17, s * 0.20, SH); el = (-0.08, s * 0.28, 1.17); hand = (-0.42, s * 0.31, 1.11)
    sphere('skin', 0.075, sh)
    limb('skin', sh, el, 0.058, 0.046)
    limb('skin', el, hand, 0.044, 0.038)
    sphere('skin', 0.045, (-0.44, s * 0.31, 1.11), scale=(1.2, 0.9, 0.9))
tube('skin', (0.15, 0, 1.36), (0.11, 0, 1.50), 0.068)                   # pescoço
# cabeça
HX, HZ = 0.10, 1.62
sphere('skin', 0.15, (HX, 0, HZ), scale=(1.0, 0.92, 1.12), seg=32)
for s in (-1, 1):
    sphere('skin', 0.03, (HX + 0.01, s * 0.138, HZ), scale=(0.6, 0.4, 1))      # orelhas
    sphere('eyewhite', 0.022, (HX - 0.132, s * 0.045, HZ + 0.025), scale=(0.5, 1, 0.75))
    sphere('eye', 0.013, (HX - 0.145, s * 0.045, HZ + 0.025))
    box('hair', (0.02, 0.055, 0.012), (HX - 0.136, s * 0.048, HZ + 0.06), rot=(s * 0.12, 0, 0))  # sobrancelha
sphere('skin', 0.025, (HX - 0.155, 0, HZ - 0.005), scale=(1, 0.8, 1.1))      # nariz
box('mouth', (0.01, 0.06, 0.008), (HX - 0.142, 0, HZ - 0.06), rot=(0, 0, 0))  # sorriso
box('beard', (0.03, 0.09, 0.012), (HX - 0.138, 0, HZ - 0.048))                # bigode
box('beard', (0.06, 0.07, 0.07), (HX - 0.11, 0, HZ - 0.125), bevel=0.025)    # cavanhaque
# cabelo castanho bagunçado
sphere('hair', 0.155, (HX + 0.025, 0, HZ + 0.075), scale=(0.97, 0.95, 0.72), seg=24)
import random; random.seed(7)
for k in range(22):
    a = random.uniform(0, 2 * math.pi); e = random.uniform(0.25, 1.2)
    p = Vector((HX + 0.012 + 0.14 * math.cos(e) * math.cos(a), 0.125 * math.cos(e) * math.sin(a), HZ + 0.09 + 0.10 * math.sin(e)))
    d = (p - Vector((HX, 0, HZ))).normalized()
    tube('hair', p, p + d * random.uniform(0.025, 0.045) + Vector((-0.025, 0.012, 0.0)), 0.03, 0.008, seg=6)
box('hair', (0.06, 0.24, 0.05), (HX - 0.085, 0, HZ + 0.135), rot=(0, math.radians(-25), 0), bevel=0.02)  # topete

# ---------------- exporta ----------------
bpy.ops.object.select_all(action='DESELECT')
for o in parts:
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
bpy.context.object.name = 'body'
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True)
print('OK', out)
