import {open,ready,helpers} from './h.mjs';
const [a='mars',b='jupiter',sky='sunset',q='2']=process.argv.slice(2);
const {p,errs,close}=await open({q:+q,w:1100,h:620,init:helpers+`const ce=console.error;console.error=(...x)=>{ce(...x);if(/NaN/.test(x[0]))ce(new Error('trace').stack)}`});await ready(p);
await p.evaluate(async([a,b,sky])=>{const g=__at;g.manual=true;g.pick=[a,b];g.level=2;g.setSky(sky);g.demo=true;await g.begin('cpu');document.querySelector('#load').hidden=true;tk(20)},[a,b,sky]);
let n=0;for(const f of [10,60,60,80,60,70]){await p.evaluate(f=>{for(let i=0;i<f;i+=20)tk(20)},f);await p.screenshot({path:`shots/f${n++}.png`})}
console.log(await p.evaluate(()=>JSON.stringify([__at.log.slice(-60).join(' '),__at.w.f.map(f=>[f.hp|0,f.st,f.pos.y.toFixed(1)])])));
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n'));await close();
