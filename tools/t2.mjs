import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:2,w:900,h:560,init:helpers});await ready(p);await p.evaluate(()=>{__at.manual=true;document.querySelector('#load').hidden=true});
const list=(process.argv[2]??'mars,jupiter,neptune,pluto,mercury,vulcan,diana,minerva').split(',');
for(const g of list){await p.evaluate(async g=>{__at.pick=[g,g==='mars'?'jupiter':'mars'];__at.who=0;__at.state='select';await __at.setup(__at.pick,false);__at.go('select');__at.camP.set(.35,1.38,3.9);tk(100)},g);await p.waitForTimeout(100);await p.evaluate(()=>tk(1));await p.screenshot({path:`shots/s_${g}.png`,clip:{x:300,y:0,width:600,height:420}})}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n'));await close();
