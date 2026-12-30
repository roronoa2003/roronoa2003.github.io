// films the trailer from the real game: fixed 24 fps clock, one PNG a frame, plus a list of every sound. node trailer.mjs [preview|final] [from] [to]
import fs from 'fs';import {open,ready,helpers} from './h.mjs';
const pre=process.argv[2]==='preview',OUT='/home/claude/film/'+(pre?'pre/':'f/');fs.mkdirSync(OUT,{recursive:true});const [w,h]=pre?[480,270]:[1280,720];
const S=[ // name, frames, setup, camera(k 0..1)
 ['wide',72,`await go('sunset',['mars','jupiter'],'training');hold()`,`cam([lerp(-13,-7,k),lerp(9.5,3.4,k),lerp(19,11.5,k)],[lerp(3,1,k),lerp(2.5,2.2,k),-9],lerp(50,42,k))`],
 ['mars',44,`await go('sunset',['mars','vulcan'],'training');hold();face(0)`,`hero(0,k,1,.55,30)`],
 ['pluto',38,`await go('storm',['pluto','diana'],'training');hold();face(0)`,`hero(0,k,-1,.5,30)`],
 ['diana',38,`await go('moon',['diana','pluto'],'training');hold();face(0)`,`hero(0,k,1,.35,29)`],
 ['fightA',108,`await go('day',['jupiter','mars'],'cpu',11);run(330)`,`game()`],
 ['fightB',84,`await go('sunset',['vulcan','minerva'],'cpu',5);run(420)`,`game()`],
 ['wall',62,`await go('day',['neptune','mercury'],'training');hold();G.w.f[0].pos={x:2,y:0,z:-9};G.w.f[1].pos={x:3.4,y:0,z:-10.6};run(6);const f=G.w.f[1];G.w.shove(G.w.f[0],f,30,3.2,60,true,.55,-.83);f.vel.x*=.8;f.vel.z*=.8;G.w.emit('hit',{f:1,p:{x:3.2,y:1.3,z:-10.3},d:{x:.5,y:.2,z:-.8},v:120,k:'charge'})`,`cam([lerp(-2.5,-1.2,k),2.0,lerp(-7.5,-8.8,k)],[lerp(4,6,k),lerp(1.4,2.2,k),lerp(-13,-18,k)],46)`],
 ['water',80,`await ult('day','neptune','mars',158)`,`game()`],
 ['hands',58,`await ult('storm','pluto','minerva',84)`,`game()`],
 ['moon',48,`await ult('moon','diana','mars',100)`,`game()`],
 ['cut',26,`await ult('moon','diana','mars',306)`,`game()`],
 ['forge',52,`await ult('sunset','vulcan','minerva',256)`,`game()`],
 ['sky',52,`await ult('storm','jupiter','mars',240)`,`game()`],
 ['end',84,`await go('sunset',['jupiter','mars'],'training');hold()`,`cam([lerp(6,7.5,k),lerp(1.5,2.1,k),lerp(8,10,k)],[lerp(-3,-3.5,k),lerp(2.9,3.1,k),-9],40)`]];
const kit=`const lerp=(a,b,k)=>a+(b-a)*k;const G=()=>window.__at;window.K={};(()=>{let V;const g=()=>{const x=window.__at;V=x.camP.constructor;return x};window.lerp=lerp;
window.go=async(sky,pick,mode,seed=3)=>{const G=g();window.G=G;delete G.camera;G.override=null;G.manual=true;G.demo=mode==='cpu';G.level=3;G.pick=pick;if(G.sky!==sky)G.setSky(sky);let s=seed*7919;Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647};await G.begin(mode);document.querySelector('#hud').style.visibility='hidden';document.querySelector('#load').hidden=true;if(!document.querySelector('#nt'))document.head.insertAdjacentHTML('beforeend','<style id=nt>.ultname,.toast,#hud{display:none!important}</style>');G.freezeT=0;for(let i=0;i<20;i++)G.tick(1/60);window.LOG=[];if(!G.snd.pp){G.snd.pp=1;G.snd.play=(n,v=1)=>LOG.push([n,v,window.FT||0])}};
window.hold=()=>{const G=window.G;G.override=I=>{for(const i of I)for(const k in i)i[k]=typeof i[k]==='number'?0:false}};window.run=n=>{for(let i=0;i<n;i++)window.G.tick(1/60);window.LOG=[]};
window.face=i=>{const G=window.G;const a=G.w.f[i];a.locked=false;a.yaw=.4;a.pos={x:0,y:0,z:-3};G.w.f[1-i].pos={x:0,y:0,z:15};G.w.f[1-i].locked=false;for(let q=0;q<50;q++)G.tick(1/60)};
window.ult=async(sky,a,b,t)=>{await go(sky,[a,b],'training');hold();const G=window.G,w=G.w;w.f[0].sur=100;w.f[0].buf='ult';w.f[0].bufT=9;G.tick(1/60);G.tick(1/60);let n=0;while(w.ultT>=0&&w.ultT<t&&n++<600)G.tick(1/60);window.LOG=[]};
window.cam=(p,l,f)=>{const G=window.G;G.camera=()=>{};const c=G.cam;c.position.set(...p);c.fov=f;c.updateProjectionMatrix();c.lookAt(...l);const t=G.fr0=(G.fr0||0)+1;c.rotateZ(.002*Math.sin(t*.09))};
window.hero=(i,k,side,rise,fov)=>{const G=window.G,v=G.v[i],h=v.toWorld(v.rig.P[4].clone());const a=.4+side*(.75-.35*k),d=2.7-.95*k;v.calm=true;cam([h.x+Math.sin(a)*d,h.y-.55+rise*k,h.z+Math.cos(a)*d],[h.x+.12*side,h.y+.02,h.z],fov)};window.game=()=>{}})();`;
const {p,errs,close}=await open({q:pre?1:2,w,h,init:helpers+kit});await ready(p);await p.evaluate(()=>{__at.post.dust=.6});
const only=(process.argv[3]||'').split(',').filter(Boolean);const L=fs.existsSync(OUT+'sound.json')?JSON.parse(fs.readFileSync(OUT+'sound.json')):{};
for(const [name,n,setup,c] of S){if(only.length&&!only.includes(name))continue;if(!pre&&fs.existsSync(OUT+`${name}_${String(n-1).padStart(3,'0')}.jpg`)&&L[name])continue;await p.evaluate(`(async()=>{window.FT=0;${setup}})()`);
 for(let f=0;f<n;f++){await p.evaluate(`(()=>{window.FT=${f}/24;const k0=${f}/${n-1},k=k0*k0*(3-2*k0);window.G.tick(1/24);${c};${pre&&f%12!==6?'':'window.G.render(1/24)'}})()`);if(!pre||f%12===6)await p.screenshot({path:OUT+`${name}_${String(f).padStart(3,'0')}.jpg`,type:'jpeg',quality:pre?80:95})}
 L[name]=await p.evaluate(()=>LOG);fs.writeFileSync(OUT+'sound.json',JSON.stringify(L));console.log(new Date().toISOString().slice(11,19),name,L[name].length,'sounds',[...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,2).join(' '))}
await close();
