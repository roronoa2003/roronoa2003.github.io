// hero shots on Ultra: npm run build first
import {open,ready,helpers} from './h.mjs';
const [a,b,sky,seed='3',f='150',out='hero',w='1600',h='900',q='3']=process.argv.slice(2);
const {p,errs,close}=await open({q:+q,w:+w,h:+h,init:`let s=${seed};Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647};`+helpers});await ready(p);
await p.evaluate(async([a,b,sky])=>{const g=__at;g.manual=true;g.pick=[a,b];g.level=3;g.setSky(sky);g.demo=true;await g.begin('cpu');document.querySelector('#load').hidden=true;tk(20)},[a,b,sky]);
let i=0;for(const n of f.split(',')){await p.evaluate(n=>{for(let i=0;i<n;i++)__at.tick(1/60);tk(1);document.querySelector('.say')?.classList.remove('on')},+n);await p.waitForTimeout(400);await p.screenshot({path:`shots/${out}_${i++}.png`,timeout:120000})}
console.log(out,[...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
