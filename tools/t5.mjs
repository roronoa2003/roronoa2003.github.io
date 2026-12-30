// both powers and the transformation for every god, on the ground and in the air; checks that each does something
import {open,ready,helpers} from './h.mjs';
const gods=(process.argv[2]??'jupiter,neptune,pluto,mars,mercury,vulcan,diana,minerva').split(','),sky=process.argv[3]??'storm',shots=process.argv[4]!=='0';
const {p,errs,close}=await open({q:1,w:900,h:506,init:helpers});await ready(p);
const when={javelin:24,skyfall:46,wave:32,whirl:64,hands:44,shade:30,pilum:22,shield:18,blades:20,gale:34,rocks:44,spikes:44,moons:24,step:14,owls:60,aegis:24};
for(const g of gods)for(const air of [false,true]){await p.evaluate(async([g,sky])=>{const G=__at;G.manual=true;G.pick=[g,g==='minerva'?'neptune':'minerva'];if(G.sky!==sky)G.setSky(sky);await G.begin('training');document.querySelector('#load').hidden=true;tk(10)},[g,sky]);
 for(const k of ['q','e','form']){const r=await p.evaluate(([k,air])=>{const G=__at,w=G.w;w.ents=[];w.f.forEach((f,i)=>{f.set('idle');f.vel={x:0,y:0,z:0};f.pos={x:i?0:0,y:air?8:0,z:i?-2.2:2.2};f.fly=air;f.ground=!air;f.ghosts=[];f.formT=0;f.invuln=0;f.juggle=0});for(let i=0;i<30;i++)G.tick(1/60);w.f[1].hp=w.f[1].max-200;const h0=w.f[1].hp;w.f[0].buf=k;w.f[0].bufT=9;G.tick(1/60);G.tick(1/60);return{id:w.f[0].spec?.id??w.f[0].st,h0}},[k,air]);
  const n=when[r.id]??20;await p.evaluate(n=>{for(let i=0;i<n;i++)__at.tick(1/60);tk(1)},n);if(shots)await p.screenshot({path:`shots/p_${g}_${k}${air?'_air':''}.png`});
  const e=await p.evaluate(([h0])=>{let mn=1e9,st=new Set();const w=__at.w;for(let i=0;i<170;i++){__at.tick(1/60);mn=Math.min(mn,w.f[1].hp);st.add(w.f[1].st)}return{dmg:Math.round(h0-mn),st:[...st].join('/'),hide:w.f[0].hideT,form:w.f[0].formT}},[r.h0]);
  const ok=r.id==='shade'?e.hide>0:r.id==='form'?e.form>0:e.dmg>0||/stone/.test(e.st);console.log(ok?'ok  ':'FAIL',g.padEnd(8),r.id.padEnd(8),air?'air   ':'ground','damage',e.dmg,e.st)}}
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,8).join('\n')||'console clean');await close();
