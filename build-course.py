"""Assemble the editable race-course scene from the exported Blender assets."""
import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT.parent.parent / "outputs"
DATA = json.loads((ROOT / "campus.json").read_text(encoding="utf-8"))
LAYOUT = json.loads((ROOT / "campus/layout.json").read_text(encoding="utf-8"))
SCALE = LAYOUT["trackScale"]
WIDTH = LAYOUT["roadWidth"]
TRACK = [Vector((x*SCALE, -z*SCALE, 0)) for x,z in DATA["track"]]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def collection(name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group

def material(name,rgb,roughness=1):
    result=bpy.data.materials.new(name)
    result.diffuse_color=(*rgb,1)
    result.use_nodes=True
    shader=result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*rgb,1)
    shader.inputs["Roughness"].default_value=roughness
    return result

def mesh(group,name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    ob=bpy.data.objects.new(name,data)
    group.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def import_model(path,group,name,loc,angle,scale):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported=set(bpy.data.objects)-before
    anchor=bpy.data.objects.new(name,None)
    group.objects.link(anchor)
    for ob in imported:
        if ob.parent not in imported:
            ob.parent=anchor
        for g in list(ob.users_collection):
            g.objects.unlink(ob)
        group.objects.link(ob)
    anchor.location=loc
    anchor.rotation_euler.z=angle
    anchor.scale=scale
    return anchor

paving=collection("Pista, meio-fio e ciclovia")
campus=collection("Prédios da Unicamp")
generic=collection("Edificações do entorno")
cars=collection("Carros no grid")
trees=collection("Vegetação")
rig=collection("Luz do dia e drone")

asphalt=material("Asfalto",(.073,.082,.088))
sidewalk=material("Calçada de concreto",(.47,.45,.39))
curb=material("Meio-fio claro",(.68,.65,.57))
yellow=material("Pintura central",(.73,.51,.16))
bicycle=material("Pavimento da ciclovia",(.37,.17,.18))
lawn=material("Grama",(.135,.199,.068))
trunk=material("Casca",(.128,.09,.053))
leaf=[material("Folhagem %d"%i,(.075+i*.012,.146+i*.016,.048+i*.007)) for i in range(4)]
wall=[material("Alvenaria de entorno %d"%i,(.36+i*.071,.34+i*.058,.30+i*.052)) for i in range(5)]
roof=material("Telhados de entorno",(.29,.26,.23))

normals=[]
for i,point in enumerate(TRACK):
    tangent=(TRACK[(i+1)%len(TRACK)]-TRACK[i-1]).normalized()
    normals.append(Vector((-tangent.y,tangent.x,0)))

def ribbon(name,lo,hi,z,mat,z2=None):
    verts=[]
    for p,n in zip(TRACK,normals):
        a=p+n*lo;b=p+n*hi;a.z=z;b.z=z if z2 is None else z2
        verts.extend([a,b])
    faces=[(2*i,2*i+1,(2*i+3)%len(verts),(2*i+2)%len(verts)) for i in range(len(TRACK))]
    mesh(paving,name,verts,faces,mat)

mesh(paving,"Terreno",[(-470,-470,-.04),(470,-470,-.04),(470,470,-.04),(-470,470,-.04)],[(0,1,2,3)],lawn)
ribbon("Asfalto do circuito",-WIDTH,WIDTH,.024,asphalt)
ribbon("Faixa amarela da pista",-.19,-.085,.03,yellow)
ribbon("Segunda faixa amarela",.085,.19,.03,yellow)
for side in (-1,1):
    ribbon("Calçada",side*WIDTH,side*(WIDTH+3.5),.052,sidewalk)
    ribbon("Face vertical do meio-fio",side*WIDTH,side*WIDTH,.027,curb,.18)
    ribbon("Topo do meio-fio",side*WIDTH,side*(WIDTH+.36),.18,curb)
ribbon("Ciclovia",WIDTH+.44,WIDTH+1.78,.06,bicycle)

for b in LAYOUT["buildings"]:
    p=[(x*SCALE,-z*SCALE) for x,z in b["p"]]
    n=len(p);h=b["h"]*.82
    verts=[(x,y,z) for z in (0,h) for x,y in p]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    roof_face=tuple(range(n,2*n))
    ob=mesh(generic,"Edificação",verts,faces+[roof_face],wall[int(abs(p[0][0]*7+p[0][1]))%len(wall)])
    ob.data.materials.append(roof);ob.data.polygons[-1].material_index=1

for item in LAYOUT["landmarks"]:
    k=item["scale"]
    import_model(ROOT/"campus"/(item["slug"]+".glb"),campus,item["name"],
                 (item["x"],-item["z"],.025),item["angle"],(k,k,item["heightScale"]))

# Armazenar as malhas de árvores uma vez e reutilizá-las com escalas diferentes.
def prototype(kind,mat):
    if kind=="trunk":
        bpy.ops.mesh.primitive_cone_add(vertices=7,radius1=.31,radius2=.18,depth=3.4)
    else:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=2.15)
    ob=bpy.context.object
    data=ob.data
    data.materials.append(mat)
    if kind!="trunk":
        for face in data.polygons: face.use_smooth=True
    bpy.data.objects.remove(ob,do_unlink=True)
    return data

wood=prototype("trunk",trunk)
crowns=[prototype("crown",m) for m in leaf]
rng=random.Random(391)
count=0
all_polys=[[(x*SCALE,-z*SCALE) for x,z in b["p"]] for b in LAYOUT["buildings"]]
all_polys.extend([[(x,-z) for x,z in l["shape"]] for l in LAYOUT["landmarks"]])
boxes=[(min(x for x,y in p)-2,max(x for x,y in p)+2,min(y for x,y in p)-2,max(y for x,y in p)+2) for p in all_polys]
for _ in range(1300):
    x=rng.uniform(-210,166);y=rng.uniform(-166,194)
    if any((x-p.x)**2+(y-p.y)**2<145 for p in TRACK[::3]):continue
    if any(a<=x<=b and c<=y<=d for a,b,c,d in boxes):continue
    factor=rng.uniform(.76,1.35)
    ob=bpy.data.objects.new("Tronco",wood);trees.objects.link(ob);ob.location=(x,y,1.7*factor);ob.scale=(factor,)*3
    for k in range(3):
        a=k*math.tau/3+count*.8
        ob=bpy.data.objects.new("Copa",crowns[(count+k)%len(crowns)]);trees.objects.link(ob)
        ob.location=(x+math.cos(a)*factor,y+math.sin(a)*factor,(4.3+k*.38)*factor)
        ob.scale=(factor,factor,factor*.72)
    count+=1
    if count==340:break

lengths=[4.43,4.07,4.27,3.83,4.02,4.7]
for i,slug in enumerate(("rod","buzz","peta","koba","geraldo","luizinho")):
    idx=(-round((10+(i//2)*8)/(.81)))%len(TRACK)
    forward=(TRACK[(idx+1)%len(TRACK)]-TRACK[idx-1]).normalized()
    pos=TRACK[idx]+normals[idx]*(3 if i%2==0 else -3)
    anchor=import_model(ROOT/"cars"/(slug+".glb"),cars,slug.title(),pos,0,(1,1,1))
    bpy.context.view_layer.update()
    points=[ob.matrix_world@Vector(co) for ob in anchor.children_recursive if ob.type=="MESH" for co in ob.bound_box]
    if not points:continue
    minimum=Vector([min(p[k] for p in points) for k in range(3)])
    maximum=Vector([max(p[k] for p in points) for k in range(3)])
    base=Vector(((minimum.x+maximum.x)/2,(minimum.y+maximum.y)/2,minimum.z))
    pivot=bpy.data.objects.new(slug.title()+" • alinhamento",None);cars.objects.link(pivot)
    for ob in list(anchor.children):
        ob.parent=pivot
    pivot.parent=anchor
    pivot.location=anchor.location-base
    factor=lengths[i]/max((maximum-minimum).x,(maximum-minimum).y)
    anchor.scale=(factor,)*3
    anchor.rotation_euler.z=math.atan2(forward.y,forward.x)

scene.world=bpy.data.worlds.new("Céu diurno")
scene.world.use_nodes=True
tree=scene.world.node_tree
sky=tree.nodes.new("ShaderNodeTexSky")
sky.sky_type="NISHITA";sky.sun_rotation=math.radians(128);sky.sun_elevation=math.radians(37)
tree.links.new(sky.outputs["Color"],tree.nodes["Background"].inputs[0])
tree.nodes["Background"].inputs[1].default_value=.23
data=bpy.data.lights.new("Sol da tarde","SUN");data.energy=1.55;data.angle=math.radians(7)
sun=bpy.data.objects.new("Sol da tarde",data);rig.objects.link(sun)
sun.rotation_euler=(math.radians(33),math.radians(-28),math.radians(-40))
camera=bpy.data.objects.new("Drone da abertura",bpy.data.cameras.new("Drone"))
rig.objects.link(camera);camera.data.lens=27;camera.data.clip_end=1200
scene.camera=camera;scene.render.fps=24
scene.frame_end=len(LAYOUT["landmarks"])*8*24
for i,l in enumerate(LAYOUT["landmarks"]+[LAYOUT["landmarks"][0]]):
    for j in range(3):
        f=1+i*8*24+j*3*24
        if f>scene.frame_end+1:break
        angle=l["angle"]-.85+j*.59
        tx,ty=l["x"],-l["z"]
        camera.location=(tx+math.sin(angle)*28,ty-math.cos(angle)*28,18+5*math.sin(j*math.pi/2))
        camera.rotation_euler=(Vector((tx,ty,4))-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.keyframe_insert(data_path="location",frame=f)
        camera.keyframe_insert(data_path="rotation_euler",frame=f)
scene.render.engine="CYCLES"
scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=1280;scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(OUTPUT/"Campus-v1.0.png")
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/"Rebimbocas-Run-v1.0.blend"))
bpy.ops.render.render(write_still=True)
