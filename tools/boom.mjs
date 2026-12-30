import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:3,w:1280,h:720,init:helpers});await ready(p);
await p.evaluate(async()=>{const G=__at;G.pick=['vulcan','neptune'];await G.begin('training');G.manual=true;document.querySelector('#load').hidden=true;tk(60);document.querySelector('.say').classList.remove('on');document.querySelector('#hud').style.display='none';G.camera=()=>{};window.look=(P,L,f)=>{G.cam.position.set(...P);G.cam.fov=f;G.cam.updateProjectionMatrix();G.cam.lookAt(...L)}});
const tag=process.argv[2]||'x';const shot=async n=>{await p.waitForTimeout(150);await p.screenshot({path:`shots/${tag}_${n}.png`})};
for(const s of ['sunset','storm','moon']){await p.evaluate(s=>{__at.setSky(s);look([7,1.5,7.5],[-6,2.6,-10],46);tk(4)},s);await shot(s)}
await p.evaluate(()=>{__at.setSky('day');look([7,1.7,7.5],[0,1.2,0],44);__at.fx.blast({x:0,y:0,z:0},1.2,{fire:1});__at.ar.mark(0,0,1.8,.6,.8);__at.stones({x:0,y:0,z:0},16,7);tk(9)});await shot('boom1');
await p.evaluate(()=>tk(22));await shot('boom2');
await p.evaluate(()=>{const A=__at.ar;const V=__at.cam.position.constructor;let b=null,bd=1e9;A.lay.items.forEach((it,k)=>{if(it.t==='col'&&it.x[1]<2){const d=Math.hypot(it.x[0]+8,it.x[2]+15);if(d<bd){bd=d;b=it}}});window.B=b;look([b.x[0]*.35,1.7,b.x[2]*.35],[b.x[0],2.4,b.x[2]],52);const n=new V(b.x[0],0,b.x[2]).normalize();A.impact(new V(b.x[0],1.2,b.x[2]),2.0,14,n,8);__at.fx.blast({x:b.x[0]-n.x,y:.9,z:b.x[2]-n.z},1);tk(14)});await shot('col1');
await p.evaluate(()=>tk(40));await shot('col2');
await p.evaluate(()=>tk(110));await shot('col3');
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n')||'clean');await close();
