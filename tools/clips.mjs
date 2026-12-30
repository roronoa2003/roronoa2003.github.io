// records each god's idle, strike and power from the running game, as bone tracks for the website's figures
import fs from 'fs';import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:2,w:320,h:240,init:helpers});await ready(p);
for(const g of ['jupiter','neptune','pluto','mars','mercury','vulcan','diana','minerva']){const r=await p.evaluate(async g=>{const G=__at;G.manual=true;G.pick=[g,g==='mars'?'vulcan':'mars'];await G.begin('training');const v=G.v[0],f=G.w.f[0],e=G.w.f[1];f.locked=false;let K={};G.override=I=>{for(const i of I)for(const k in i)i[k]=typeof i[k]==='number'?0:false;Object.assign(I[0],K)};
 const names=[],nodes=[];const seen=new Set();v.model.traverse(o=>{if(o.isSkinnedMesh)o.skeleton.bones.forEach(b=>{if(!seen.has(b)){seen.add(b);nodes.push(b);names.push(b.name)}})});
 const place=()=>{f.pos.x=0;f.pos.y=0;f.pos.z=0;e.pos.x=0;e.pos.y=0;e.pos.z=-7;f.vel.x=f.vel.y=f.vel.z=0;f.hp=f.max??f.hp;f.en=f.energy=100;if('flow'in f)f.flow=100};
 const rec=(n,fn)=>{const out=[];for(let i=0;i<n;i++){if(fn)fn(i);G.tick(1/60);if(i%2===0){const q=[];const y=v.root.position.y/v.root.scale.y;for(const b of nodes)q.push(b.quaternion.x,b.quaternion.y,b.quaternion.z,b.quaternion.w,b.position.x,b.position.y,b.position.z);out.push(q)}}return out};
 place();for(let i=0;i<150;i++)G.tick(1/60);const idle=rec(300);
 const act=(k,n)=>{f.set('idle');place();K={};for(let i=0;i<60;i++)G.tick(1/60);const st=new Set();const o=rec(n,i=>{K=i<2?{[k]:true}:{};st.add(f.st)});return{o,st:[...st]}};
 const keys=Object.keys((()=>{let z;const s=G.override;G.override=I=>{s(I);z={...I[0]}};G.tick(1/60);G.override=s;return z})());
 const a=act('heavy',110),q=act('q' in{}?'q':(keys.find(k=>/^(s1|q|sp1|spec1|specQ|special1)$/.test(k))||'q'),120);
 return{names,idle,strike:a.o,power:q.o,sa:a.st,sq:q.st,keys,scale:v.root.scale.x,yaw:f.yaw}},g);
 fs.writeFileSync(`/home/claude/web/clips/${g}.json`,JSON.stringify(r));console.log(g,r.names.length,r.idle.length,r.sa.join(),'|',r.sq.join(),'|',r.scale,r.keys.join())}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,4).join('\n')||'clean');await close();
