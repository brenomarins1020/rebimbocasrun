"""Rebimbocas Run — refaz os carros no Blender.
Uso: python remodel.py <entrada.glb> <saida.glb> <json com specs>
- recorta as rodas "pintadas" da malha da Meshy
- coloca rodas modeladas (pneu de perfil real + aro de liga com raios), nós wheel_FL/FR/RL/RR
- suaviza a carroceria e exporta com a textura 2048
"""
import bpy, bmesh, sys, json, math
from mathutils import Vector, Matrix

src, dst, spec = sys.argv[-3], sys.argv[-2], json.loads(sys.argv[-1])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
bpy.ops.import_scene.gltf(filepath=src)
body = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
# aplica transformações para trabalhar em coordenadas do mundo (Z pra cima, frente em -X)
for o in bpy.context.scene.objects: o.select_set(o == body)
bpy.context.view_layer.objects.active = body
body.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o != body: bpy.data.objects.remove(o)
body.name = 'body'

me = body.data
vs = [v.co.copy() for v in me.vertices]
zmin = min(v.z for v in vs)
xmin, xmax = min(v.x for v in vs), max(v.x for v in vs)
L = xmax - xmin
k = L / spec['len']                      # unidades do modelo por metro
r = spec['tire_d'] / 2 * k               # raio do pneu
rim_r = spec['rim_in'] * 0.0254 / 2 * k  # raio do aro
tw = spec['tire_w'] * k                  # largura do pneu

# centros das rodas a partir dos pontos de contato com o chão
def patch(sx):
    pts = [v for v in vs if v.z < zmin + 0.025 and v.x * sx > 0.2 * L / 1.9]
    return sum(p.x for p in pts) / len(pts), max(abs(p.y) for p in pts)
fx, fy = patch(-1)
rx, ry = patch(1)
y_out = (fy + ry) / 2 - 0.004 * k
y_mid = y_out - tw / 2
cz = zmin + r
wheels = {'FL': (fx, 1), 'FR': (fx, -1), 'RL': (rx, 1), 'RR': (rx, -1)}

# 1) recorta a roda embutida da malha
bm = bmesh.new(); bm.from_mesh(me)
dead = []
for f in bm.faces:
    for (wx, side) in wheels.values():
        ok = True
        for v in f.verts:
            d = math.hypot(v.co.x - wx, v.co.z - cz)
            if not (d < r * 1.06 and v.co.y * side > y_out - tw - 0.03 * k):
                ok = False; break
        if ok: dead.append(f); break
bmesh.ops.delete(bm, geom=dead, context='FACES')
# remove vértices soltos e funde os duplicados da costura (UV fica nos loops)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5 * k)
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.to_mesh(me); bm.free()
print('cut faces', len(dead))

# 2) carroceria lisa: normais suaves com quebra nos vincos
bpy.ops.object.shade_auto_smooth(angle=math.radians(38))

# --- materiais ---
def mat(name, col, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    return m
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
M_TIRE = mat('tire', srgb('#1a1a1c'), 0, .9)
M_WALL = mat('tirewall', srgb('#232326'), 0, .8)
M_RIM = mat('rim', srgb(spec.get('rim', '#c9ced6')), 1, .28)
M_RIM2 = mat('rimdark', srgb(spec.get('rim2', '#2b2e33')), .6, .45)
M_DISC = mat('disc', srgb('#6d7075'), 1, .5)
M_CAL = mat('caliper', srgb(spec.get('caliper', '#30333a')), .2, .5)
M_WELL = mat('well', srgb('#0b0b0c'), 0, 1)

def obj_from_bm(bm, name, mats):
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    for x in mats: m.materials.append(x)
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    return o

# 3) roda modelada, centrada na origem, eixo em Y, face externa para +Y
def lathe(bm, prof, segs, mi):
    """perfil [(raio, y)] girado em torno de Y"""
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs; ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((rr * ca, y, rr * sa)) for rr, y in prof])
    for i in range(segs):
        A, B = rings[i], rings[(i + 1) % segs]
        for j in range(len(prof) - 1):
            f = bm.faces.new((A[j], A[j + 1], B[j + 1], B[j])); f.material_index = mi; f.smooth = True
    return rings

def prism(bm, quad_in, quad_out, mi):
    """caixa entre dois quadriláteros (frente/fundo) — usada nos raios"""
    a = [bm.verts.new(p) for p in quad_in]; b = [bm.verts.new(p) for p in quad_out]
    faces = [(a[0], a[1], a[2], a[3]), (b[3], b[2], b[1], b[0])]
    for i in range(4): faces.append((a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]))
    for q in faces:
        f = bm.faces.new(q); f.material_index = mi; f.smooth = False

def make_wheel():
    bm = bmesh.new()
    h = tw / 2
    # pneu: banda de rodagem arredondada + flancos (64 segmentos)
    prof = [(rim_r * 1.01, -h * .80), (rim_r * 1.07, -h * .93), (r * .80, -h * 1.0), (r * .93, -h * .97),
            (r * .985, -h * .84), (r, -h * .62), (r, -h * .2), (r, h * .2), (r, h * .62),
            (r * .985, h * .84), (r * .93, h * .97), (r * .80, h * 1.0), (rim_r * 1.07, h * .93), (rim_r * 1.01, h * .80)]
    rings = lathe(bm, prof, 72, 0)
    for ring in rings:  # flancos com material próprio (um pouco mais claros)
        pass
    # aro: tambor + borda polida
    lathe(bm, [(rim_r * 1.01, h * .80), (rim_r * 1.02, h * .86), (rim_r * .97, h * .90), (rim_r * .93, h * .80),
               (rim_r * .93, -h * .70), (rim_r * 1.01, -h * .80)], 72, 2)
    # fundo escuro atrás dos raios (não deixa ver através da roda)
    lathe(bm, [(rim_r * .93, -h * .1), (rim_r * .30, -h * .1), (0.0001, -h * .1)], 48, 3)
    # disco de freio
    lathe(bm, [(rim_r * .80, h * .02), (rim_r * .80, h * .14), (rim_r * .30, h * .14), (rim_r * .30, h * .02)], 48, 4)
    # cubo central + calota
    hub = rim_r * .26
    lathe(bm, [(rim_r * .30, h * .30), (hub, h * .62), (hub * .80, h * .72), (hub * .45, h * .76), (0.0001, h * .77)], 40, 2)
    # raios
    n, style = spec.get('spokes', 5), spec.get('style', 'twin')
    def spoke(a, w_in, w_out, mi, depth=1.0):
        ca, sa = math.cos(a), math.sin(a)
        ux, uz = ca, sa            # direção radial
        px, pz = -sa, ca           # perpendicular no plano da roda
        r0, r1 = hub * .92, rim_r * .95
        y0f, y1f = h * .66 * depth, h * .80   # face (côncava: cubo mais para dentro)
        t = h * .22
        def q(rr, w, yf):
            return [(ux * rr + px * w, yf, uz * rr + pz * w), (ux * rr - px * w, yf, uz * rr - pz * w),
                    (ux * rr - px * w, yf - t, uz * rr - pz * w), (ux * rr + px * w, yf - t, uz * rr + pz * w)]
        prism(bm, q(r0, w_in, y0f), q(r1, w_out, y1f), mi)
    w = rim_r
    for i in range(n):
        a = 2 * math.pi * i / n
        if style == 'twin':      # raio duplo em V
            spoke(a - .085, w * .055, w * .045, 2); spoke(a + .085, w * .055, w * .045, 2)
        elif style == 'split':   # raio dividido, duas cores
            spoke(a - .07, w * .05, w * .05, 2); spoke(a + .07, w * .05, w * .05, 5)
        elif style == 'wide':    # raio largo (SUV)
            spoke(a, w * .11, w * .15, 2)
        else:                    # raio simples
            spoke(a, w * .06, w * .075, 2)
    # pinça de freio (atrás dos raios, em cima)
    ca = [(-rim_r * .25, h * .05, rim_r * .62), (rim_r * .25, h * .05, rim_r * .62), (rim_r * .25, h * .05, rim_r * .88), (-rim_r * .25, h * .05, rim_r * .88)]
    cb = [(x, h * .30, z) for x, _, z in ca]
    prism(bm, ca, cb, 6)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(bm, 'wheel', [M_TIRE, M_WALL, M_RIM, M_WELL, M_DISC, M_RIM2, M_CAL])
    return o

proto = make_wheel()
# caixa de roda escura: tampa o buraco por dentro, atrás do pneu
def well(name, wx, side):
    bm = bmesh.new()
    rr = r * 1.12
    ys = side * (y_out - tw - .01 * k)
    segs = 40
    c = bm.verts.new((wx, ys, cz))
    ring = [bm.verts.new((wx + rr * math.cos(2 * math.pi * i / segs), ys, cz + rr * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        f = bm.faces.new((c, ring[i], ring[(i + 1) % segs]) if side > 0 else (c, ring[(i + 1) % segs], ring[i]))
    o = obj_from_bm(bm, name, [M_WELL]); o.parent = body
    return o

for nm, (wx, side) in wheels.items():
    o = bpy.data.objects.new('wheel_' + nm, proto.data)  # malha compartilhada
    bpy.context.scene.collection.objects.link(o)
    o.location = (wx, side * y_mid, cz)
    if side < 0: o.rotation_euler = (0, 0, math.pi)   # face do aro sempre para fora
    o.parent = body
    well('well_' + nm, wx, side)
bpy.data.objects.remove(proto)

# textura: mantém 2048, nítida
for img in bpy.data.images:
    print('image', img.name, img.size[:])

for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=85, export_yup=True,
                          export_normals=True, export_texcoords=True, export_materials='EXPORT')
print('OK', dst, 'r', round(r, 3), 'rim', round(rim_r, 3), 'tw', round(tw, 3), 'front', round(fx, 3), 'rear', round(rx, 3), 'y_out', round(y_out, 3))
