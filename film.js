// The 1.5 trailer: every shot is the real game on a fixed 24 fps clock. Runs inside the game page (window.__at). window.FILM.shots: [name, frames, setup, perFrame(f,k)]
(()=>{const G=window.__at,V=G.camP.constructor,lerp=(a,b,k)=>a+(b-a)*k,cl=(x)=>Math.max(0,Math.min(1,x)),ss=k=>k*k*(3-2*k);
const C={ts:1,focus:0,stop:4,blur:.85};let shot=null;
const own={camera:G.camera,lens_:G.lens_};
const lens=dt=>{const L=G.post.lens;G.post.fin.uniforms.uAd.value=C.ad??1;L.focus=C.focus;L.stop=C.stop;L.blur=C.blur};
const go=async(sky,pick,mode='training',seed=3)=>{delete G.camera;G.override=null;G.manual=true;G.prep=false;G.demo=mode==='cpu';G.level=3;G.pick=pick;if(G.sky!==sky)G.setSky(sky);let s=seed*7919;Math.random=()=>{s=(s*16807)%2147483647;return s/2147483647};await G.begin(mode);G.fx.clear();{const q=G.fx.ps;q.a.m0.array.fill(0);q.lo=0;q.hi=q.a.m0.count-1}document.querySelector('#hud').style.visibility='hidden';document.querySelector('#load').hidden=true;G.freezeT=0;G.lens_=lens;for(let i=0;i<20;i++)G.tick(1/60)};
const hold=()=>{G.override=I=>{for(const i of I)for(const k in i)i[k]=typeof i[k]==='number'?0:false}};
const run=n=>{for(let i=0;i<n;i++)G.tick(1/60)};
const ult=async(sky,a,b,t,two)=>{await go(sky,[a,b]);hold();const w=G.w;w.f[0].sur=two?200:100;w.f[0].buf='ult';w.f[0].bufT=9;G.tick(1/60);G.tick(1/60);let n=0;while(w.ultT>=0&&w.ultT<t&&n++<4000)G.tick(1/60)};
const cam=(p,l,f,roll=0)=>{const P=[...p],L=[...l];G.camera=()=>{};const c=G.cam;c.position.set(...P);c.up.set(0,1,0);c.fov=f;c.updateProjectionMatrix();c.lookAt(...L);if(roll)c.rotateZ(roll);c.updateMatrixWorld();C.d=Math.hypot(P[0]-L[0],P[1]-L[1],P[2]-L[2])};
const head=i=>{const v=G.v[i];return v.toWorld(v.rig.P[4].clone())};
const fw=i=>{const y=G.v[i].yaw??G.w.f[i].yaw;return[Math.sin(y),Math.cos(y)]};
let sm=null;const soft=(x,k=.12)=>{if(!sm||sm.length!==x.length)sm=[...x];else sm=sm.map((a,i)=>a+(x[i]-a)*k);return sm};
// a portrait: a = angle from straight ahead, d = distance, h = eye height against the head
const face=(i,a,d,h,f,off=0,drop=0)=>{const H=head(i),q=soft([H.x,H.y,H.z],C.fk??.1),y=C.yaw??=G.w.f[i].yaw;const r=[Math.cos(y+a),-Math.sin(y+a)];cam([q[0]+Math.sin(y+a)*d,q[1]+h,q[2]+Math.cos(y+a)*d],[q[0]+r[0]*off,q[1]-drop,q[2]+r[1]*off],f);C.focus=d};
const S=window.SHOTS=[
['isle',66,async()=>{await go('storm',['mars','jupiter']);hold();C.ts=.7;C.stop=16;C.ad=.86},(f,k)=>{cam([lerp(-58,-50,k),lerp(25,21.5,k),lerp(58,50,k)],[lerp(-25,-21,k),lerp(3.5,2.5,k),lerp(-8,-6,k)],40)}],
['mars',45,async()=>{await ult('storm','mars','pluto',12);C.ts=.42;C.stop=2.8;C.fk=.3},(f,k)=>face(0,lerp(.12,-.04,k),lerp(2.6,1.8,k),lerp(-.2,-.1,k),31,0,.2)],
['pluto',54,async()=>{await ult('storm','pluto','mars',8);C.ts=.40;C.stop=2.8;C.fk=.3},(f,k)=>face(0,lerp(.24,.04,k),lerp(2.8,2.05,k),-.1,31,.08,.2)],
['diana',54,async()=>{await ult('moon','diana','mars',100);C.ts=.45;C.stop=5.6},(f,k)=>{const m=G.ult.st.moon.position,H=head(0);let x=H.x-m.x,y=H.y-m.y,z=H.z-m.z;const l=Math.hypot(x,y,z),d=lerp(3.5,2.5,k)/l,s=lerp(.30,.18,k);const q=soft([H.x,H.y,H.z],.2);cam([q[0]+x*d+z*d*s,q[1]+y*d*.5-.15,q[2]+z*d-x*d*s],[q[0],q[1]-.22,q[2]],34);C.focus=d*l}],
['jove',54,async()=>{await ult('storm','jupiter','mars',156,true);const c=G.ult.cam;const s={p:c.p.toArray(),t:c.t.toArray(),f:c.fov};await ult('storm','jupiter','mars',119,true);C.w=s;C.ts=.75;C.stop=11},(f,k)=>{const w=C.w,H=head(0),q=[H.x,H.y-.1,H.z],m=.34;const e=lerp(.10,.30,k);cam(w.p.map((a,i)=>lerp(a,i===1?a:q[i],e)),w.t.map((a,i)=>lerp(a,q[i]+(i===1?.9:0),.55)),w.f)}],
['charge',84,async()=>{await go('storm',['mars','jupiter']);hold();const w=G.w;w.f[0].pos={x:1,y:0,z:-13};w.f[1].pos={x:1,y:0,z:40};w.f[1].locked=false;C.run=1;const o=G.override;G.override=I=>{o(I);I[0].mz=1};w.f[1].set('stone');C.ts=.85;C.stop=5.6;run(24)},(f,k)=>{G.w.f[1].pos={x:1,y:-9,z:40};const p=G.v[0].root.position;const q=soft([p.x,p.z],.35),d=lerp(8.2,2.3,Math.pow(k,1.15));cam([q[0]+lerp(1.5,.5,k),lerp(.75,1.15,k),q[1]+d],[q[0]-lerp(.5,.05,k),lerp(1.15,1.45,k),q[1]],lerp(36,42,k));C.focus=d}],
['clash',36,async()=>{await go('storm',['jupiter','mars']);hold();const w=G.w;w.f[0].pos={x:-1.05,y:0,z:1};w.f[1].pos={x:.95,y:0,z:1};const o=G.override;G.override=I=>{o(I);I[1].block=true};run(20);w.f[0].buf='heavy';w.f[0].bufT=9;let n=0,hit=0;const e=w.emit;w.emit=(t,x)=>{if(/hit|block|parry|clash/.test(t)&&!hit)hit=n;return e.call(w,t,x)};const s0=JSON.stringify;if(!C.pre){for(n=1;n<60&&!hit;n++)G.tick(1/60);console.log('clash hit',hit);const h=hit;w.emit=e;await FILM.setup('clash',{pre:Math.max(1,h-10)});return}run(C.pre);C.ts=.25;C.stop=4},(f,k)=>cam([lerp(-.25,.2,k),lerp(.7,.9,k),lerp(6.3,5.4,k)],[0,1.1,1],34)],
['fightA',17,async()=>{await go('day',['jupiter','mars'],'cpu',11);run(C.A??281);C.stop=8},()=>side(1)],
['fightB',28,async()=>{await go('day',['jupiter','mars'],'cpu',11);run(C.B??469);C.stop=8},()=>side(-1)],
['fightC',39,async()=>{await go('sunset',['vulcan','minerva'],'cpu',11);run(C.D??510);C.stop=8},()=>side(-1)],
['wave',75,async()=>{await ult('storm','neptune','mars',70);C.ts=.36;C.stop=8},()=>{}],
['serpent',45,async()=>{await ult('storm','neptune','mars',262);C.ts=.88;C.stop=11},()=>{}],
['hammer',72,async()=>{await ult('storm','vulcan','minerva',124);C.ts=.56;C.stop=8},(f,k)=>{const a=G.v[0].root.position,b=G.v[1].root.position;C.ab??=[a.x,a.z,b.x,b.z];const q=C.ab;let dx=q[2]-q[0],dz=q[3]-q[1];const l=Math.hypot(dx,dz)||1;dx/=l;dz/=l;const m=lerp(.22,.55,k),d=lerp(4.6,7.2,k),s=-1;cam([lerp(q[0],q[2],m)+dz*d*s+dx*1.6,lerp(.7,1.0,k),lerp(q[1],q[3],m)-dx*d*s+dz*1.6],[lerp(q[0],q[2],m),lerp(1.25,1.9,k),lerp(q[1],q[3],m)],44)}],
['forge',30,async()=>{await ult('storm','vulcan','minerva',312);C.ts=.8;C.stop=8},()=>{}],
['hands',72,async()=>{await ult('storm','pluto','mars',79);C.ts=.38;C.stop=8},()=>{}],
['grip',24,async()=>{await ult('storm','pluto','mars',162);C.ts=.8;C.stop=8},()=>{}],
['grave',21,async()=>{await ult('storm','pluto','mars',300);C.ts=.72;C.stop=8},()=>{}],
['moon',42,async()=>{await ult('moon','diana','mars',86);C.ts=.5;C.stop=11},()=>{}],
['cut',12,async()=>{await ult('moon','diana','mars',333);C.stop=11},()=>{}],
['wall',60,async()=>{await ult('storm','jupiter','mars',2012,true);C.ts=.42;C.stop=11;C.blur=.7},()=>{}],
['storm',77,async()=>{await ult('storm','jupiter','mars',107);C.ts=1;C.stop=11;C.ad=1.2},(f,k)=>{const H=head(0),o=G.w.f[1].pos;const q=soft([H.x,H.y,H.z,o.x,o.z],.08);let dx=q[0]-q[3],dz=q[2]-q[4];const l=Math.hypot(dx,dz)||1;dx/=l;dz/=l;const b=lerp(2.9,4.0,k);cam([q[0]+dx*b,q[1]+lerp(2.5,3.7,k),q[2]+dz*b],[q[0]-dx*2.2,q[1]-1.6,q[2]-dz*2.2],42);C.focus=0}],
];
// beside a fight, level with it, following gently
const side=s=>{const a=G.v[0].root.position,b=G.v[1].root.position;let dx=b.x-a.x,dz=b.z-a.z;const l=Math.hypot(dx,dz)||1;const w=Math.atan2(dx,dz)+s*1.35;C.sy??=w;const e=Math.atan2(Math.sin(w-C.sy),Math.cos(w-C.sy));C.sy+=Math.max(-.03,Math.min(.03,e*.06));const yw=C.sy;const q=soft([(a.x+b.x)/2,(a.y+b.y)/2,(a.z+b.z)/2,Math.max(1.6,l)],.14);const d=3.9+q[3]*.8;cam([q[0]+Math.sin(yw)*d,1.15+q[1]*.8,q[2]+Math.cos(yw)*d],[q[0],1.0+q[1],q[2]],40)};
const FILM=window.FILM={C,S,G,async setup(name,over={}){shot=S.find(s=>s[0]===name);for(const k of Object.keys(C))delete C[k];Object.assign(C,{ts:1,focus:0,stop:5.6,blur:.85},over);sm=null;await shot[2]();shot[3](0,0);G.post.cut=true;const b=C.blur;C.blur=0;for(let i=0;i<12;i++){lens();G.render(0)}C.blur=b},
 // one 1/24 s picture: the clock moves in small even steps, so motion is even
 frame(f){const n=shot[1],k=ss(f/(n-1));if(f>0)for(let i=0;i<5;i++)G.tick(C.ts/120);C.blurNow=C.blur;if(f===0)G.post.lens.blur=0;shot[3](f,k);lens();if(f===0)G.post.lens.blur=0;if(C.on)C.on(f);G.render(1/24)}};
})();
// films every shot and keeps it as one H.264 stream
(()=>{const G=FILM.G,W=1920,H=1080;const tick=()=>new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=()=>r();c.port2.postMessage(0)});
window.REC={done:0,log:[],err:null,parts:{}};
window.sheet=(names)=>{document.querySelector('#sheet')?.remove();const c=document.createElement('canvas');c.id='sheet';c.width=480*6;c.height=270*names.length;const x=c.getContext('2d');names.forEach((n,j)=>REC.th[n].slice(0,6).forEach((t,i)=>x.drawImage(t,i*480,j*270)));c.style.cssText='position:fixed;inset:0;width:100vw;height:auto;z-index:99999';document.body.append(c)};
window.record=async(names,scale=1.25,mbps=90)=>{try{Object.defineProperty(window,'innerWidth',{get:()=>W,configurable:true});Object.defineProperty(window,'innerHeight',{get:()=>H,configurable:true});Object.defineProperty(window,'devicePixelRatio',{get:()=>1,configurable:true});
 document.head.insertAdjacentHTML('beforeend','<style>.ultname,.toast,#hud{display:none!important}</style>');
 for(const [n,N] of SHOTS){if(names&&!names.includes(n))continue;G.out=1;G.pr=scale;G.resize();await FILM.setup(n);G.out=1;G.pr=scale;G.resize();for(let i=0;i<8;i++)G.render(0);const cv=G.r.domElement;const chunks=[];const enc=new VideoEncoder({output:c=>{const b=new Uint8Array(c.byteLength);c.copyTo(b);chunks.push(b)},error:e=>{REC.err=String(e)}});
  enc.configure({codec:'avc1.640033',width:W,height:H,bitrate:mbps*1e6,framerate:24,avc:{format:'annexb'},latencyMode:'quality',hardwareAcceleration:'prefer-hardware'});
  for(let f=0;f<N;f++){FILM.frame(f);const bm=await createImageBitmap(cv,{resizeWidth:W,resizeHeight:H,resizeQuality:'high'});const vf=new VideoFrame(bm,{timestamp:Math.round(f*1e6/24),duration:41667});REC.last=1;enc.encode(vf,{keyFrame:f%12===0});vf.close();bm.close();while(enc.encodeQueueSize>6)await tick();await tick();REC.now=n+' '+f;if(f%Math.ceil((N-1)/5)===0||f===N-1){const t=document.createElement('canvas');t.width=480;t.height=270;t.getContext('2d').drawImage(cv,0,0,480,270);(REC.th??={})[n]??=[];REC.th[n].push(t)}}
  await enc.flush();enc.close();REC.parts[n]=new Blob(chunks);REC.log.push([n,N,chunks.length,REC.parts[n].size,cv.width+'x'+cv.height,+G.pr.toFixed(2)]);REC.done++}REC.now='finished'}catch(e){REC.err=String(e.stack||e)}};
})();
