import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:3,w:1280,h:720,init:helpers});await ready(p);const tag=process.argv[2]||'w';
await p.evaluate(async()=>{const G=__at;G.manual=true;G.pick=['mars','jupiter'];await G.begin('training');document.querySelector('#hud').style.visibility='hidden';tk(20);G.camera=()=>{}});
const V=[[-9,2.2,9,4,2,-6,52],[0,1.6,12,0,2.4,-10,50],[12,3.2,3,-10,3,-6,55],[2,.9,6,8,1.6,-9,40],[-6,1.5,-3,-15,4,-10,45],[0,14,24,0,0,-8,55]];
for(const s of(process.argv[3]||'day').split(',')){await p.evaluate(s=>{if(__at.sky!==s)__at.setSky(s)},s);for(let i=0;i<V.length;i++){await p.evaluate(v=>{const c=__at.cam;c.position.set(v[0],v[1],v[2]);c.fov=v[6];c.updateProjectionMatrix();c.lookAt(v[3],v[4],v[5]);tk(3)},V[i]);await p.screenshot({path:`shots/${tag}_${s}_${i}.png`})}}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
