import json
from pathlib import Path
from shapely import LineString, box, constrained_delaunay_triangles, union_all
from shapely.geometry.polygon import orient

d=json.loads(Path('campus.json').read_text(encoding='utf8'))
layout=json.loads(Path('campus/layout.json').read_text(encoding='utf8'))
scale=layout['trackScale'];width=layout['roadWidth']
pts=[(x*scale,z*scale) for x,z in d['track']]
lo=min(p[0] for p in pts)-10;hi=max(p[0] for p in pts)+10
bottom=min(p[1] for p in pts)-10;top=max(p[1] for p in pts)+10
bounds=box(lo-17,bottom-17,hi+17,top+17)
line=LineString(pts+[pts[0]])
road=line.buffer(width,quad_segs=5).simplify(.065)
secondary=union_all([LineString([(x*scale,z*scale) for x,z in r]).intersection(bounds).buffer(3.6,quad_segs=3)
                     for r in d['roads'] if len(r)>1]).intersection(bounds).difference(road).simplify(.13)
curb=line.buffer(width+.32,quad_segs=5).difference(road).difference(secondary.buffer(.12))
walk=line.buffer(width+3.5,quad_segs=5).difference(line.buffer(width+.32,quad_segs=5)).difference(secondary.buffer(.12))
cycle=line.offset_curve(-width-1.32).buffer(.63,quad_segs=3).intersection(walk)
def encode(geo):
    vertices=[]; lookup={}; indices=[]
    for t in constrained_delaunay_triangles(geo).geoms:
        for x,z in list(orient(t,sign=-1).exterior.coords)[:3]:
            pair=(round(x,3),round(z,3))
            if pair not in lookup:
                lookup[pair]=len(vertices)//2;vertices.extend(pair)
            indices.append(lookup[pair])
    return [vertices,indices]
data={key:encode(geom) for key,geom in [('asphalt',road),('streets',secondary),('sidewalk',walk),('curb',curb),('cycle',cycle)]}
Path('campus/pavement.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
