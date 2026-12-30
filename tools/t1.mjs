import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:1,init:helpers});const t=Date.now();try{await ready(p)}catch(e){console.log('not ready',await p.evaluate(()=>document.querySelector('#loadmsg').textContent))}console.log('ready',(Date.now()-t)/1000);
await p.evaluate(()=>{window.__at.manual=true});await p.waitForTimeout(300);
await p.evaluate(()=>tk(30));await p.screenshot({path:'shots/t_title.png'});
console.log(await p.evaluate(()=>JSON.stringify({phys:__at.ar.phys.name,nav:__at.nav.name,info:__at.r.info.render})));
console.log(errs.slice(0,12).join('\n'));await close();
