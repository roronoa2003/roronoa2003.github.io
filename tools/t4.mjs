// every ultimate: ground and air
import {open,ready,helpers} from './h.mjs';
const gods=(process.argv[2]??'jupiter,neptune,pluto,mars,mercury,vulcan,diana,minerva').split(','),air=process.argv[3]==='air',sky=process.argv[4]??'sunset',at=(process.argv[5]??'45,130,215,336').split(',').map(Number);
const {p,errs,close}=await open({q:+(process.argv[6]??1),w:900,h:506,init:helpers});await ready(p);
for(const g of gods){await p.evaluate(async([g,sky,air])=>{const G=__at;G.manual=true;G.pick=[g,g==='mars'?'minerva':'mars'];if(G.sky!==sky)G.setSky(sky);await G.begin('training');document.querySelector('#load').hidden=true;tk(12);const w=G.w;if(air)for(const f of w.f){f.pos.y=9;f.fly=true;f.ground=false}tk(3);w.f[0].sur=100;w.f[0].buf='ult';w.f[0].bufT=9;tk(2);if(w.ultT<0)throw Error('ult did not start')},[g,sky,air]);
 for(const t of at){await p.evaluate(t=>{let n=0;while(__at.w.ultT>=0&&__at.w.ultT<t&&n++<500)__at.tick(1/60);tk(1)},t);await p.screenshot({path:`shots/u_${g}${air?'_air':''}_${t}.png`})}
 console.log(g,await p.evaluate(()=>{let n=0;while(__at.w.ultT>=0&&n++<500)__at.tick(1/60);__at.tick(1/60);tk(60);const w=__at.w;return JSON.stringify({ended:w.ultT,st:w.f.map(f=>f.st),y:w.f.map(f=>+f.pos.y.toFixed(2)),hp:w.f[1].hp|0,left:__at.fx.g.children.length})}))}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n'));await close();
