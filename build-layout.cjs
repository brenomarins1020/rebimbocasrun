const fs=require('node:fs'), d=JSON.parse(fs.readFileSync('campus.json','utf8')),scale=.27, roadWidth=8;
const track=d.track.map(p=>p.map(v=>v*scale));
const roadSamples=d.roads.flatMap(r=>r.slice(1).flatMap(([x,z],i)=>{
 const [a,b]=r[i],steps=Math.max(1,Math.ceil(Math.hypot(x-a,z-b)*scale/1.5));
 return Array.from({length:steps+1},(_,k)=>[(a+(x-a)*k/steps)*scale,(b+(z-b)*k/steps)*scale]);
}));
const usable=(poly)=>!touches(poly,roadWidth+3.75)&&!touches(poly,4.25,roadSamples);
const mapBox=[Math.min(...track.map(p=>p[0]))-10,Math.max(...track.map(p=>p[0]))+10,
 Math.min(...track.map(p=>p[1]))-10,Math.max(...track.map(p=>p[1]))+10];
function nearest(x,z){
 let idx=0,dist=Infinity;
 track.forEach(([a,b],i)=>{const p=Math.hypot(x-a,z-b);if(p<dist){dist=p;idx=i}});
 return {idx,dist};
}
function touches(poly,clearance,points=track){
 const x0=Math.min(...poly.map(p=>p[0]))-clearance,x1=Math.max(...poly.map(p=>p[0]))+clearance;
 const z0=Math.min(...poly.map(p=>p[1]))-clearance,z1=Math.max(...poly.map(p=>p[1]))+clearance;
 for(const [x,z] of points){
  if(x<x0||x>x1||z<z0||z>z1)continue;
  let inside=false;
  for(let i=0,j=poly.length-1;i<poly.length;j=i++){
   const [a,b]=poly[j],[c,e]=poly[i],u=c-a,v=e-b;
   if((e>z)!==(b>z)&&x<(a-c)*(z-e)/(b-e)+c)inside=!inside;
   const t=Math.min(1,Math.max(0,((x-a)*u+(z-b)*v)/(u*u+v*v||1)));
   if(Math.hypot(x-a-u*t,z-b-v*t)<clearance)return true;
  }
  if(inside)return true;
 }
 return false;
}
const definitions=[
 ['fecfau','FECFAU',[101],.71,.78],['feq','FEQ',[127],.54,.75],
 ['fem','FEM',[124],.87,.85],['fea','FEA',[273],.58,.75],
 ['ciclo','Ciclo Básico II',[245,246],.72,.87],['ru','RU',[247],.74,.84],
 ['fef','FEF',[252],.68,.77],['iq','IQ',[256],.65,.80],
 ['ciclo1','Ciclo Básico I',[257,348],.63,.85]
];
function bounds(slug){
 const b=fs.readFileSync('campus/'+slug+'.glb');
 const gl=JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));
 const pos=gl.meshes.flatMap(m=>m.primitives.map(p=>gl.accessors[p.attributes.POSITION]));
 return [0,2].map(c=>[Math.min(...pos.map(a=>a.min[c])),Math.max(...pos.map(a=>a.max[c]))]);
}
const replacements=new Set(),landmarks=[];
for(const [slug,name,ids,oldScale,oldHeight] of definitions){
 const modelScale=oldScale*1.29,heightScale=oldHeight*1.32;
 const poly=ids.flatMap(i=>d.blds[i].p);
 const center=[0,1].map(k=>(Math.min(...poly.map(p=>p[k]))+Math.max(...poly.map(p=>p[k])))*scale/2);
 const {idx,dist}=nearest(...center),[rx,rz]=track[idx];
 const angle=Math.atan2(rx-center[0],rz-center[1]),c=Math.cos(angle),s=Math.sin(angle);
 const ux=(center[0]-rx)/dist,uz=(center[1]-rz)/dist;
 const [[x0,x1],[z0,z1]]=bounds(slug);
 let chosen=null;
 const candidates=[];
 for(let away=-38;away<=72;away+=2)for(let lateral=-56;lateral<=56;lateral+=2){
   const x=center[0]+ux*away-uz*lateral,z=center[1]+uz*away+ux*lateral;
   candidates.push({x,z,cost:Math.abs(away)*(away<0?1.15:1)+Math.abs(lateral)*1.15});
 }
 candidates.sort((a,b)=>a.cost-b.cost);
 for(const {x,z} of candidates){
   const shape=[[x0,z0],[x1,z0],[x1,z1],[x0,z1]].map(([a,b])=>[x+(c*a+s*b)*modelScale,z+(-s*a+c*b)*modelScale]);
   if(x>mapBox[0]-10&&x<mapBox[1]+10&&z>mapBox[2]-10&&z<mapBox[3]+10&&usable(shape)&&!landmarks.some(l=>overlaps(shape,l.shape))){chosen={x,z,shape};break}
 }
 if(!chosen)throw Error('Obstructed '+slug);
 const {x,z,shape}=chosen;
 ids.forEach(id=>replacements.add(id));
 landmarks.push({slug,name,x,z,angle,scale:modelScale,heightScale,shape});
}
function overlaps(poly,shape){
 const x0=Math.min(...shape.map(p=>p[0]))-.25,x1=Math.max(...shape.map(p=>p[0]))+.25;
 const z0=Math.min(...shape.map(p=>p[1]))-.25,z1=Math.max(...shape.map(p=>p[1]))+.25;
 return ![0,1].some(k=>Math.max(...poly.map(p=>p[k]))<(k?z0:x0)||Math.min(...poly.map(p=>p[k]))>(k?z1:x1));
}
const buildings=d.blds.filter((b,i)=>{
 if(replacements.has(i)||((i*59)%97)>57)return false;
 const poly=b.p.map(p=>p.map(v=>v*scale));
 return usable(poly)&&!landmarks.some(l=>overlaps(poly,l.shape));
});
fs.writeFileSync('campus/layout.json',JSON.stringify({landmarks,buildings,trackScale:scale,roadWidth,mapBox}));
console.log('Clean buildings',buildings.length,'landmarks',landmarks.length);
