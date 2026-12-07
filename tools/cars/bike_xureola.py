"""Rebimbocas Run — bicicleta azul com o Xuréola (fortão) pedalando.
Convenção: Z pra cima, frente em -X, metros. Peças animadas no jogo:
  wheel_FL / wheel_RL  rodas (eixo em Y)
  crank                pedivela + coroa, origem no movimento central
  thigh_L/R, shin_L/R  coxa e canela, origem no quadril / joelho, malha deitada em +X
  foot_L/R             tênis, origem no pedal
O jogo resolve o joelho por IK de dois ossos a cada quadro.
Uso: python bike_xureola.py saida.glb
"""
import bpy, math, sys, random
from mathutils import Vector

out = sys.argv[-1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def mat(name, hexc, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    h = hexc.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    m.diffuse_color = (*c, 1); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m

M = {k: mat(k, *v) for k, v in dict(
    frame=('#1f6fe0', 0.3, 0.3), frame2=('#0f3d8f', 0.3, 0.35), rim_chrome=('#cfd3d8', 1, 0.2),
    tire=('#151515', 0, 0.9), disc=('#a3a8ae', 1, 0.3), black=('#1a1b1e', 0, 0.6), seat=('#222326', 0, 0.8),
    skin=('#e2ab86', 0, 0.55), hair=('#4b3324', 0, 0.9), shirt=('#151518', 0, 0.8), red=('#c8202a', 0, 0.6),
    shorts=('#2a2c33', 0, 0.85), shoe=('#f2f2f2', 0, 0.7), eye=('#22160f', 0, 0.3), eyewhite=('#f6f3ec', 0, 0.4),
    teeth=('#fbfbf7', 0, 0.3), mouth=('#7a2a26', 0, 0.6), brow=('#2b1d14', 0, 0.9), stubble=('#c49478', 0, 0.9),
    print_=('#d9dde3', 0, 0.7)).items()}

groups = {}          # nome do objeto final -> lista de partes
cur = ['body']
def put(o, m, smooth=True):
    o.data.materials.append(M[m])
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    groups.setdefault(cur[0], []).append(o); return o

def box(m, size, loc, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(scale=True, rotation=True)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return put(o, m, smooth=bool(bevel))

def sphere(m, r, loc, scale=(1, 1, 1), seg=20, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=max(8, seg // 2), rotation=rot)
    o = bpy.context.object; o.scale = scale; bpy.ops.object.transform_apply(scale=True, rotation=True)
    return put(o, m)

def tube(m, a, b, r, r2=None, seg=14):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    bpy.ops.object.transform_apply(rotation=True)
    return put(o, m)

def limb(m, a, b, r, r2=None):
    tube(m, a, b, r, r2); sphere(m, r, a, seg=14); sphere(m, r2 or r, b, seg=14)

def torus(m, R_, r, loc, rot, seg=36):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, major_segments=seg, minor_segments=10, location=loc, rotation=rot)
    o = bpy.context.object; bpy.ops.object.transform_apply(rotation=True); return put(o, m)

# ---------------- geometria ----------------
R = 0.34; XF, XR = -0.54, 0.52
BB = Vector((0.0, 0, 0.30)); CR = 0.175
SEAT = Vector((0.17, 0, 0.97)); HEAD_T, HEAD_B = Vector((-0.40, 0, 0.88)), Vector((-0.44, 0, 0.72))
HIP_Z = 0.995; L1, L2 = 0.44, 0.45

# rodas
def wheel(name, x, front):
    cur[0] = name
    torus('tire', R - 0.02, 0.022, (x, 0, R), (math.pi / 2, 0, 0), seg=48)
    torus('rim_chrome', R - 0.045, 0.012, (x, 0, R), (math.pi / 2, 0, 0), seg=48)
    for k in range(18):
        a = k * 2 * math.pi / 18; s = 1 if k % 2 else -1
        tube('rim_chrome', (x, s * 0.03, R), (x + math.cos(a) * (R - 0.05), s * 0.008, R + math.sin(a) * (R - 0.05)), 0.0028, seg=5)
    tube('black', (x, -0.05, R), (x, 0.05, R), 0.022)
    if front: torus('disc', 0.07, 0.006, (x, -0.045, R), (math.pi / 2, 0, 0), seg=24)
wheel('wheel_FL', XF, True); wheel('wheel_RL', XR, False)

cur[0] = 'body'
# quadro azul
for a, b in [(BB, SEAT - Vector((0.02, 0, 0.12))), (BB, HEAD_B), (SEAT - Vector((0.03, 0, 0.16)), HEAD_T)]:
    tube('frame', a, b, 0.024)
tube('frame', HEAD_B, HEAD_T + Vector((0.01, 0, 0.06)), 0.028)
for s in (-1, 1):
    tube('frame', BB + Vector((0, s * 0.02, 0)), (XR, s * 0.06, R), 0.014)                       # chainstay
    tube('frame', SEAT - Vector((0.04, -s * 0.02, 0.17)), (XR, s * 0.06, R), 0.012)              # seatstay
    tube('frame2', HEAD_B + Vector((0, s * 0.03, 0)), (XF, s * 0.055, R), 0.014)                  # garfo
box('frame', (0.06, 0.1, 0.035), (-0.47, 0, 0.66), bevel=0.012)
# canote, selim, guidão
tube('black', SEAT - Vector((0.02, 0, 0.12)), SEAT, 0.014)
box('seat', (0.27, 0.13, 0.05), SEAT + Vector((-0.01, 0, 0.02)), bevel=0.025)
tube('black', HEAD_T + Vector((0.01, 0, 0.06)), (-0.47, 0, 1.05), 0.016)
tube('black', (-0.47, -0.27, 1.05), (-0.47, 0.27, 1.05), 0.014)
for s in (-1, 1): tube('seat', (-0.47, s * 0.20, 1.05), (-0.47, s * 0.29, 1.05), 0.02)
# corrente
tube('black', (0.0, -0.075, 0.30 + 0.09), (XR, -0.075, R + 0.04), 0.006, seg=6)
tube('black', (0.0, -0.075, 0.30 - 0.09), (XR, -0.075, R - 0.04), 0.006, seg=6)

# pedivela (gira inteiro)
cur[0] = 'crank'
torus('disc', 0.09, 0.008, (BB.x, -0.075, BB.z), (math.pi / 2, 0, 0), seg=32)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.085, depth=0.005, location=(BB.x, -0.075, BB.z), rotation=(math.pi / 2, 0, 0))
put(bpy.context.object, 'disc', smooth=False)
tube('black', (BB.x, -0.11, BB.z), (BB.x, 0.11, BB.z), 0.016)
tube('rim_chrome', (BB.x, -0.105, BB.z), (BB.x + CR, -0.105, BB.z), 0.011)         # braço direito (ângulo 0)
tube('rim_chrome', (BB.x, 0.105, BB.z), (BB.x - CR, 0.105, BB.z), 0.011)           # braço esquerdo (ângulo pi)

# ---------------- pernas (IK na pose de repouso, ângulo 0) ----------------
def knee(h, p):
    d = (p - h); dist = d.length; u = d / dist
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); hh = math.sqrt(max(0, L1 * L1 - a * a))
    base = h + u * a; perp = Vector((-u.z, 0, u.x))
    k1, k2 = base + perp * hh, base - perp * hh
    return k1 if k1.x < k2.x else k2

def leg(side, ang):
    y = 0.105 * side
    h = Vector((SEAT.x - 0.01, 0, HIP_Z)); p = Vector((BB.x + math.cos(ang) * CR, 0, BB.z + math.sin(ang) * CR))
    # coxa: malha deitada em +X a partir da origem (quadril)
    cur[0] = 'thigh_' + ('L' if side > 0 else 'R')
    tube('shorts', (0, 0, 0), (L1 * 0.62, 0, 0), 0.098, 0.082)
    sphere('shorts', 0.098, (0, 0, 0)); tube('skin', (L1 * 0.6, 0, 0), (L1, 0, 0), 0.078, 0.066)
    sphere('skin', 0.066, (L1, 0, 0))
    o_th = groups[cur[0]]
    # canela
    cur[0] = 'shin_' + ('L' if side > 0 else 'R')
    tube('skin', (0, 0, 0), (L2 - 0.06, 0, 0), 0.064, 0.045)
    sphere('skin', 0.064, (0, 0, 0), scale=(1.15, 1, 1))
    sphere('skin', 0.055, (0.12, 0, -0.03), scale=(1.4, 0.9, 0.9))                        # panturrilha
    tube('shoe', (L2 - 0.08, 0, 0), (L2 - 0.03, 0, 0), 0.05, 0.048)                        # meia
    # tênis
    cur[0] = 'foot_' + ('L' if side > 0 else 'R')
    box('shoe', (0.24, 0.10, 0.085), (-0.03, 0, 0.035), bevel=0.035)
    box('red', (0.245, 0.104, 0.02), (-0.03, 0, 0.0))
    box('black', (0.1, 0.09, 0.012), (0.0, 0, -0.012))                                     # pedal
    return h, p, y
leg_info = {s: leg(s, 0.0 if s < 0 else math.pi) for s in (-1, 1)}

# ---------------- tronco fortão (regata preta com vivo vermelho) ----------------
cur[0] = 'body'
TOR = Vector((0.06, 0, 1.22)); SH = 0.30
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=TOR, segments=28, ring_count=16)
t = bpy.context.object; t.scale = (0.16, 0.25, 0.27); t.rotation_euler = (0, math.radians(-28), 0)
bpy.ops.object.transform_apply(scale=True, rotation=True); put(t, 'shirt')
sphere('shirt', 0.13, (0.15, 0, 1.03), scale=(1, 1.35, 0.8))                                # cintura
box('shorts', (0.24, 0.30, 0.1), (0.16, 0, 0.99), bevel=0.04)
for s in (-1, 1):
    sphere('shirt', 0.1, (-0.04, s * 0.11, 1.32), scale=(0.75, 1.1, 0.75), rot=(0, math.radians(-28), 0))   # peitoral
    torus('red', 0.085, 0.012, (0.01, s * 0.235, 1.38), (math.radians(90), 0, math.radians(15)), seg=20)       # cava
box('print_', (0.01, 0.16, 0.10), (-0.105, 0, 1.22), rot=(0, math.radians(-28), 0))         # estampa
torus('red', 0.07, 0.012, (-0.03, 0, 1.47), (0, math.radians(62), 0), seg=24)                 # gola
# braços enormes, mãos no guidão
for s in (-1, 1):
    sh = Vector((0.02, s * 0.27, 1.43)); el = Vector((-0.20, s * 0.33, 1.22)); hand = Vector((-0.46, s * 0.25, 1.06))
    sphere('skin', 0.115, sh, scale=(1, 1, 0.95))                                             # deltoide
    limb('skin', sh, el, 0.092, 0.07)
    sphere('skin', 0.075, sh.lerp(el, 0.5) + Vector((-0.02, 0, 0.035)), scale=(1.3, 0.95, 0.95))  # bíceps
    limb('skin', el, hand, 0.068, 0.05)
    sphere('skin', 0.05, hand, scale=(1.25, 0.9, 0.85))
tube('skin', (-0.03, 0, 1.47), (-0.07, 0, 1.56), 0.075)                                       # pescoço grosso
# cabeça
HX, HZ = -0.09, 1.66
sphere('skin', 0.135, (HX, 0, HZ), scale=(1.0, 0.9, 1.12), seg=28)
sphere('stubble', 0.112, (HX - 0.025, 0, HZ - 0.07), scale=(0.95, 0.93, 0.7), seg=20)       # barba rala
sphere('skin', 0.125, (HX + 0.005, 0, HZ + 0.005), scale=(1.0, 0.92, 1.1), seg=24)
for s in (-1, 1):
    sphere('skin', 0.03, (HX + 0.01, s * 0.125, HZ), scale=(0.6, 0.4, 1))
    sphere('eyewhite', 0.022, (HX - 0.122, s * 0.046, HZ + 0.03), scale=(0.5, 1, 0.7))
    sphere('eye', 0.013, (HX - 0.134, s * 0.046, HZ + 0.03))
    box('brow', (0.025, 0.065, 0.02), (HX - 0.125, s * 0.05, HZ + 0.07), rot=(s * 0.1, 0, 0))   # sobrancelha grossa
sphere('skin', 0.026, (HX - 0.142, 0, HZ - 0.005), scale=(1, 0.85, 1.1))
box('mouth', (0.012, 0.085, 0.035), (HX - 0.122, 0, HZ - 0.058), bevel=0.012)               # sorrisão
box('teeth', (0.012, 0.072, 0.016), (HX - 0.128, 0, HZ - 0.05))
# cabelo castanho volumoso e ondulado
sphere('hair', 0.14, (HX + 0.02, 0, HZ + 0.07), scale=(1.0, 0.98, 0.72), seg=24)
random.seed(3)
for k in range(26):
    a = random.uniform(-2.6, 2.6); e = random.uniform(0.35, 1.1)
    p = Vector((HX + 0.02 + 0.13 * math.cos(e) * math.cos(a + math.pi), 0.12 * math.cos(e) * math.sin(a + math.pi), HZ + 0.1 + 0.08 * math.sin(e)))
    sphere('hair', random.uniform(0.04, 0.055), p, scale=(1.2, 1, 0.75), seg=10)
sphere('hair', 0.06, (HX - 0.1, 0.03, HZ + 0.13), scale=(1.4, 1.6, 0.7), seg=12)             # topete

# ---------------- junta e exporta ----------------
import bpy as _b
final = {}
for name, objs in groups.items():
    _b.ops.object.select_all(action='DESELECT')
    for o in objs:
        _b.context.view_layer.objects.active = o
        for md in list(o.modifiers): _b.ops.object.modifier_apply(modifier=md.name)
        o.select_set(True)
    _b.context.view_layer.objects.active = objs[0]; _b.ops.object.join()
    ob = _b.context.object; ob.name = name; final[name] = ob

def set_origin(ob, p):
    _b.ops.object.select_all(action='DESELECT'); ob.select_set(True); _b.context.view_layer.objects.active = ob
    _b.context.scene.cursor.location = p; _b.ops.object.origin_set(type='ORIGIN_CURSOR')

set_origin(final['wheel_FL'], (XF, 0, R)); set_origin(final['wheel_RL'], (XR, 0, R))
set_origin(final['crank'], BB)
for s in (-1, 1):
    n = 'L' if s > 0 else 'R'; h, p, y = leg_info[s]; k = knee(h, p)
    th, sn, ft = final['thigh_' + n], final['shin_' + n], final['foot_' + n]
    for ob in (th, sn, ft): set_origin(ob, (0, 0, 0)); ob.rotation_mode = 'XYZ'
    # coxa/canela foram feitas na origem do mundo, deitadas em +X: posiciona e gira para a pose
    th.location = (h.x, y, h.z); th.rotation_euler = (0, -math.atan2(k.z - h.z, k.x - h.x), 0)
    sn.location = (k.x, y, k.z); sn.rotation_euler = (0, -math.atan2(p.z - k.z, p.x - k.x), 0)
    ft.location = (p.x, y, p.z)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
print('OK', out, 'BB', tuple(BB), 'CR', CR, 'L1', L1, 'L2', L2, 'HIP', (SEAT.x - 0.01, HIP_Z))
