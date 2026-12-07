import json
from pathlib import Path
from shapely import LineString, Point, box, constrained_delaunay_triangles, union_all
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree

d=json.loads(Path('campus.json').read_text(encoding='utf8'))
layout=json.loads(Path('campus/layout.json').read_text(encoding='utf8'))
scale=layout['trackScale']
width=layout['roadWidth']
pts=[(x*scale,z*scale) for x,z in d['track']]
left,right,near,far=layout['mapBox']
bounds=box(left,near,right,far)
line=LineString(pts+[pts[0]])
road=line.buffer(width,quad_segs=6)

def line_parts(geometry):
    if geometry.geom_type=='LineString':
        return [geometry] if geometry.length>=9 else []
    return [part for item in getattr(geometry,'geoms',[]) for part in line_parts(item)]

paths=[]
for raw in d['roads']:
    if len(raw)<2:continue
    route=LineString([(x*scale,z*scale) for x,z in raw]).intersection(bounds)
    paths.extend(line_parts(route))

# A via lateral precisa dar continuação à malha em cada ponta.
# Corredores curtos, fileiras de vagas e acessos internos não viram faixas de asfalto.
tree=STRtree(paths)
def linked(endpoint, index, source):
    if line.distance(endpoint)<1.6 or bounds.boundary.distance(endpoint)<1.5:return True
    for i in tree.query(endpoint.buffer(1.22)):
        if i!=index and paths[i].length>=source and paths[i].distance(endpoint)<1.22:return True
    return False

retained=[]
for i,path in enumerate(paths):
    first,last=Point(path.coords[0]),Point(path.coords[-1])
    if first.distance(last)<3.0 or not (linked(first,i,16) and linked(last,i,16)):continue
    if path.length<18 and line.distance(first)>1.6 and line.distance(last)>1.6:continue
    outside=path.difference(road)
    if outside.length<5:continue
    retained.append(path.simplify(.09))

auxiliary=union_all([path.buffer(2.22,quad_segs=5) for path in retained]).intersection(bounds)
asphalt=road.union(auxiliary)
curb=line.buffer(width+.28,quad_segs=6).difference(asphalt).difference(auxiliary.buffer(.08))
walk=line.buffer(width+2.85,quad_segs=6).difference(line.buffer(width+.28,quad_segs=6)).difference(auxiliary.buffer(.12))
cycle=line.offset_curve(-width-1.33).buffer(.57,quad_segs=5).intersection(walk)
walk=walk.difference(cycle)
def encode(geo):
    vertices=[];lookup={};indices=[]
    for t in constrained_delaunay_triangles(geo).geoms:
        for x,z in list(orient(t,sign=-1).exterior.coords)[:3]:
            pair=(round(x,4),round(z,4))
            if pair not in lookup:
                lookup[pair]=len(vertices)//2;vertices.extend(pair)
            indices.append(lookup[pair])
    return [vertices,indices]
data={key:encode(geom) for key,geom in [('asphalt',asphalt),('sidewalk',walk),('curb',curb),('cycle',cycle)]}
data['sideRoads']=[[[round(x,3),round(z,3)] for x,z in path.coords] for path in retained]
Path('campus/pavement.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
print(f'{len(retained)} vias laterais de {len(paths)} traços no mapa')
