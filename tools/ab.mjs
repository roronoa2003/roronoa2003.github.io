// the same moment in two builds, side by side: node tools/ab.mjs <old dist> <new dist>
import {open,ready,helpers} from './h.mjs';
for(const [tag,dir] of [['old',process.argv[2]],['new',process.argv[3]||'dist']]){const {p,errs,close}=await open({q:2,w:960,h:540,init:helpers+';{let s=7;Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647}}',dir});await ready(p);
for(const sky of ['day','sunset','moon','storm']){await p.evaluate(async sky=>{const G=__at;G.manual=true;if(!G.__b){G.pick=['mars','diana'];await G.begin('training');G.__b=1;G.override=I=>{for(const i of I)for(const k in i)i[k]=typeof i[k]==='number'?0:false}}G.setSky(sky);const w=G.w;w.f[0].pos={x:-1.4,y:0,z:2};w.f[1].pos={x:1.4,y:0,z:2};for(let i=0;i<40;i++)G.tick(1/60);G.render(1/60);G.render(1/60)},sky);await p.screenshot({path:`shots/ab_${sky}_${tag}.png`})}
console.log(tag,[...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,4).join('\n')||'clean');await close()}
