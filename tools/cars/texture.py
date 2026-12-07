import json,struct,sys,io
from PIL import Image
src,dst,size=sys.argv[1],sys.argv[2],int(sys.argv[3])
d=open(src,'rb').read()
L=struct.unpack('<I',d[12:16])[0];j=json.loads(d[20:20+L]);o=20+L
BL=struct.unpack('<I',d[o:o+4])[0];bin_=d[o+8:o+8+BL]
img_views={im['bufferView'] for im in j.get('images',[])}
used={a['bufferView'] for a in j['accessors'] if 'bufferView' in a}|img_views
remap={}
new=bytearray();views=[]
for i,bv in enumerate(j['bufferViews']):
    if i not in used: continue
    remap[i]=len(views)
    chunk=bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
    if i in img_views:
        im=Image.open(io.BytesIO(chunk)).convert('RGB');print('tex',im.size)
        from PIL import ImageFilter;im=(im.resize((size,size),Image.LANCZOS) if im.size[0]!=size else im).filter(ImageFilter.UnsharpMask(radius=1.2,percent=45,threshold=2));b=io.BytesIO();im.save(b,'JPEG',quality=86,optimize=True,progressive=True);chunk=b.getvalue()
    while len(new)%4:new.append(0)
    bv=dict(bv);bv['byteOffset']=len(new);bv['byteLength']=len(chunk);new+=chunk;views.append(bv)
while len(new)%4:new.append(0)
j['bufferViews']=views
for a in j['accessors']:
    if 'bufferView' in a:a['bufferView']=remap[a['bufferView']]
for im in j.get('images',[]):im['bufferView']=remap[im['bufferView']]
j['buffers']=[{'byteLength':len(new)}]
for im in j.get('images',[]):im['mimeType']='image/jpeg'
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4:js+=b' '
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(new))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(new),0x004E4942)+bytes(new)
open(dst,'wb').write(out);print(dst,len(out))
