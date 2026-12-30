import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:2,w:1600,h:900,init:helpers});await ready(p);
await p.evaluate(async()=>{const G=__at;G.pick=['mars','jupiter'];await G.begin('training');G.manual=true;document.querySelector('#load').hidden=true;tk(100);document.querySelector('.say').classList.remove('on')});
await p.keyboard.press('F4');await p.evaluate(()=>tk(2));await p.waitForTimeout(500);await p.screenshot({path:'shots/g_play.png'});
const V={refs:[[-1.2,1.65,1.5],[-1.2,1.35,-8],40],colossus:[[2,1.65,-10],[-14,5.5,15],45],doorway:[[1.5,1.65,-9.5],[0,3.2,-21],50],bay:[[14,1.65,12],[-6,4.2,-18],50]};
for(const k in V){await p.evaluate(v=>{document.querySelector('#hud').style.display='none';const G=__at;G.camera=()=>{};G.cam.position.set(...v[0]);G.cam.fov=v[2];G.cam.updateProjectionMatrix();G.cam.lookAt(...v[1]);tk(2)},V[k]);await p.waitForTimeout(200);await p.screenshot({path:`shots/g_${k}.png`})}
await p.keyboard.press('F4');await p.evaluate(()=>tk(3));await p.waitForTimeout(200);await p.screenshot({path:'shots/g_back.png'});
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
