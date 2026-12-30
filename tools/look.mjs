import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:3,w:1600,h:900,init:helpers});await ready(p);
await p.evaluate(async()=>{const G=__at;G.pick=['mars','jupiter'];await G.begin('training');G.manual=true;document.querySelector('#load').hidden=true;tk(100);document.querySelector('.say').classList.remove('on')});
const tag=process.argv[2]||'a';await p.waitForTimeout(300);await p.screenshot({path:`shots/${tag}_play.png`});
const V={wide:[[12,2.2,11],[-8,4,-12],50],ground:[[3,1.2,6],[-9,2,-12],40],rim:[[-6,2.2,-8],[-14,4,16],50],hero:'face',body:'body'};
for(const k in V){await p.evaluate(v=>{document.querySelector('#hud').style.display='none';const G=__at;G.camera=()=>{};let P,L,f;if(typeof v==='string'){const a=G.w.f[0],b=G.w.f[1];const s=Math.atan2(b.pos.x-a.pos.x,b.pos.z-a.pos.z)+.5;const d=v==='face'?1.1:3;const h=v==='face'?1.6:1.15;P=[a.pos.x+Math.sin(s)*d,h+.1,a.pos.z+Math.cos(s)*d];L=[a.pos.x,h,a.pos.z];f=v==='face'?28:40}else[P,L,f]=v;G.cam.position.set(...P);G.cam.fov=f;G.cam.updateProjectionMatrix();G.cam.lookAt(...L);tk(3)},V[k]);await p.waitForTimeout(300);await p.screenshot({path:`shots/${tag}_${k}.png`})}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n')||'clean');await close();
