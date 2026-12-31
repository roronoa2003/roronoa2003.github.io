// film strips of single motions: node tools/clip.mjs <god> <clip[:t,t,..]> ... -> shots/clip_<clip>.png (three-quarter front, then side)
import {open,ready,helpers} from './h.mjs';const [god,...cl]=process.argv.slice(2);const {p,errs,close}=await open({q:1,w:300,h:300,init:helpers});await ready(p);
await p.evaluate(async g=>{const G=__at;G.manual=true;G.pick=[g,g==='mars'?'vulcan':'mars'];await G.begin('training');document.querySelector('#hud').style.visibility='hidden';G.override=I=>{for(const i of I)for(const k in i)i[k]=typeof i[k]==='number'?0:false};G.w.f[1].pos={x:0,y:0,z:-14};G.camera=()=>{};G.w.step=()=>{}},god);
import fs from 'fs';for(const q of cl){const [n,ts]=q.split(':');const T=await p.evaluate(n=>__at.v[0].lib.clips.get(n).len,n);const L=ts?ts.split(',').map(Number):Array.from({length:10},(_,i)=>+(T*i/9).toFixed(2));
for(const s of[0,1])for(const[i,t]of L.entries()){await p.evaluate(([n,t,s,up])=>{const G=__at,v=G.v[0],f=G.w.f[0];f.pos={x:0,y:up,z:4};f.yaw=0;f.st='ult';f.ground=!up;for(let k=14;k>=0;k--){v.override={c:n,t:Math.max(0,t-k/60),loop:false};G.views(1/60,false)}const a=s?1.57:.55;G.cam.position.set(Math.sin(a)*3.9,1.35+up,4+Math.cos(a)*3.9);G.cam.lookAt(0,1.12+up,4);G.cam.fov=42;G.cam.updateProjectionMatrix();G.render(0)},[n,t,s,/Hover|Judge|Dive|Smite|Ascend|Bound|Chok|Fall|Fight|Struck/.test(n)?.6:0]);await p.screenshot({path:`/tmp/cl${process.pid}_${s}_${i}.png`})}
fs.writeFileSync(`/tmp/cl${process.pid}.json`,JSON.stringify(L));const {execSync}=await import('child_process');execSync(`python3 -c "
from PIL import Image,ImageDraw;import json
L=json.load(open('/tmp/cl${process.pid}.json'));n=len(L);O=Image.new('RGB',(n*240,480));d=ImageDraw.Draw(O)
for s in (0,1):
  for i in range(n): O.paste(Image.open(f'/tmp/cl${process.pid}_{s}_{i}.png').convert('RGB').resize((240,240)),(i*240,s*240)); d.text((i*240+4,s*240+4),'${n} '+str(L[i]),fill=(255,60,60))
O.save('/home/claude/aftertide/shots/clip_${n}.png')"`)}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,3).join('\n')||'clean');await close();
