import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:3,w:1200,h:675,init:helpers});await ready(p);await p.evaluate(()=>{__at.manual=true;document.querySelector('#load').hidden=true;document.querySelector('#menu').style.display='none';__at.camera=()=>{const c=__at.cam;c.position.set(...VW[0]);c.fov=VW[2];c.updateProjectionMatrix();c.lookAt(...VW[1])}});
const V={colossus:[[12,2.6,-9],[-12,7,14],48,'sunset'],head:[[-14,2.4,4],[-24,1.2,12.5],50,'sunset'],town:[[-10,3.2,12],[14,5.5,-20],50,'moon'],wide:[[24,17,34],[-4,1,-8],52,'sunset'],storm:[[8,1.7,12],[-8,3.6,-14],52,'storm']};
for(const k of (process.argv[2]??Object.keys(V).join()).split(',')){await p.evaluate(v=>{window.VW=v;if(__at.sky!==v[3])__at.setSky(v[3]);__at.w.f[0].pos.x=0;tk(40)},V[k]);await p.waitForTimeout(300);await p.screenshot({path:`shots/v_${k}.png`,timeout:120000})}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
