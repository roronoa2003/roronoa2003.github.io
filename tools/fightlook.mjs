import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:3,w:1280,h:720,init:helpers});await ready(p);const tag=process.argv[2]||'f';
const pairs=[['jupiter','mars'],['neptune','vulcan'],['pluto','diana'],['mercury','minerva']];
for(const pr of pairs){await p.evaluate(async pr=>{const G=__at;G.manual=true;G.demo=true;G.level=3;G.pick=pr;await G.begin('cpu');for(let i=0;i<60;i++)G.tick(1/60);let n=0;while(n++<900){G.tick(1/60);const f=G.w.f;if(f.some(a=>a.st==='hit'&&a.t===3&&a.ground)&&Math.hypot(f[0].pos.x-f[1].pos.x,f[0].pos.z-f[1].pos.z)<3)break}G.render(1/60)},pr);await p.screenshot({path:`shots/${tag}_${pr[0]}.png`})}
// debug views
await p.evaluate(()=>{__at.panel()});for(const v of[1,2,3,4,5,6,7,8]){await p.evaluate(v=>{document.querySelector(`#dbg [data-v="${v}"]`).click();__at.tick(1/60);__at.render(1/60)},v);await p.screenshot({path:`shots/${tag}_v${v}.png`})}
await p.evaluate(()=>{document.querySelector('#dbg [data-v="0"]').click();document.querySelector('#dbg [data-x="ball"]').click();__at.tick(1/60);__at.render(1/60)});await p.screenshot({path:`shots/${tag}_balls.png`});
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
