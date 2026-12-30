import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:2,w:1280,h:720,init:helpers});await ready(p);const tag=process.argv[2]||'s';
await p.evaluate(()=>document.querySelector('button[data-m="cpu"]').click());await p.waitForTimeout(1500);
for(const g of (process.argv[3]||'jupiter,neptune').split(',')){await p.evaluate(async g=>{document.querySelector(`[data-g="${g}"]`)?.click();const t=performance.now();while((__at.v[0]?.god.id!==g||__at.busy)&&performance.now()-t<60000)await new Promise(r=>setTimeout(r,200))},g);await p.waitForTimeout(3500);await p.screenshot({path:`shots/${tag}_${g}.png`})}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
