import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "campus"
OUTPUT = ROOT.parent.parent / "outputs"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def material(name, hex_color, roughness=.74, metallic=0):
    def linear(c):
        return c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4
    rgb = [linear(int(hex_color[i:i+2],16)/255) for i in (0,2,4)]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb,1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = m.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return m

white = material("Concreto pintado", "E5E1D2")
concrete = material("Concreto aparente", "B3AA97")
grey = material("Pavimento", "756C61")
dark = material("Aço escuro", "303838", .53, .18)
glass = material("Vidro azul fumê", "3E6171", .28, .26)
glass_dark = material("Vidro sombreado", "2C444E", .36, .19)
brick = material("Tijolo aparente", "A7583A")
brick_light = material("Tijolo tostado", "B97151")
brick_dark = material("Tijolo sombreado", "854C38")
blue = material("Aço azul", "295B82", .48, .18)
roof = material("Chapa galvanizada", "ABAFAA", .58, .36)
roof_light = material("Cobertura metálica clara", "D7DFDD", .55, .32)
olive = material("Aço pintado verde", "666E57")
purple = material("Estrutura vinho", "693F41")
cream = material("Alvenaria clara", "CAB990")
walk = material("Piso intertravado", "988672")
grass = material("Gramado", "6B7350")
mark = material("Faixa clara", "E1D9BD")
sign = material("Letras azul marinho", "213A4E", .58)
dark_blue = material("Revestimento azul", "314653", .63)
tile = material("Revestimento branco", "EEEADF")
water = material("Água da piscina", "4796AB", .32, .19)

collection = None

def mesh(name, verts, faces, mat, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    if smooth:
        for face in data.polygons:
            face.use_smooth = True
    return obj

def box(name,x,y,z,w,d,h,mat,angle=0):
    c,s = math.cos(angle),math.sin(angle)
    verts=[(x+c*a-s*b,y+s*a+c*b,z+k) for k in (0,h)
           for a,b in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
    return mesh(name,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

def letters(label,x,y,z,size,mat=sign):
    data=bpy.data.curves.new(label,"FONT")
    data.body=label
    data.size=size
    data.align_x="CENTER"
    data.align_y="CENTER"
    data.space_line=.95
    data.extrude=.005
    obj=bpy.data.objects.new(label,data)
    collection.objects.link(obj)
    obj.location=(x,y,z)
    obj.rotation_euler.x=math.pi/2
    obj.data.materials.append(mat)

def front_windows(x,y,z,w,h,bays,mat=glass,frames=concrete):
    step=w/bays
    for i in range(bays):
        px=x-w/2+(i+.5)*step
        box("Vidro",px,y,z,step*.82,.08,h,mat if i%4 else glass_dark)
        box("Montante",px,y-.052,z,.065,.04,h,frames)
        box("Travessa",px,y-.052,z+h*.38,step*.82,.04,.06,frames)

def ribbed_wall(x,y,w,h,floors,bays,base=brick):
    box("Alvenaria",x,y+.83,0,w,1.7,h,base)
    step=w/bays
    for i in range(bays+1):
        xx=x-w/2+i*step
        box("Pilar",xx,y-.18,0,.31,.48,h,concrete if base==brick else brick_dark)
    for floor in range(floors):
        z=.56+(h-.95)*floor/floors
        front_windows(x,y-.07,z,w,(h/floors)*.57,bays)

def frame_canopy(x,y,z,w,d,mat=dark,skin=roof):
    box("Cobertura do acesso",x,y,z,w,d,.13,skin)
    for yy in (y-d/2,y+d/2):
        box("Viga metálica",x,yy,z-.19,w,.13,.19,mat)
        for i in range(max(3,int(w/4))):
            xx=x-w/2+.32+(w-.64)*i/(max(3,int(w/4))-1)
            box("Coluna do acesso",xx,yy,0,.14,.14,z,mat)
    for i in range(max(2,int(w/.7))):
        xx=x-w/2+.30+i*.7
        box("Nervura da cobertura",xx,y,z+.12,.035,d,.045,skin)

def brick_courses(x,y,w,h):
    for i in range(1,int(h/.20)):
        box("Junta horizontal",x,y,i*.2,w,.018,.012,brick_light)
    for i in range(int(w/.55)):
        for j in range(2,int(h/.4)):
            xx=x-w/2+.28+(i+(j%2)*.5)*.55
            if xx<x+w/2:
                box("Junta vertical",xx,y,j*.4,.015,.022,.19,brick_light)

def fec():
    box("Ala didática azul",-7,1,0,12,10,7.5,dark_blue)
    box("Empena branca",3,0,0,12,12,10.3,white)
    box("Platibanda",3,0,10.3,12.12,12.12,.33,white)
    box("Casa de máquinas",3,2.2,10.54,5.7,5,1.25,white)
    box("Painel de vidro",-7,-4.02,1,10,.09,5.75,glass_dark)
    for j in range(7):
        z=1+j*.83
        box("Travessa do painel",-7,-4.09,z,10.1,.10,.06,tile)
    for i in range(10):
        box("Montante do painel",-11.8+i*1.07,-4.09,1,.06,.1,5.75,tile)
    for i in range(7):
        yy=-5.3+i*1.7
        box("Brise vertical",-3.17,yy,.4,.34,.32,9.30,concrete)
        for z in (2.8,5.0,7.2):
            box("Apoio do brise",-3.48,yy,z,.44,.21,.14,concrete)
    letters("Faculdade de\nEngenharia Civil,\nArquitetura e\nUrbanismo",3,-6.055,6.75,.69)
    box("Passeio",-1,-6.78,0,24,1.48,.10,walk)

def feq():
    box("Bloco principal",0,.65,0,26,10,7.95,brick)
    box("Empena em tijolo",-8.5,-4.18,0,9.0,.52,7.9,brick)
    brick_courses(-8.5,-4.46,8.92,7.86)
    ribbed_wall(4.45,-4.51,16.9,7.86,2,9,brick_light)
    box("Platibanda",0,.75,7.92,26.24,10.72,.40,brick)
    box("Cobertura",0,1.4,8.10,25.4,9.45,.14,roof)
    for i in range(7):
        box("Lanternim",-10+i*3.3,2,8.22,.30,4.2,.55,roof_light)
    frame_canopy(4.05,-6.35,3.08,17.4,3.35)
    box("Piso da entrada",3,-6.76,0,20,4.15,.085,walk)
    box("Cancela",6.8,-8.35,.89,6.2,.11,.10,white)
    for i in range(5):
        box("Faixa da cancela",4.25+i*1.12,-8.414,.89,.40,.018,.10,brick_dark)
    box("Poste da cancela",3.7,-8.35,.09,.26,.28,.88,brick)
    letters("FACULDADE DE\nENGENHARIA\nQUÍMICA",-9,-4.47,6.15,.65)

def fem():
    box("Corpo principal",0,4.35,0,25,9.1,8.0,brick)
    ribbed_wall(0,-.18,25,8.0,3,13)
    for side in (-1,1):
        box("Ala lateral",side*10.7,-4.55,0,3.7,9.2,8.2,white)
        box("Cobertura lateral",side*10.7,-4.55,8.2,3.95,9.44,.17,roof_light)
        for j in range(8):
            yy=-8.5+j*1.04
            box("Brise da ala",side*8.68,yy,0,.33,.24,8.08,concrete)
            for z in (1.13,3.63,6.08):
                box("Vidro da ala",side*8.83,yy+.46,z,.08,.64,1.37,glass)
    box("Cobertura do corpo principal",0,4.35,8.0,25.14,9.28,.18,roof_light)
    box("Faixa do letreiro",0,-.42,7.74,16,.21,.69,white)
    letters("FACULDADE DE ENGENHARIA MECÂNICA",0,-.548,8.09,.57)
    for x in (-5.4,0,5.4):
        barrel("Toldo azul",x,-4.8,2.8,5.25,2.5,.67,blue,vertical=False)
        for xx in (x-2.42,x+2.42):
            box("Pé do toldo",xx,-5.77,0,.13,.15,2.82,tile)
    box("Pátio de entrada",0,-5.2,0,17.25,10.0,.075,walk)

def fea():
    for x,y,w,d in [(-3,0,17,8),(9.5,3.7,8,6)]:
        box("Bloco em alvenaria",x,y,0,w,d,6.4,brick)
        for z in (.8,3.85):
            front_windows(x,y-d/2-.07,z,w,1.53,7)
        for i in range(8):
            xx=x-w/2+i*w/7
            box("Pilar estrutural",xx,y-d/2-.20,0,.32,.57,6.42,cream)
        for z in (2.52,5.78,6.30):
            box("Viga de concreto",x,y-d/2-.16,z,w+.13,.42,.26,cream)
        box("Platibanda",x,y,6.39,w+.2,d+.21,.32,concrete)
    box("Totem branco",4,-6,.02,2.42,.28,3.12,tile)
    letters("FEA",4,-6.149,2.48,.84)
    letters("Faculdade de Engenharia\nde Alimentos",4,-6.151,1.64,.235)
    letters("School of Food\nEngineering",4,-6.152,.87,.205)
    box("Calçada",0,-5.1,0,23,2.1,.085,walk)

def arc_band(name, inner, outer, a, b, low, high, mat, parts=32):
    verts=[]
    for i in range(parts+1):
        t=a+(b-a)*i/parts
        for radius,z in ((inner,low),(outer,low),(outer,high),(inner,high)):
            verts.append((radius*math.sin(t),8-radius*math.cos(t),z))
    faces=[(3,2,1,0)]
    for i in range(parts):
        index=i*4
        faces.extend((index+j,index+4+j,index+4+(j+1)%4,index+(j+1)%4) for j in range(4))
    faces.append(tuple(parts*4+i for i in range(4)))
    obj=mesh(name,verts,faces,mat)
    for face in obj.data.polygons:
        if face.index%4 in (0,2):
            face.use_smooth=True
    return obj

def ciclo():
    a,b=-1.0,1.0
    for z in (.18,2.30,4.39,6.50):
        arc_band("Laje curva",7.8,14.4,a,b,z,z+.28,white)
    for z in (.51,2.65,4.74):
        arc_band("Galeria envidraçada",8.07,13.5,a,b,z,z+1.55,glass_dark)
        for i in range(25):
            t=a+i*(b-a)/24
            x,y=13.64*math.sin(t),8-13.64*math.cos(t)
            box("Pilar radial",x,y,z-.28,.22,.61,1.93,concrete,t)
    arc_band("Cobertura do CB II",7.45,14.65,a,b,6.81,7.06,roof_light)
    for lo,hi in ((-.85,-.48),(-.36,.04),(.17,.53),(.64,.88)):
        arc_band("Lanternim curvo",9.2,10.9,lo,hi,7.06,7.37,white,8)
    box("Volume da entrada",-.1,-.66,0,5.0,3.6,2.6,concrete)
    box("Vidros da entrada",-.1,-2.49,.14,4.75,.10,2.10,glass)
    box("Letreiro do acesso",-.1,-2.56,2.06,4.85,.13,.48,white)
    letters("CICLO BÁSICO II",-.1,-2.635,2.3,.33)
    arc_band("Passeio da praça",14.7,16.6,a,b,.02,.095,walk)

def ru():
    box("Refeitório",0,2.4,0,24,11.4,4.5,brick)
    box("Cobertura do refeitório",0,2.4,4.5,24.32,11.72,.19,roof)
    for i in range(28):
        box("Nervura",-11.65+i*.85,2.4,4.67,.05,11.65,.045,roof_light)
    for x in (-6.2,5.9):
        front_windows(x,-3.34,.7,9.4,2.61,6)
    for x in (-9.5,-4.8,0,4.8,9.5):
        box("Coluna da fachada",x,-3.39,0,.27,.35,4.45,cream)
    frame_canopy(0,-6.27,3.05,17.7,5.5,purple,roof)
    box("Piso intertravado",0,-6.8,0,19,6.5,.08,walk)
    box("Viga do letreiro",0,-9.03,2.63,10.85,.13,.45,purple)
    letters("RESTAURANTE UNIVERSITÁRIO",0,-9.104,2.85,.43,white)

def barrel(name,x,y,z,w,d,h,mat,vertical=True):
    verts=[]
    for i in range(25):
        p=math.pi*i/24
        a=w*.5*math.cos(p)
        zz=z+h*math.sin(p)
        verts.extend([(x+a,y-d/2,zz),(x+a,y+d/2,zz)] if vertical
                     else [(x-w/2,y+d*.5*math.cos(p),zz),(x+w/2,y+d*.5*math.cos(p),zz)])
    faces=[(i*2,i*2+2,i*2+3,i*2+1) for i in range(24)]
    faces += [tuple(range(0,50,2)),tuple(reversed(range(1,50,2)))]
    shell=mesh(name,verts,faces,mat)
    for poly in shell.data.polygons[:24]:
        poly.use_smooth=True

def fef():
    box("Base de tijolo",2,1,0,17,19,2.32,brick)
    barrel("Abóbada do ginásio",2,1,2.31,17.7,19.65,5.8,roof_light)
    box("Lanternim",2,1,8.07,.76,15.1,.24,white)
    for x in (-8.8,12.7):
        box("Beiral metálico",x-(2 if x>0 else -2.05),1,2.24,1.05,19.75,.15,roof_light)
    for x in (-11.5,):
        box("Edifício de apoio",x,0,0,5,16,5.72,white)
        ribbed_wall(x,-8.2,5,5.72,2,3)
        for j in range(12):
            yy=-7+j*1.24
            box("Faixa de tijolo",x-2.55,yy,.33,.12,.38,5.36,brick)
            box("Vidro vertical",x-2.55,yy+.55,1.3,.075,.54,3.68,glass)
    box("Deck da piscina",12.6,5.1,0,5.9,13.3,.10,walk)
    box("Piscina",12.6,5.1,.08,4.25,11.7,.04,water)
    for x in (11.7,12.6,13.5):
        box("Raia",x,5.1,.122,.026,11.63,.006,white)
    box("Faixa de entrada",2,-8.88,.12,12,.27,.50,concrete)
    letters("GINÁSIO DA FEF",2,-9.04,.38,.36,white)

def iq():
    box("Laboratórios",0,1,0,22,13.5,7.9,white)
    box("Prumada de vidro",-7,-5.83,.3,7.4,.10,7.45,glass_dark)
    for j in range(7):
        box("Travessa do pano de vidro",-7,-5.9,.64+j*1.12,7.45,.045,.045,dark)
    for z in (1.3,3.7,6.16):
        front_windows(3.1,-5.83,z,11.9,1.2,4)
    for x in (-10.4,-2.4,4.5,10.2):
        box("Faixa estrutural",x,-6.05,0,.35,.43,8,white)
    box("Platibanda",0,1,7.9,22.31,13.76,.23,white)
    for x in (-7.5,7.5):
        box("Equipamentos de cobertura",x,2,8.10,2.1,3.05,.60,roof)
    box("Anexo térreo",5,9.15,0,10,5.5,3.4,brick)
    box("Cobertura do anexo",5,9.15,3.40,10.32,5.7,.16,roof_light)
    letters("INSTITUTO DE QUÍMICA",3.2,-5.96,7.55,.36)

def round_volume(name,x,y,z,r0,r1,h,mat):
    segments=48
    verts=[]
    for radius,up in ((r0,z),(r1,z+h)):
        verts.extend((x+radius*math.cos(i*math.tau/segments),y+radius*math.sin(i*math.tau/segments),up)
                     for i in range(segments))
    faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
    faces.extend((i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments))
    obj=mesh(name,verts,faces,mat)
    for face in obj.data.polygons[2:]:
        face.use_smooth=True

def ciclo1():
    for x in (-8.3,8.3):
        y=1.9
        round_volume("Base do auditório",x,y,0,7.3,7.3,3.25,concrete)
        round_volume("Faixa de vidro recuada",x,y,1.3,7.36,7.36,1.13,glass_dark)
        round_volume("Laje circular de concreto",x,y,3.25,7.73,7.73,.53,white)
        round_volume("Cobertura radial",x,y,3.78,7.35,.43,1.28,roof_light)
        round_volume("Claraboia",x,y,5.06,.43,.43,.13,roof)
        for j in range(12):
            a=math.tau*j/12
            box("Junta radial",x+7.36*math.cos(a),y+7.36*math.sin(a),.42,.23,.24,2.72,concrete,a)
    box("Passarela",0,1.9,1.15,4.4,2.35,.37,concrete)
    box("Cobertura da passarela",0,1.9,3.0,4.4,2.45,.28,roof)
    for x,y,a in [(-10,-7.15,.13),(0,-7.85,0),(10,-7.15,-.13)]:
        box("Ala administrativa",x,y,0,10.23,4.5,3.45,brick)
        box("Platibanda da ala",x,y,3.45,10.36,4.58,.23,concrete,a)
        for j in range(18):
            box("Chapa corrugada",x-4.9+j*.55,y,3.66,.11,4.43,.13,roof,a)
        front_windows(x,y-2.3,.55,9.6,1.8,6)
    letters("CICLO BÁSICO I",0,-10.14,2.96,.44,tile)

def export(slug,title,model):
    global collection
    collection=bpy.data.collections.new(title)
    scene.collection.children.link(collection)
    model()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in collection.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=collection.objects[0]
    bpy.ops.object.convert(target="MESH")
    # Unir por prédio reduz objetos. Os materiais continuam editáveis no Blender.
    bpy.ops.object.join()
    obj=bpy.context.object
    obj.name=title
    bpy.ops.export_scene.gltf(filepath=str(PUBLIC/(slug+".glb")),export_format="GLB",
                             use_selection=True,export_apply=True,export_texcoords=False)
    return obj

models=[
    ("fecfau","FECFAU",fec),("feq","Engenharia Química",feq),("fem","Engenharia Mecânica",fem),
    ("fea","Engenharia de Alimentos",fea),("ciclo","Ciclo Básico II",ciclo),
    ("ru","Restaurante Universitário",ru),("fef","Ginásio da FEF",fef),("iq","Instituto de Química",iq),("ciclo1","Ciclo Básico I",ciclo1),
]
objects=[]
for i,(slug,title,model) in enumerate(models):
    obj=export(slug,title,model)
    # Posicionar após exportar para que cada GLB tenha origem no próprio prédio.
    obj.location.x+=(i%5-2)*34
    obj.location.y+=(.5-i//5)*29
    objects.append(obj)

collection=bpy.data.collections.new("Estúdio")
scene.collection.children.link(collection)
box("Base de apresentação",0,0,-.22,184,67,.21,grass)
scene.world=bpy.data.worlds.new("Luz ambiente")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.65,.75,.9,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=.48

def point_at(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

sun_data=bpy.data.lights.new("Sol","SUN")
sun_data.energy=2.6
sun_data.angle=math.radians(8)
sun=bpy.data.objects.new("Sol",sun_data)
collection.objects.link(sun)
sun.location=(20,-42,68)
point_at(sun,(0,0,0))
cam=bpy.data.objects.new("Câmera",bpy.data.cameras.new("Câmera"))
collection.objects.link(cam)
cam.location=(7,-104,101)
point_at(cam,(0,0,2.5))
cam.data.type="ORTHO"
cam.data.ortho_scale=183
scene.camera=cam
scene.render.engine="CYCLES"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=1600
scene.render.resolution_y=880
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=str(OUTPUT/"Predios-Unicamp.png")
bpy.ops.object.select_all(action="DESELECT")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/"Predios-Unicamp.blend"))
bpy.ops.render.render(write_still=True)
