import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:2,w:900,h:900,init:helpers});await ready(p);
const pairs=[['mars','jupiter'],['neptune','pluto'],['vulcan','mercury'],['diana','minerva']];
await p.evaluate(()=>{window.portrait=(i,d,h,ty,f,off=.5)=>{const G=__at,a=G.w.f[i],b=G.w.f[1-i];const s=Math.atan2(b.pos.x-a.pos.x,b.pos.z-a.pos.z)+off;G.camera=()=>{};G.cam.position.set(a.pos.x+Math.sin(s)*d,h,a.pos.z+Math.cos(s)*d);G.cam.fov=f;G.cam.updateProjectionMatrix();G.cam.lookAt(a.pos.x,ty,a.pos.z)}});
for(const pr of pairs){if(process.argv[2]&&!process.argv[2].includes(pr[0]))continue;await p.evaluate(async pr=>{const G=__at;G.pick=pr;await G.begin('training');G.manual=true;document.querySelector('#load').hidden=true;document.querySelector('#hud').style.display='none';tk(70);const s=document.querySelector('.say');if(s)s.style.display='none';const t=document.querySelector('.tip');if(t)t.style.display='none'},pr);
 for(const i of[0,1]){await p.evaluate(i=>{portrait(i,3.9,1.35,1.02,34);tk(2)},i);await p.waitForTimeout(150);await p.screenshot({path:`shots/c_${pr[i]}.png`});await p.evaluate(i=>{portrait(i,1.35,1.72,1.60,26,.35);tk(2)},i);await p.waitForTimeout(150);await p.screenshot({path:`shots/f_${pr[i]}.png`})}}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n')||'clean');await close();
