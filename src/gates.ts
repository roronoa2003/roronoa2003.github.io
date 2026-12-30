// The Gates of Heaven: Jupiter's second ultimate, reached only with a double Surge.
// The gate opens above him, every god but the opponent walks down and strikes beside him, he drags the foe to hell, and they stand with him when he returns.
import * as T from 'three';
import {UltCtx,Host} from './ults';
import {V} from './fx';
import {U,patch} from './gfx';
import {rockMat,veilMat,runeMat,flat,curtain,quad,FT} from './fxmat';
import {sprite} from './fx';
const L=T.MathUtils.lerp,ss=T.MathUtils.smoothstep,cl=T.MathUtils.clamp;
const add=(c:UltCtx,o:T.Object3D)=>{c.fx.g.add(o);c.tmp.push(o);return o};
const at=(c:UltCtx,q:T.Vector3,f:number,s:number,u:number)=>q.clone().addScaledVector(c.d,f).addScaledVector(c.r,s).add(V(0,u,0));
const shot=(c:UltCtx,p:T.Vector3,t:T.Vector3,fov=42)=>{c.cam.p.copy(p);c.cam.t.copy(t);c.cam.fov=fov};
const put=(f:any,p:T.Vector3)=>{f.pos.x=p.x;f.pos.y=p.y;f.pos.z=p.z};
const pose=(v:any,c:string,t:number,loop=false,sw=0)=>{v.override={c,t,loop};v.swing=sw};
const TOP=6.4,BACK=11.5;
let gateG:T.BufferGeometry[]|null=null;
/** fluted column, boxes and pediment, merged by material and built once */
function parts(){if(gateG)return gateG;const box=(w:number,h:number,d:number,x:number,y:number,z:number)=>new T.BoxGeometry(w,h,d,2,2,2).translate(x,y,z);
 const col=(x:number,z:number)=>{const H=7.2,sg=96,vs=10,P:number[]=[],Uv:number[]=[],I:number[]=[];for(let j=0;j<=vs;j++)for(let i=0;i<=sg;i++){const k=j/vs,a=i/sg*Math.PI*2,r=(L(.52,.42,k)+.02*Math.sin(k*3.14))*(1-.08*Math.pow(Math.abs(Math.sin(a*8)),.8));P.push(x+Math.cos(a)*r,.45+k*H,z+Math.sin(a)*r);Uv.push(i/sg*2,k*4)}for(let j=0;j<vs;j++)for(let i=0;i<sg;i++){const a=j*(sg+1)+i;I.push(a,a+sg+1,a+1,a+1,a+sg+1,a+sg+2)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('uv',new T.Float32BufferAttribute(Uv,2));g.setIndex(I);g.computeVertexNormals();return g};
 const merge=(L_:T.BufferGeometry[])=>{const P:number[]=[],N:number[]=[],Uv:number[]=[];for(const g0 of L_){const g=g0.index?g0.toNonIndexed():g0;P.push(...g.attributes.position.array as any);N.push(...g.attributes.normal.array as any);Uv.push(...g.attributes.uv.array as any)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setAttribute('uv',new T.Float32BufferAttribute(Uv,2));return g};
 const ped=new T.Shape();ped.moveTo(-4.3,0);ped.lineTo(4.3,0);ped.lineTo(0,1.9);ped.closePath();const pg=new T.ExtrudeGeometry(ped,{depth:1.5,bevelEnabled:true,bevelSize:.10,bevelThickness:.10,bevelSegments:2}).translate(0,9.35,-.75);
 const stone=merge([...[-3.5,-2.35,2.35,3.5].flatMap(x=>[col(x,.45),box(1.25,.45,1.25,x,.22,.45),box(1.3,.30,1.3,x,7.80,.45)]),box(8.9,.75,1.7,0,8.35,0),box(9.3,.28,2.0,0,8.90,0),box(9.4,.5,3.2,0,-.25,.3),box(.7,7.8,.9,-2.0,3.9,-.2),box(.7,7.8,.9,2.0,3.9,-.2),box(3.4,.5,.9,0,7.65,-.2),pg]);
 const gold=merge([box(8.92,.10,1.74,0,8.02,0),box(8.92,.10,1.74,0,8.70,0),new T.TorusGeometry(.62,.09,12,48).translate(0,10.05,.88),...[-4.3,4.3].map(x=>new T.ConeGeometry(.2,.8,20).translate(x,9.8,.5)),new T.ConeGeometry(.24,1.0,20).translate(0,11.75,.0)]);
 const leaf=merge([box(1.62,7.3,.16,.81,3.65,0),...[1.2,3.65,6.1].flatMap(y=>[box(1.3,1.9,.10,.81,y,.10),box(1.3,1.9,.10,.81,y,-.10)])]);
 return gateG=[stone,gold,leaf]}
function gate(c:UltCtx){const S=c.st,[stone,gold,leaf]=parts(),tx=c.ar.tex;
 const m=patch(new T.MeshStandardMaterial({map:tx.stone_c,normalMap:tx.stone_n,color:0xfff4e2,roughness:.55,emissive:0xffd9a0,emissiveIntensity:.05}),{key:'gateS'}),g=patch(new T.MeshStandardMaterial({color:0xf0b24a,metalness:.95,roughness:.28,emissive:0xff9a30,emissiveIntensity:.10}),{key:'gateG'}),d=patch(new T.MeshStandardMaterial({color:0xe0a044,metalness:.88,roughness:.34,emissive:0xff9a38,emissiveIntensity:.16}),{key:'gateD',map:'{vec2 p=abs(fract(vWP.xy*vec2(0.,1.)*1.6)-.5);diffuseColor.rgb*=.86+.24*vn(vWP.xy*7.);}'});
 const G=new T.Group(),mk=(q:T.BufferGeometry,mt:T.Material)=>{const o=new T.Mesh(q,mt);o.castShadow=o.receiveShadow=true;o.frustumCulled=false;return o};G.add(mk(stone,m),mk(gold,g));S.doors=[-1,1].map(s=>{const h=new T.Group();h.position.set(s*1.63,0,-.1);const o=mk(leaf,d);if(s>0)o.rotation.y=Math.PI;h.add(o);G.add(h);return h});
 // the light behind the doors
 S.lightM=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{...U,k:{value:0},n:FT.noise},vertexShader:'varying vec2 q;void main(){q=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 q;uniform float k,uTime;uniform sampler2D n;void main(){vec2 p=q-vec2(.5,.38);float a=atan(p.x,p.y),r=length(p*vec2(1.,1.8));float s=texture2D(n,vec2(a*.6,uTime*.02)).r*.7+texture2D(n,vec2(a*1.7+.3,-uTime*.035)).r*.5;vec3 c=mix(vec3(3.2,2.7,1.9),vec3(1.9,1.15,.45),smoothstep(0.,.8,r));c*=.75+s*.8;float o=smoothstep(.5,.40,abs(q.x-.5))*smoothstep(0.,.05,q.y)*smoothstep(1.,.95,q.y);gl_FragColor=vec4(c*k,o*min(1.,k*1.4));}'});
 const lp=new T.Mesh(new T.PlaneGeometry(3.5,7.4),S.lightM);lp.position.set(0,3.7,-.45);G.add(lp);S.rays=veilMat(0xffdf9c,.9,-.25);const ry=new T.Mesh(curtain(),S.rays);ry.scale.set(4.6,14,2.4);ry.position.set(0,-3.2,0);G.add(ry);S.halo=sprite(0xffd58a,17,.0);S.halo.position.set(0,4.6,-.9);G.add(S.halo);
 G.position.copy(at(c,c.A,-BACK,0,TOP));G.lookAt(G.position.clone().add(c.d));S.gate=add(c,G);
 // the stair: marble treads hanging in the light
 const n=26,tr=new T.InstancedMesh(new T.BoxGeometry(4.6,.20,.62),m,n);tr.castShadow=tr.receiveShadow=true;tr.frustumCulled=false;S.stair=add(c,tr);S.sn=n;const ed=new T.InstancedMesh(new T.BoxGeometry(4.66,.035,.05),g,n);ed.frustumCulled=false;S.edge=add(c,ed)}
const stairAt=(u:number)=>({f:L(-BACK+1.2,-1.6,u),y:L(TOP-.05,.0,cl(u*1.03,0,1))});
/** where each god stands beside him: a shallow V, three to a side */
const slot=(i:number,n:number)=>{const s=i%2?1:-1,k=Math.floor(i/2)+1;void n;return{s:s*(1.05+k*1.18),f:-.30*k}};
const CAST=['Spell_Simple_Shoot','OverhandThrow','Sword_Regular_A','Spell_Simple_Shoot','Sword_Heavy_A','OverhandThrow','Sword_Regular_A'];
export function runGates(c:UltCtx,t:number){const{fx,A,B,a,b,st}=c,F=st.F,O=st.O,H:Host[]=c.host??[],n=H.length,rnd=Math.random;const T1=t/60,beat=c.w.beats.findIndex(x=>x[0]===t),last=beat===c.w.beats.length-1;const bp=()=>V(O.pos.x,O.pos.y+1.1,O.pos.z);
 F.yaw=Math.atan2(c.d.x,c.d.z);O.yaw=F.yaw+Math.PI;const gold=0xffd58a;
 if(t===1){c.sfx('ult');st.hid=true;for(const h of H){h.fade=0;h.f.yaw=F.yaw}}
 const hurt=(h=7)=>{b.kick(c.d,h+rnd()*5);O.comboSeed++;st.h=t};
 // ---- Jupiter
 const back=t>=576;
 if(t<372){put(F,A);pose(a,t<262?'Spell_Double_Idle_Loop':'OverhandThrow',t<262?T1:Math.min(.62,.10+Math.max(0,t-292)/60*.42),t<262,t>=292?1:0)}
 else if(t<398){const k=ss(t,374,396);put(F,A.clone().lerp(B.clone().addScaledVector(c.d,-.72),k).setY(Math.sin(k*3.14)*.7));pose(a,'Sword_Dash',.10+(t-372)/60*.7,false,1)}
 else if(t<444){const u=ss(t,402,436)*2.1;put(F,B.clone().addScaledVector(c.d,-.72).setY(u));pose(a,'Spell_Simple_Idle_Loop',T1,true)}
 else if(t<576){const y=t<458?L(2.1,3.0,ss(t,444,456)):3-Math.pow((t-457)/60,1.35)*19;put(F,B.clone().addScaledVector(c.d,-.70).setY(Math.max(-24,y)));pose(a,t<458?'Spell_Simple_Idle_Loop':'Sword_GroundPound',t<458?T1:Math.min(.42,.05+(t-458)/60*.30),t<458,t>505?1:0)}
 else{const k=ss(t,576,604);put(F,B.clone().addScaledVector(c.d,-.7).lerp(A,k).setY(L(-3,0,k)+Math.sin(k*3.14)*4.6));pose(a,t<602?'NinjaJump_Idle_Loop':t<622?'NinjaJump_Land':'Idle_Loop',t<602?T1:t<622?.05+(t-602)/60*1.3:T1,t<602||t>=622)}
 // ---- the foe
 if(t<396){put(O,B);pose(b,t<300?(t<90?'Sword_Idle':'Idle_Shield_Loop'):'Hit_Stomach',t<300?T1:.12+Math.min(.2,(t-(st.h??t))/60),t<300);if(t<300&&!b.wl)pose(b,'Sword_Idle',T1,true)}
 else if(t<576){const hd=a.toWorld(a.rig.P[10].clone());st.grab??=hd.clone();st.grab.lerp(hd,.6);const s=b.scale??1;put(O,V(F.pos.x,0,F.pos.z).addScaledVector(c.d,.74).setY((t<530?F.pos.y+.16:F.pos.y)*1+(1-s)*1.2));pose(b,t<458?'LiftAir_Idle_Loop':'LiftAir_Fall_Air_Loop',T1*(t<458?1.6:1.2),true)}
 else{const k=ss(t,556,592);put(O,B.clone().addScaledVector(c.d,1.2*k).setY(Math.max(0,Math.sin(k*3.14)*3.6-(1-k)*2)));pose(b,t<590?'LiftAir_Fall_Air_Loop':'LiftAir_Fall_Impact',t<590?T1:.05+(t-590)/60*.7,t<590)}
 if(st.h&&t-st.h<18&&t<300)pose(b,'Hit_Chest',(t-st.h)/60);
 // ---- the gate
 if(t===58){gate(c);c.sfx('chime',1.4);c.sfx('form',.8)}
 if(st.gate){const up=ss(t,58,100),gone=ss(t,640,682);st.gate.scale.setScalar(Math.max(.001,L(.86,1,up)*(1-gone*.06)));const y=TOP-3.2*(1-up)*(1-up);st.gate.position.copy(at(c,A,-BACK,0,y));st.gate.visible=t<684;const dr=ss(t,100,142);st.doors[0].rotation.y=-dr*1.72;st.doors[1].rotation.y=dr*1.72;const lk=ss(t,92,140)*(1-gone);st.lightM.uniforms.k.value=lk;st.rays.uniforms.k.value=lk*.55;st.halo.material.opacity=lk*.42+.10*up*(1-gone);
  const M=new T.Matrix4(),q=st.gate.quaternion,E=V(1,1,1);for(let i=0;i<st.sn;i++){const u=(i+.5)/st.sn,k=ss(t,104+i*2.2,122+i*2.2)*(1-ss(t,622+(st.sn-i)*1.1,640+(st.sn-i)*1.1)),s=stairAt(u),p=at(c,A,s.f,0,s.y-.10-(1-k)*1.4);E.setScalar(Math.max(.001,k));M.compose(p,q,E);st.stair.setMatrixAt(i,M);M.compose(p.clone().addScaledVector(c.d,.31).add(V(0,.10,0)),q,E);st.edge.setMatrixAt(i,M)}st.stair.instanceMatrix.needsUpdate=st.edge.instanceMatrix.needsUpdate=true;
  // cloud rolling off the threshold, and gold dust down the stair
  if(t<606&&t%2===0){const p=at(c,A,-BACK+.4+rnd()*2.0,(rnd()<.5?-1:1)*(2.6+rnd()*3.4),TOP-1.1+rnd()*.5);fx.ps.put('smoke',p,V((rnd()-.5)*.8+c.d.x*.7,-.25,(rnd()-.5)*.8+c.d.z*.7),2.5,1.5,new T.Color(.95,.88,.76),{a:.20*up,drag:.5});const s=stairAt(rnd());fx.ps.put('glow',at(c,A,s.f,(rnd()-.5)*4.6,s.y+rnd()*1.8),V(0,.25,0),1.7,.035,new T.Color(1,.80,.42),{i:2.2,a:.8*lk})}
  if(t===120){c.sfx('ready',1.4);c.sfx('chime',1.3);fx.light(at(c,A,-BACK+2,0,TOP+3),0xffd9a0,60,.8)}}
 if(t>24&&t<100&&t%11===0){const h=a.tipR.clone();fx.bolt(V(h.x+(rnd()-.5)*7,h.y+16,h.z+(rnd()-.5)*7),h,0xffe2a8,.07,.22,.08,2);U.uFlash.value=.4;c.sfx('zap',.4)}
 // ---- the other gods
 H.forEach((h,i)=>{const s=slot(i,n),row=Math.floor(i/2),sd=i%2?1:-1;const T0=128+row*13,arr=232+row*6;let p:T.Vector3,moving=false;
  if(t<204){const k=cl((t-T0)/76,0,1),u=k*.36,q=stairAt(Math.max(0,u-.02));p=at(c,A,q.f-(1-ss(t,T0-22,T0))*2.4,sd*.95,q.y);moving=t>T0-24;h.fade=ss(t,T0-22,T0-6)}
  else if(t<arr+22){const k=cl((t-204-row*6)/50,0,1),q=stairAt(.72+.28*k);const e=ss(t,arr,arr+22);p=at(c,A,q.f,sd*.95,q.y).lerp(at(c,A,s.f,s.s,0),e);moving=true;h.fade=1}
  else{p=at(c,A,s.f,s.s,0);h.fade=1-ss(t,650+row*5,672+row*5)}
  put(h.f,p);h.f.yaw=F.yaw+(t>arr&&t<arr+16?sd*.6*(1-e01((t-arr)/16)):0);h.f.ground=true;const bt=c.w.beats[i%6][0],act=t>=bt-20&&t<bt+34;
  if(moving&&t<arr+22)pose(h.v,'Walk_Loop',(t+i*9)/60*1.55,true);else if(act)pose(h.v,CAST[i%CAST.length],.06+Math.max(0,t-bt+20)/60*(CAST[i%CAST.length]==='OverhandThrow'?.95:.72),false,1);else pose(h.v,t<bt||t>=404?'Idle_Loop':'Sword_Idle',T1*.9+i*.7,true);
  // every one adds a blow in their own colour
  const col=h.v.god.col;if(t===bt||t===372){const from=h.v.tipR.clone(),to=bp();fx.bolt(from,to,col,.16,.30,.05,2);fx.bolt(from,to,0xffffff,.05,.22,.03,0);fx.light(from,col,26,.2);for(let j=0;j<16;j++)fx.ps.put('glow',from.clone().lerp(to,j/16),V((rnd()-.5)*1.6,(rnd()-.5)*1.6,(rnd()-.5)*1.6),.5,.16,new T.Color(col),{i:1.7,delay:j*.004});if(t===bt){fx.slash(to,c.d.clone(),col,1.5);fx.burst('spark',to,20,8,.6,.045,col,{g:7,i:3});c.sfx(['water','dark','hitH','slash','boom','moon','chime'][i%7],.9)}}});
 if(beat>=0&&beat<6)hurt();
 if(t===262){c.sfx('charge',1.4);st.rm=runeMat(gold,1.5);const q=new T.Mesh(flat(),st.rm);q.position.set(B.x,.08,B.z);q.scale.setScalar(4.4);add(c,q)}if(st.rm)st.rm.uniforms.k.value=ss(t,262,296)*(1-ss(t,374,398));
 if(t>262&&t<372&&t%3===0)H.forEach(h=>fx.ps.put('glow',h.v.tipR.clone(),V((rnd()-.5),1+rnd(),(rnd()-.5)),.5,.12,new T.Color(h.v.god.col),{i:1.6}));
 if(t===372){for(let i=0;i<4;i++){const q=V(B.x+(rnd()-.5)*2.4,0,B.z+(rnd()-.5)*2.4);fx.bolt(q.clone().add(V((rnd()-.5)*5,24,(rnd()-.5)*5)),q,0xffe6b0,.42,.5,.055,6);fx.light(q,0xffe6b0,70,.3)}fx.shock(bp(),10,1.6,.8);fx.ring(V(B.x,0,B.z),gold,9,.9);fx.burst('spark',bp(),110,15,.9,.05,0xffe2a8,{g:8,up:1.3,i:3.2});c.shake(1.7);c.sfx('thunder',1.4);c.sfx('boom',1.2)}
 // ---- hell
 if(t===404){hurt(12);c.sfx('hitH',1.3);c.sfx('dark',1.2);c.shake(.9);fx.shock(bp(),4,1,.4);
  st.pit=new T.ShaderMaterial({transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,uniforms:{...U,k:{value:0},n:FT.noise},vertexShader:'varying vec2 q;void main(){q=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 q;uniform float k,uTime;uniform sampler2D n;void main(){float a=atan(q.y,q.x),r=length(q)/4.6;float j=(texture2D(n,vec2(a*.95,.2)).r-.5)*.30+(texture2D(n,vec2(a*3.2,.7)).r-.5)*.12;float e=r+j*smoothstep(0.,.4,r);float in_=smoothstep(k,k-.03,e);float glow=smoothstep(.34,.0,abs(e-k+.02));vec2 p=q*.16;float lava=texture2D(n,p+vec2(uTime*.05,-uTime*.03)).r*texture2D(n,p*2.3-vec2(0.,uTime*.07)).r;vec3 c=mix(vec3(.025,.006,.004),vec3(3.4,.62,.06),smoothstep(.18,.52,lava)*.85);c+=vec3(4.2,1.0,.12)*glow*glow;float cr=pow(abs(sin(a*4.5+j*9.)),26.)*smoothstep(k+.42,k,e)*step(k-.02,e)*step(.05,k);gl_FragColor=vec4(mix(c,vec3(3.6,.8,.1),cr),max(in_,max(glow*.8*step(.04,k),cr*.9)));}'});
  const p=new T.Mesh(new T.CircleGeometry(6.6,96).rotateX(-Math.PI/2),st.pit);p.position.set(B.x,.09,B.z);p.renderOrder=1;add(c,p);st.fire=veilMat(0xff4a12,1.5,1.5);const v=new T.Mesh(curtain(),st.fire);v.position.set(B.x,0,B.z);v.scale.set(3.1,6,3.1);add(c,v)}
 if(st.pit){const k=ss(t,406,444)*.70*(1-ss(t,596,628));st.pit.uniforms.k.value=k;st.fire.uniforms.k.value=ss(t,412,448)*(1-ss(t,590,616))*.9;if(k>.1&&(t<462||t>=530&&t<556))for(let i=0;i<(t<462?2:2);i++){const an=rnd()*6.28,r=rnd()*3.2;fx.burst('flame',V(B.x+Math.cos(an)*r,.1,B.z+Math.sin(an)*r),1,1.0,.75,.55,0xff5a18,{a:.75,up:3.4,g:-2.4,i:1.5});fx.ps.put('spark',V(B.x+Math.cos(an)*r,.2,B.z+Math.sin(an)*r),V((rnd()-.5)*1.4,4+rnd()*4,(rnd()-.5)*1.4),1.3,.03,new T.Color(1,.45,.1),{i:3,g:1})}if(t===416||t===436){c.sfx('stone',1);c.sfx('fire',1.2);c.shake(.7);fx.dust(V(B.x,.1,B.z),1.1,0x5a4236)}}
 // the shaft below
 if(t===404){const g=new T.Group(),sm=rockMat(0xff3c08,{heat:1.25,scale:.42,dark:.34,seam:1}) as T.Material;sm.side=T.BackSide;const cg=new T.CylinderGeometry(5.2,4.4,44,72,48,true),P=cg.attributes.position;for(let i=0;i<P.count;i++){const x=P.getX(i),y=P.getY(i),z=P.getZ(i),an=Math.atan2(z,x),w=1+.13*Math.sin(an*5+y*.7)+.08*Math.sin(an*11-y*1.6)+.05*Math.sin(an*23+y*3.1);P.setXYZ(i,x*w,y,z*w)}cg.computeVertexNormals();const cy=new T.Mesh(cg,sm);cy.position.y=-22.3;cy.frustumCulled=false;const lm=new T.ShaderMaterial({uniforms:{...U,n:FT.noise},vertexShader:'varying vec2 q;void main(){q=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 q;uniform float uTime;uniform sampler2D n;void main(){vec2 p=q*.09;float a=texture2D(n,p+uTime*vec2(.02,.03)).r,b=texture2D(n,p*2.2-uTime*vec2(.05,.02)).r;float l=smoothstep(.12,.55,a*b*1.6);gl_FragColor=vec4(mix(vec3(.30,.03,.005),vec3(6.,1.9,.25),l),1.);}'});const fl=new T.Mesh(new T.CircleGeometry(6.5,64).rotateX(-Math.PI/2),lm);fl.position.y=-25;g.add(cy,fl);g.position.set(B.x,0,B.z);g.visible=false;st.shaft=add(c,g)}
 st.under=t>=482&&t<530;if(st.shaft){const inn=st.under;st.shaft.visible=inn;if(inn){const y=F.pos.y;if(t%3===0){fx.light(V(B.x+c.d.x*2.2+c.r.x*2,y-1.4,B.z+c.d.z*2.2+c.r.z*2),0xff7a2c,150,.12);fx.light(V(B.x-c.d.x*2+c.r.x*2.4,y+2.4,B.z-c.d.z*2+c.r.z*2.4),0xffb070,90,.12)}for(let i=0;i<4;i++){const an=rnd()*6.28,r=1.2+rnd()*2.8;fx.ps.put('spark',V(B.x+Math.cos(an)*r,y-5-rnd()*3,B.z+Math.sin(an)*r),V(0,9+rnd()*8,0),.8,.035,new T.Color(1,.5,.12),{i:3});fx.ps.put('flame',V(B.x+Math.cos(an)*r*1.2,y-5,B.z+Math.sin(an)*r*1.2),V(0,6+rnd()*5,0),.9,.7,new T.Color(1,.34,.06),{a:.5,i:1.3,g:-1})}if(t===482)c.sfx('wind',1.3);if(t%14===0)c.sfx('fire',.8)}}
 if(last){hurt(14);U.uFlash.value=1.1;fx.shock(V(B.x,1,B.z),14,2,.9);fx.blast(V(B.x,0,B.z),1.7,{fire:1.1});fx.ring(V(B.x,0,B.z),0xff6a20,12,1);fx.burst('flame',V(B.x,.4,B.z),60,11,.72,.95,0xff5a18,{a:.8,up:2.6,i:1.7});fx.burst('spark',V(B.x,.6,B.z),130,18,1.5,.05,0xffa040,{g:8,up:2.4,i:3.4});fx.burst('shard',V(B.x,.3,B.z),70,13,1.6,.10,0x3a2a24,{g:13,up:2.2});c.ar.mark(B.x,B.z,3.1,.8,1);c.shake(2.3);c.sfx('boom',1.7);c.sfx('thunder',1.2);c.boom?.(16)}
 if(t===604){fx.dust(A,1.6);fx.ring(A,gold,5,.6);c.sfx('land',1.4);c.sfx('chime',1.4);c.shake(.5);H.forEach(h=>fx.light(V(h.f.pos.x,1.4,h.f.pos.z),h.v.god.col,12,.6))}
 if(t===590){fx.dust(V(O.pos.x,.1,O.pos.z),1.6);c.sfx('hitH')}
 if(t>=650&&t<676)H.forEach(h=>{for(let i=0;i<3;i++)fx.ps.put('glow',V(h.f.pos.x+(rnd()-.5)*.7,rnd()*1.9,h.f.pos.z+(rnd()-.5)*.7),V(0,1.6+rnd()*1.6,0),.9,.05,new T.Color(1,.82,.45),{i:2.4})});
 // ---- camera
 const hdA=a.toWorld(a.rig.P[4].clone());st.hd??=hdA.clone();st.hd.lerp(hdA,.35);
 if(t<58){const k=t/58,q=V(st.hd.x,0,st.hd.z),h=st.hd.y;shot(c,at(c,q,2.4-.8*k,1.0-.4*k,h-.25),at(c,q,0,0,h),31)}
 else if(t<126){const k=ss(t,58,126);shot(c,at(c,A,5.2,-2.2+k*1.0,.75+k*.35),at(c,A,-5.5,0,3.7+k*1.3),58)}
 else if(t<204){const k=ss(t,126,204);shot(c,at(c,A,-BACK+7.6+k*.5,-2.6+k*2.2,TOP-1.3-k*.7),at(c,A,-BACK+1.6+k*1.6,0,TOP+1.15-k*1.0),50)}
 else if(t<262){const k=ss(t,204,262);shot(c,at(c,A,4.9+k*.5,3.4-k*1.4,1.15),at(c,A,-2.2+k*1.6,0,1.75-k*.35),52)}
 else if(t<298){const k=ss(t,262,298);shot(c,at(c,A,4.1-k*.5,-.9+k*1.5,1.05),at(c,A,-.2,0,1.45),64)}
 else if(t<372){const k=(t-298)/74;shot(c,at(c,B,1.4-k*.6,6.9-k*.5,1.9),at(c,B,-2.5,0,1.35),54)}
 else if(t<398)shot(c,at(c,B,.4,5.4,1.3),at(c,B,-1.4,0,1.35),46);
 else if(t<462){const k=ss(t,398,462);shot(c,at(c,B,-.2-k*.6,3.5+k*1.7,1.25+k*.55),V(B.x,1.5+Math.min(2.4,Math.max(0,F.pos.y))*.8,B.z).addScaledVector(c.d,-.3),44+k*8)}
 else if(t<482){const k=(t-462)/20;shot(c,at(c,B,-2.7+k*.6,3.6-k*.6,4.4),V(B.x,.4-k*1.6,B.z),50)}
 else if(t<530){const y=F.pos.y,k=(t-482)/48;shot(c,V(B.x,y+2.3-k*2.0,B.z).addScaledVector(c.r,2.75-k*.3).addScaledVector(c.d,-1.4+k*1.9),V(B.x,y+.8,B.z),62)}
 else if(t<578)shot(c,at(c,A,-2.4,6.2,2.0),at(c,B,-.9,0,1.9+ss(t,530,560)*.7),58);
 else if(t<604)shot(c,at(c,A,5.6,2.5,1.0),at(c,A,.4,0,1.9),54);
 else{const k=ss(t,604,682);shot(c,at(c,A,5.3-k*.6,-1.5+k*2.2,.95+k*.25),at(c,A,-.6,0,1.55+k*.35),52)}
 F.ground=F.pos.y<.05&&F.pos.y>-.05;O.ground=Math.abs(O.pos.y)<.05;void quad}
const e01=(x:number)=>{x=cl(x,0,1);return x*x*(3-2*x)};
