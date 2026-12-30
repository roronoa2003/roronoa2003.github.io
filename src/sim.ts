// Deterministic 60 Hz fight simulation. No rendering code, so it also runs headless for balance tests.
import {G,God,GodId,Move,Special,GATE_LEN,GATE_BEATS} from './data';
export const DT=1/60, CEIL=24, RADIUS=16.6, SKIN=.02;
export interface V3{x:number;y:number;z:number}
export const v3=(x=0,y=0,z=0):V3=>({x,y,z});
const cl=(x:number,a:number,b:number)=>x<a?a:x>b?b:x, hyp=Math.hypot;
export const wrap=(a:number)=>{while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a};
export interface Inp{mx:number;mz:number;up:boolean;down:boolean;light:boolean;heavy:boolean;heavyHeld:boolean;block:boolean;dash:boolean;q:boolean;e:boolean;form:boolean;ult:boolean;resolve:boolean;charge:boolean;fly:boolean;lock:boolean;back:boolean}
export const noInp=():Inp=>({mx:0,mz:0,up:false,down:false,light:false,heavy:false,heavyHeld:false,block:false,dash:false,q:false,e:false,form:false,ult:false,resolve:false,charge:false,fly:false,lock:false,back:false});
const NOI=noInp();
export type State='idle'|'dash'|'attack'|'windup'|'cast'|'block'|'hit'|'launch'|'down'|'getup'|'break'|'clash'|'form'|'ult'|'victim'|'stone'|'held'|'chase'|'charge'|'land'|'dead'|'win'|'fall'|'parry'|'jump';
export interface Ev{t:string;f?:number;p?:V3;d?:V3;v?:number;k?:string;id?:number}
export interface Obs{x:number;z:number;r:number;h:number;alive:boolean;id:number;k?:'jar'|'stone'|'fire';x0?:number;z0?:number}
export class Fighter{
 god:God; pos=v3(); vel=v3(); yaw=0; st:State='idle'; t=0; hp=1000; max=1000; sta=100; spi=60; res=0; sur=0; surMax=100; fly=false; ground=true; move:Move|null=null; spec:Special|null=null; hits=0; hitDone=false; chain=0; airChain=0; buf='';bufT=0; stun=0; comboN=0; comboDmg=0; lastHit=999; invuln=0; formT=0; hideT=0; bite=false; locked=true; dashDir=v3(); parryT=0; blockT=0; juggle=0; knocked=false; chargeT=0; bank=0; pitch=0; dmgMul=1; stoneT=0; heldT=0; flyB=0;safe=v3();prev={x:0,y:0,z:0,yaw:0};ghosts:{x:number;y:number;z:number;t:number;yaw:number}[]=[]; slot:number; track=true; canChase=0; moveIn=v3(); clashT=0; lastAct=''; wins=0; regenLock=0; dodged=false; freeze=0; wallT=0; stats={dealt:0,maxCombo:0,parries:0,hits:0};
 constructor(id:GodId,slot:number){this.god=G[id];this.slot=slot;this.surMax=id==='jupiter'?200:100;this.max=this.hp=this.god.hp}
 set(s:State,stun=0){this.st=s;this.t=0;this.stun=stun;if(s!=='attack')this.move=null;if(s!=='cast')this.spec=null}
 get free(){return this.st==='idle'||this.st==='block'||this.st==='charge'||(this.st==='land'&&this.t>5)}
 get air(){return !this.ground}
 get cy(){return this.pos.y+1.05}
 get helpless(){return ['hit','launch','down','break','stone','held','fall','victim'].includes(this.st)}
}
export interface Ent{id:number;kind:string;own:number;p:V3;v:V3;r:number;h:number;t:number;life:number;dmg:number;hit:number;delay:number;tick:number;data:any;dead?:boolean}
export class World{
 f:Fighter[]; ents:Ent[]=[]; ev:Ev[]=[]; obs:Obs[]=[]; stop=0; slow=0; frame=0; seed=1; nextId=1; ultT=-1; ultBy=0; ultLen=390;gates=false; over=-1; training=false; time=99*60; infinite=true; groundY:(x:number,z:number)=>number=()=>0; beats:[number,number,string][]=[]; ultStart:V3[]=[]; blockedUlt=false;restores=0;
 constructor(a:GodId,b:GodId,seed=1){this.f=[new Fighter(a,0),new Fighter(b,1)];this.seed=seed;this.reset()}
 reset(){const [a,b]=this.f;a.pos=v3(0,0,4.2);b.pos=v3(0,0,-4.2);a.yaw=Math.PI;b.yaw=0;for(const f of this.f){f.hp=f.max;f.sta=100;f.spi=60;f.vel=v3();f.set('idle');f.fly=false;f.ground=true;f.formT=f.hideT=f.juggle=f.comboN=0;f.ghosts=[];f.chain=0;f.invuln=0;f.knocked=false}this.ents=[];this.over=-1;this.ultT=-1;this.stop=0}
 rnd(){this.seed=(this.seed*1664525+1013904223)>>>0;return this.seed/4294967296}
 emit(t:string,o:Omit<Ev,'t'>={}){this.ev.push({t,...o})}
 foe(f:Fighter){return this.f[1-f.slot]}
 step(inp:Inp[]){
  this.frame++;for(const f of this.f){const q=f.prev;q.x=f.pos.x;q.y=f.pos.y;q.z=f.pos.z;q.yaw=f.yaw}
  if(this.ultT>=0){this.ultStep();return}
  if(this.stop>0){this.stop--;for(const f of this.f)this.buffer(f,inp[f.slot]);return}
  if(this.slow>0){this.slow--;if(this.frame%3)return}
  for(const f of this.f)this.think(f,inp[f.slot]);
  for(const f of this.f)this.body(f,inp[f.slot]);
  this.separate(); this.strikes(); this.entities(); this.meters();
 }
 buffer(f:Fighter,i:Inp){const a=i.ult?'ult':i.form?'form':i.q?'q':i.e?'e':i.dash?'dash':i.heavy?'heavy':i.light?'light':'';if(a){f.buf=a;f.bufT=9;if(a==='heavy')(f as any).backH=i.back||i.down}}
 /** turning is limited, so a quick step to the side or behind really does get you out of someone's sights */
 face(f:Fighter,k=1,max=.115){const o=this.foe(f);if(o.hideT>0&&f.locked)return;const a=Math.atan2(o.pos.x-f.pos.x,o.pos.z-f.pos.z);f.yaw=wrap(f.yaw+cl(wrap(a-f.yaw)*k,-max,max))}
 /** where a blow or power is sent: the way you push, otherwise the way you face. Only a foe already in front gets a little help. */
 sight(f:Fighter,steer=true){const o=this.foe(f),a=Math.atan2(o.pos.x-f.pos.x,o.pos.z-f.pos.z),i=f.moveIn;if(steer&&hyp(i.x,i.z)>.35){const s=Math.atan2(i.x,i.z);if(!f.locked||Math.abs(wrap(s-a))>.87)f.yaw=s;else f.yaw=wrap(f.yaw+cl(wrap(a-f.yaw),-.5,.5))}f.track=f.locked&&o.hideT<=0&&Math.abs(wrap(a-f.yaw))<.75}
 start(f:Fighter,m:Move){f.set('attack');f.move=m;f.hits=0;f.hitDone=false;f.sta=Math.max(0,f.sta-m.sta);f.regenLock=20;this.sight(f,m.kind!=='launch'&&m.kind!=='dive');this.emit('swing',{f:f.slot,k:m.id})}
 act(f:Fighter,i:Inp):boolean{
  const o=this.foe(f),a=f.buf,s=f.god.set; if(!a)return false; const eat=()=>{f.buf='';f.bufT=0};
  const airborne=f.air;
  if(a==='ult'&&f.sur>=100){eat();this.gates=f.god.id==='jupiter'&&f.sur>=200;f.sur=this.gates?0:f.sur-100;this.beginUlt(f);return true}
  if(a==='form'&&f.sur>=50&&f.formT<=0){eat();f.sur-=50;f.set('form');f.formT=15*60;f.invuln=46;this.emit('form',{f:f.slot,p:{...f.pos}});return true}
  if((a==='q'||a==='e')){const p=a==='q'?f.god.q:f.god.e;if(f.spi>=p.cost){eat();f.spi-=p.cost;f.set('cast');f.spec=p;this.sight(f);f.hitDone=false;f.chain=0;this.emit('cast',{f:f.slot,k:p.id});return true}}
  if(a==='dash'){const cost=f.god.id==='mercury'?8:16;if(f.sta>=cost){eat();f.sta-=cost;f.regenLock=20;
    if(f.canChase>0&&(o.st==='launch'||o.st==='hit'||o.st==='fall')){f.set('chase');f.canChase=0;f.chain=0;this.emit('chase',{f:f.slot});return true}
    f.set('dash');f.dodged=false;const m=f.moveIn;let x=m.x,z=m.z,y=0;if(f.fly)y=(i.up?1:0)-(i.down?1:0);if(hyp(x,y,z)<.2){x=-Math.sin(f.yaw);z=-Math.cos(f.yaw)}const l=hyp(x,y,z);f.dashDir=v3(x/l,y/l,z/l);this.emit('dash',{f:f.slot,d:{...f.dashDir}});return true}}
  if(a==='heavy'){
   if(airborne){eat();if((f as any).backH&&f.pos.y>1.5){this.start(f,s.D);return true}if(f.airChain<5){f.airChain+=5;this.start(f,s.AH);return true}return false}
   const lastL=f.lastAct.startsWith('L')&&f.chain>=2; eat();
   if((f as any).backH||lastL){f.chain=0;f.lastAct='U';this.start(f,s.U);return true}
   this.sight(f);f.set('windup');f.chargeT=0;return true}
  if(a==='light'){eat();if(airborne){if(f.airChain>=(f.fly?6:3)){if(!f.fly)return false;f.airChain=0}const m=s.A[f.airChain%s.A.length];f.airChain++;f.lastAct='A';this.start(f,m);return true}
   const m=s.L[f.chain%s.L.length];f.chain=(f.chain+1)%s.L.length;f.lastAct='L'+f.chain;this.start(f,m);return true}
  return false}
 think(f:Fighter,i:Inp){
  f.t++; f.moveIn=v3(i.mx,0,i.mz); this.buffer(f,i); if(f.bufT>0&&--f.bufT<=0)f.buf=''; if(f.canChase>0)f.canChase--; if(f.invuln>0)f.invuln--; if(f.regenLock>0)f.regenLock--; if(f.wallT>0)f.wallT--;
  const o=this.foe(f); f.lastHit++; if(f.lastHit>70&&f.comboN){f.comboN=0;f.comboDmg=0}
  if(i.lock)f.locked=!f.locked;
  if(f.st==='dead'||f.st==='win'||f.st==='victim')return;
  // resolve: burst out of a combo
  if(i.resolve&&f.res>=50&&(f.helpless&&f.st!=='down')){f.res-=50;f.set('idle');f.invuln=40;f.juggle=0;f.knocked=false;f.vel=v3(0,f.air?3:0,0);if(f.pos.y>1)f.fly=true;this.emit('burst',{f:f.slot,p:{...f.pos}});const d=this.dist(f,o);if(d<4.5)this.shove(f,o,9,4,26);return}
  if(i.resolve&&f.res>=50&&f.free&&f.hp<f.max*.98){f.res-=50;f.hp=Math.min(f.max,f.hp+f.max*.07);this.emit('mend',{f:f.slot,p:{...f.pos}})}
  if(i.fly)f.flyB=22;else if(f.flyB>0)f.flyB--;
  if(f.flyB>0){
   if(i.fly&&(f.free||f.st==='dash')){f.flyB=0;f.fly=!f.fly;if(f.fly&&f.ground){f.vel.y=6.5;f.ground=false}this.emit(f.fly?'flyon':'flyoff',{f:f.slot,p:{...f.pos}})}
   else if((f.st==='launch'||f.st==='fall')&&f.t>14&&f.sta>=14){f.flyB=0;f.sta-=14;f.set('idle');f.fly=true;f.knocked=false;f.juggle=0;f.invuln=16;f.vel.y=Math.max(f.vel.y*.2,1);this.emit('recover',{f:f.slot,p:{...f.pos}})}}
  switch(f.st){
   case 'idle':case 'block':case 'charge':case 'land':{
    if(f.st==='land'&&f.t<6)break;
    if(this.act(f,i))break;
    if(i.block&&f.sta>0){if(f.st!=='block'){f.set('block');f.blockT=this.frame;this.emit('guard',{f:f.slot})}}
    else if(i.charge&&f.ground||i.charge&&f.fly){if(f.st!=='charge'){f.set('charge');this.emit('charge',{f:f.slot})}}
    else if(f.st!=='idle')f.set('idle');
    if(f.st==='idle'&&f.t>26)f.chain=0;
    if(f.st==='idle'&&i.up&&f.ground&&!f.fly){f.set('jump');break}
    if(f.locked)this.face(f,.24,f.fly?.16:.115);else if(hyp(i.mx,i.mz)>.2)f.yaw=wrap(f.yaw+wrap(Math.atan2(i.mx,i.mz)-f.yaw)*.2);break}
   case 'jump':if(f.t>=5){f.vel.y=8.1;f.ground=false;f.set('idle');this.emit('jump',{f:f.slot,p:{...f.pos}})}break;
   case 'windup':{f.chargeT++;if(hyp(i.mx,i.mz)>.35)this.sight(f);if(f.track)this.face(f,.2);const s=f.god.set;
    if(!i.heavyHeld&&f.chargeT<16||(!i.heavyHeld&&f.chargeT<22)){const n=f.lastAct==='H1'?1:0;f.lastAct='H'+(n+1);f.chain=0;this.start(f,s.H[n]);f.t=Math.min(3,f.chargeT)}
    else if(!i.heavyHeld||f.chargeT>62){f.dmgMul=1+Math.min(1,(f.chargeT-20)/42)*.35;f.lastAct='C';this.start(f,s.C)}
    if(f.chargeT===24)this.emit('chargeready',{f:f.slot});break}
   case 'attack':{const m=f.move!;if(f.t<=m.s&&f.track)this.face(f,.22,.06);const end=m.s+m.a+m.r;
    if(f.hitDone&&f.t>m.s+Math.min(m.a,4)+3&&f.buf&&(m.kind!=='dive')){if(f.buf==='dash'||f.buf==='light'||f.buf==='heavy'||f.buf==='q'||f.buf==='e'||f.buf==='ult')if(this.act(f,i))break}
    else if(!f.hitDone&&f.t>m.s+m.a+Math.floor(m.r*.45)&&(f.buf==='light'||f.buf==='heavy')&&(m.kind==='light'||m.kind==='air'||m.id==='H1'))if(this.act(f,i))break;
    if(m.kind==='dive'){if(f.ground&&f.t>m.s){this.quake(f,m);f.set('land');f.t=-18;break}if(f.t>m.s+70){f.set('idle')}break}
    if(f.t>=end){f.dmgMul=1;f.set('idle')}break}
   case 'cast':{const p=f.spec!;if(f.t<p.s&&f.track)this.face(f,.25,.07);if(f.t===p.s)this.castSpecial(f,p);if(f.spec&&f.t>=p.s+p.r+(p.id==='gale'?64:p.id==='shield'?20:0))f.set('idle');break}
   case 'dash':{if(f.t>5&&f.buf==='light'||f.t>5&&f.buf==='heavy'){if(this.act(f,i))break}if(f.t>17)f.set('idle');break}
   case 'chase':{const tx=o.pos.x-f.pos.x,tz=o.pos.z-f.pos.z,ty=o.pos.y-f.pos.y,d=hyp(tx,ty,tz)||1;this.face(f,.6);const s=30;if(d>1.6){f.vel=v3(tx/d*s,ty/d*s,tz/d*s);f.ground=f.pos.y+f.vel.y*DT<=.01}else{f.vel=v3(tx*2,0,tz*2);f.airChain=0;if(o.air&&o.pos.y>.8){f.ground=false;if(f.pos.y>2)f.fly=true;f.vel.y=2}f.set('idle');f.t=0;if(f.buf)this.act(f,i)}if(f.t>34)f.set('idle');break}
   case 'form':if(f.t>50)f.set('idle');break;
   case 'clash':if(f.t>26)f.set('idle');break;
   case 'parry':if(f.t>14||(f.t>4&&f.buf&&this.act(f,i))){if(f.st==='parry')f.set('idle')}break;
   case 'hit':if(f.t>=f.stun){f.set('idle');f.juggle=0}break;
   case 'break':case 'stone':case 'held':if(f.t>=f.stun){if(f.st==='stone')this.emit('unstone',{f:f.slot,p:{...f.pos}});f.set('idle');f.sta=Math.max(f.sta,40)}break;
   case 'launch':case 'fall':if(f.ground&&f.t>3){f.set('down');f.knocked=false;this.emit('floor',{f:f.slot,p:{...f.pos},v:-f.vel.y})}else if(f.fly===false&&!f.knocked&&f.t>=f.stun&&!f.ground){f.set('idle')}break;
   case 'down':if(f.t>26||(f.t>12&&(hyp(i.mx,i.mz)>.3||i.dash||i.block))){f.set('getup');f.invuln=24}break;
   case 'getup':if(f.t>28)f.set('idle');break;
  }}
 body(f:Fighter,i:Inp){
  const o=this.foe(f),sp=f.god.speed*(f.formT>0?1.12:1); let ax=0,az=0,sx=f.vel.x,sz=f.vel.z,sy=f.vel.y; const gy=0;
  const tgt=(x:number,z:number,k:number)=>{sx+=(x-sx)*k;sz+=(z-sz)*k};
  if(f.st==='stone'||f.st==='held'){sx*=.7;sz*=.7;sy=f.ground?0:sy*.6}
  else if(f.free||f.st==='windup'||f.st==='form'||f.st==='parry'||f.st==='jump'){
   const m=hyp(i.mx,i.mz),slow=f.st==='block'?.42:f.st==='windup'?.35:f.st==='jump'?.7:f.st==='charge'||f.st==='form'?0:1; const v=(f.fly?8.2:5.6)*sp*slow; const n=m>1?1/m:1; tgt(i.mx*n*v,i.mz*n*v,f.fly?.09:f.ground?.20:.04);
   if(f.fly){let vy=0;if(i.up)vy=6.5;else if(i.down)vy=-6.5;else if(f.locked&&m>.2){const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz)||1;if((dx*i.mx+dz*i.mz)/d>.35)vy=cl((o.pos.y-f.pos.y)*2.2,-7,7)}sy+=(vy*sp-sy)*.12}}
  else if(f.st==='attack'){const m=f.move!;
   if(m.kind==='dive'){if(f.t<=m.s){sx*=.8;sz*=.8;sy+=(2-sy)*.3}else{const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz)||1,h=Math.min(16,d*3.5);if(f.track){sx=dx/d*h;sz=dz/d*h}else{sx=Math.sin(f.yaw)*9;sz=Math.cos(f.yaw)*9}sy=-25}}
   else if(f.t<=m.s+2){const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz)||1,want=f.track?cl(d-1.35,0,m.lunge+(d<6?1.4:0)):m.lunge*.7;const rem=Math.max(1,m.s+2-f.t);const vv=want/(rem*DT)*.42;const ux=Math.sin(f.yaw),uz=Math.cos(f.yaw);tgt(ux*Math.min(vv,17),uz*Math.min(vv,17),.5);if(!f.ground){const dy=o.pos.y-f.pos.y;sy+=((f.track&&Math.abs(dy)<5?cl(dy*7,-12,12):0)-sy)*.4}}
   else{sx*=.78;sz*=.78;if(!f.ground)sy*=.82}}
  else if(f.st==='cast'){const id=f.spec!.id;if(id==='shield'&&f.t>f.spec!.s&&f.t<f.spec!.s+22){this.face(f,.10);sx=Math.sin(f.yaw)*17;sz=Math.cos(f.yaw)*17;if(!f.ground)sy=cl((o.pos.y-f.pos.y)*6,-12,12)}
   else if(id==='gale'&&f.t>f.spec!.s&&f.t<f.spec!.s+64){const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz)||1;tgt((dx/d*.7+i.mx*.6)*8.5,(dz/d*.7+i.mz*.6)*8.5,.12);if(!f.ground)sy=cl((o.pos.y-f.pos.y)*3,-7,7)}
   else{sx*=.82;sz*=.82;if(!f.ground)sy*=.85}}
  else if(f.st==='dash'){const k=f.t<11?19*Math.min(1.25,sp):7;sx=f.dashDir.x*k;sz=f.dashDir.z*k;if(f.fly)sy=f.dashDir.y*k;else if(!f.ground)sy=Math.max(sy,-1)}
  else if(f.st==='chase'){sx=f.vel.x;sz=f.vel.z;sy=f.vel.y}
  else if(f.st==='launch'||f.st==='fall'){sx*=.992;sz*=.992;sy-=(f.st==='fall'?22:15.5+f.juggle*2.2)*DT}
  else if(f.st==='down'||f.st==='dead'||f.st==='getup'){sx*=.88;sz*=.88}
  else {sx*=.86;sz*=.86;if(!f.ground&&f.st==='hit')sy=f.fly?sy*.9:sy-9*DT}
  if(!f.fly&&!f.ground&&!['launch','fall','chase','attack','cast','stone','held','dash','hit'].includes(f.st))sy-=20*(Math.abs(sy)<2.4&&f.pos.y>.9?.5:1)*DT;
  if((f.st==='stone'||f.st==='held')&&!f.ground&&!f.fly)sy-=1*DT;
  if(f.st==='dead'&&!f.ground)sy-=20*DT;
  f.vel=v3(sx,sy,sz); this.sweep(f,sx*DT,sy*DT,sz*DT,i);
  const fw=f.vel.x*Math.sin(f.yaw)+f.vel.z*Math.cos(f.yaw),sd=f.vel.x*Math.cos(f.yaw)-f.vel.z*Math.sin(f.yaw);const k=f.fly?1:0;f.bank+=((k*cl(-sd*.075,-.7,.7))-f.bank)*.12;f.pitch+=((k*cl(fw*.07,-.45,.85))-f.pitch)*.10;
 }
 /** capsule sweep: moves in steps shorter than the capsule radius, slides on contact, keeps a 2 cm skin, snaps to ground */
 sweep(f:Fighter,dx:number,dy:number,dz:number,i:Inp){const len=hyp(dx,dy,dz),n=Math.max(1,Math.ceil(len/.12)),x0=f.pos.x,y0=f.pos.y,z0=f.pos.z;
  for(let s=0;s<n;s++){f.pos.x+=dx/n;f.pos.y+=dy/n;f.pos.z+=dz/n;
   if(f.pos.y<=0){const imp=f.vel.y;f.pos.y=0;dy=0;if(!f.ground){f.ground=true;f.airChain=0;if(f.st==='idle'||f.st==='block'){if(f.fly&&(i.down||imp<-1))f.fly=false;if(imp<-3){f.set('land');this.emit('land',{f:f.slot,p:{...f.pos},v:-imp})}}}if(f.st!=='launch'&&f.st!=='fall')f.vel.y=0;if(f.fly&&f.st==='idle'&&i.up){f.pos.y=.02;f.vel.y=4}}else if(f.pos.y<.02&&dy<=0&&!f.fly&&f.st!=='launch'){f.pos.y=0;f.ground=true}else f.ground=false;
   if(f.pos.y>CEIL){f.pos.y=CEIL;dy=Math.min(dy,0);if(f.vel.y>0)f.vel.y=0}
   const r=hyp(f.pos.x,f.pos.z),lim=RADIUS+cl((f.pos.y-7.5)*2,0,8);
   if(r>lim){const nx=f.pos.x/r,nz=f.pos.z/r,vn=f.vel.x*nx+f.vel.z*nz,dn=dx*nx+dz*nz;if((f.st==='dash'||f.st==='chase')&&vn>8&&f.wallT<=0&&f.pos.y<7){f.wallT=40;this.emit('smashp',{p:v3(nx*18.4,f.pos.y+1.1,nz*18.4),d:v3(nx,.2,nz),v:7,k:'rush'})}f.pos.x=nx*lim;f.pos.z=nz*lim;if(dn>0){dx-=nx*dn;dz-=nz*dn}if(vn>0){f.vel.x-=nx*vn;f.vel.z-=nz*vn;if((f.st==='launch'||f.st==='hit'||f.st==='fall')&&vn>6.5&&f.wallT<=0){this.wall(f,nx,nz,vn);return}}}
   for(const b of this.obs){if(!b.alive||f.pos.y>b.h)continue;const ox=f.pos.x-b.x,oz=f.pos.z-b.z,d=hyp(ox,oz),q=b.r+.40+SKIN;if(d>=q)continue;const nx=d>1e-4?ox/d:1,nz=d>1e-4?oz/d:0,vn=-(f.vel.x*nx+f.vel.z*nz),K=b.k??'stone';
    const thrown=f.st==='launch'||f.st==='hit'||f.st==='fall',rush=f.st==='dash'||f.st==='chase'||f.st==='cast'&&f.spec?.id==='shield';
    if(thrown&&vn>5||rush&&vn>4||K==='jar'&&vn>2.4&&f.pos.y<b.h-.35||K==='fire'&&vn>4.4){b.alive=false;this.emit('smash',{id:b.id,p:v3(b.x,f.pos.y+.6,b.z),d:v3(-nx,.2,-nz),v:Math.max(6,vn)});if(K==='stone'&&!thrown){f.vel.x*=.55;f.vel.z*=.55}continue}
    if(K==='stone'&&f.ground&&vn>.3&&f.pos.y<.4){ /* put a shoulder to it: the stone rolls, and it is heavy */const push=Math.min(vn*.42/60,q-d+.02),bx=b.x-nx*push,bz=b.z-nz*push;let free=hyp(bx,bz)<RADIUS-.1;for(const e of this.obs)if(e!==b&&e.alive&&hyp(e.x-bx,e.z-bz)<e.r+b.r)free=false;if(free){b.x=bx;b.z=bz;this.emit('roll',{id:b.id,p:v3(b.x,0,b.z),d:v3(-nx,0,-nz),v:push})}f.vel.x*=.90;f.vel.z*=.90}
    if(f.pos.y>b.h-.32&&f.vel.y<=0&&vn<2){f.pos.y=b.h;f.vel.y=Math.max(0,f.vel.y);continue} // step up
    f.pos.x=b.x+nx*q;f.pos.z=b.z+nz*q;const dn=-(dx*nx+dz*nz);if(dn>0){dx+=nx*dn;dz+=nz*dn}if(vn>0){f.vel.x+=nx*vn;f.vel.z+=nz*vn}}
   // an obstacle standing at the rim can push outward, so settle both constraints together
   for(let it=0;it<4;it++){const r2=hyp(f.pos.x,f.pos.z);if(r2<=lim)break;f.pos.x*=lim/r2;f.pos.z*=lim/r2;for(const b of this.obs){if(!b.alive||f.pos.y>b.h-.32)continue;const ox=f.pos.x-b.x,oz=f.pos.z-b.z,d=hyp(ox,oz)||1e-4,q=b.r+.40+SKIN;if(d<q){const t=q-d,a=Math.atan2(f.pos.x,f.pos.z),sg=ox*Math.cos(a)-oz*Math.sin(a)>=0?1:-1;f.pos.x+=Math.cos(a)*sg*t*1.2;f.pos.z-=Math.sin(a)*sg*t*1.2}}}}
  // wedged between two props: back out toward the middle of the plaza until clear
  if(f.pos.y<1.3)for(let k=0;k<24;k++){let hit=false;for(const b of this.obs)if(b.alive&&f.pos.y<=b.h-.32&&hyp(f.pos.x-b.x,f.pos.z-b.z)<b.r+.40){hit=true;break}if(!hit)break;const r=hyp(f.pos.x,f.pos.z)||1;f.pos.x*=1-.08/r;f.pos.z*=1-.08/r}
  if(!isFinite(f.pos.x+f.pos.y+f.pos.z+f.vel.x+f.vel.y+f.vel.z)||f.pos.y<-.05){f.pos={...f.safe};f.vel=v3();f.ground=true;this.restores++}else if(f.ground)f.safe={...f.pos};void x0;void y0;void z0}
 /** a swing breaks what stands in its way: jars to any blow, stone and braziers to a heavy one */
 strikeProps(f:Fighter){if(!this.active(f)||!this.obs.length||f.pos.y>1.6)return;const m=f.move!,big=m.kind!=='light'&&m.kind!=='air',sx=Math.sin(f.yaw),cz=Math.cos(f.yaw);for(const b of this.obs){if(!b.alive||!big&&b.k!=='jar')continue;const x=b.x-f.pos.x,z=b.z-f.pos.z,d=hyp(x,z);if(d>2.0+b.r||(x*sx+z*cz)<d*.45)continue;b.alive=false;this.emit('smash',{id:b.id,p:v3(b.x,f.pos.y+.6,b.z),d:v3(x/(d||1),.3,z/(d||1)),v:big?9:6})}}
 wall(f:Fighter,nx:number,nz:number,v:number){f.wallT=50;const o=this.foe(f);this.emit('wall',{f:f.slot,p:{...f.pos},d:v3(nx,.1,nz),v});this.hurt(o,f,38,false,true);if(f.hp<=0)return;f.set('launch',50);f.vel=v3(-nx*2.5,5.5,-nz*2.5);f.ground=false;this.stop=6;o.canChase=50}
 separate(){const [a,b]=this.f;if(Math.abs(a.pos.y-b.pos.y)>1.7)return;const dx=b.pos.x-a.pos.x,dz=b.pos.z-a.pos.z,d=hyp(dx,dz)||.001,m=.95;if(d<m&&a.st!=='down'&&b.st!=='down'&&a.st!=='dead'&&b.st!=='dead'){const k=(m-d)/2/d;this.nudge(a,-dx*k,-dz*k);this.nudge(b,dx*k,dz*k)}}
 nudge(f:Fighter,x:number,z:number){const v={...f.vel};this.sweep(f,x,0,z,NOI);f.vel=v}
 dist(a:Fighter,b:Fighter){return hyp(a.pos.x-b.pos.x,a.pos.y-b.pos.y,a.pos.z-b.pos.z)}
 reaches(f:Fighter,o:Fighter,m:Move){const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,dy=o.pos.y-f.pos.y,d=hyp(dx,dz);if(d>m.reach+.35)return false;const t=m.tall??1.5;if(dy>t||dy<-t-(m.kind==='dive'?1:0))return false;const a=Math.abs(wrap(Math.atan2(dx,dz)-f.yaw));return a<(m.arc>2?m.arc:d<.9?1.45:Math.min(m.arc,.86))}
 active(f:Fighter){return f.st==='attack'&&!!f.move&&f.t>f.move.s&&f.t<=f.move.s+f.move.a}
 strikes(){const [a,b]=this.f;
  this.strikeProps(a);this.strikeProps(b);
  if(this.active(a)&&this.active(b)&&!a.hitDone&&!b.hitDone&&a.move!.kind!=='dive'&&b.move!.kind!=='dive'&&this.reaches(a,b,a.move!)&&this.reaches(b,a,b.move!)){
   const p=v3((a.pos.x+b.pos.x)/2,(a.cy+b.cy)/2+.3,(a.pos.z+b.pos.z)/2);for(const f of this.f){const o=this.foe(f);f.set('clash');const dx=f.pos.x-o.pos.x,dz=f.pos.z-o.pos.z,d=hyp(dx,dz)||1;f.vel=v3(dx/d*7.5,f.vel.y,dz/d*7.5);f.sta=Math.max(0,f.sta-6);f.sur=Math.min(f.surMax,f.sur+3)}this.stop=6;this.emit('clash',{p});return}
  for(const f of (this.frame&1?[a,b]:[b,a])){const m=f.move;if(!m||!this.active(f))continue;const n=m.multi??1;const slot=n>1?Math.floor((f.t-m.s-1)/m.a*n):0;if(f.hits>slot)continue;const o=this.foe(f);if(!this.reaches(f,o,m))continue;f.hits=slot+1;const last=slot===n-1;this.land(f,o,{...m,up:last||m.kind==='air'?m.up:0,kb:last?m.kb:1,down:m.down&&last},m.dmg*f.dmgMul)}
 }
 /** apply a blow; returns true if it connected */
 land(f:Fighter,o:Fighter,m:{kb:number;up:number;stun:number;guard:number;down?:boolean;kind:string},dmg:number,from?:V3,proj=false):boolean{
  if(o.invuln>0||o.st==='victim'||o.st==='dead')return false;
  const src=from??f.pos;let dx=o.pos.x-src.x,dz=o.pos.z-src.z,d=hyp(dx,dz);if(d<.05){dx=Math.sin(f.yaw);dz=Math.cos(f.yaw);d=1}dx/=d;dz/=d;const p=v3(o.pos.x-dx*.3,o.cy+.15,o.pos.z-dz*.3);
  if(o.st==='dash'&&o.t>=2&&o.t<=12){if(!o.dodged){o.dodged=true;o.spi=Math.min(100,o.spi+12);o.sur=Math.min(o.surMax,o.sur+4);this.slow=proj?0:16;this.emit('dodge',{f:o.slot,p:{...o.pos}});if(o.god.id==='diana')this.reflection(o,1)}f.hitDone=true;return false}
  const facing=Math.abs(wrap(Math.atan2(-dx,-dz)-o.yaw))<1.75;
  if(o.st==='block'&&facing){
   const win=o.god.id==='minerva'?13:9;
   if(this.frame-o.blockT<=win&&!proj){o.set('parry');o.stats.parries++;o.spi=Math.min(100,o.spi+18);o.sur=Math.min(o.surMax,o.sur+7);f.set('hit',40);f.vel=v3(-dx*-1*-3,f.vel.y,-dz*3);f.vel.x=-dx*3;this.stop=6;this.emit('parry',{f:o.slot,p});return false}
   if(this.frame-o.blockT<=win&&proj){o.spi=Math.min(100,o.spi+10);this.emit('parry',{f:o.slot,p});return true}
   o.sta-=m.guard*(1-(o.god.armor||0));o.res=Math.min(100,o.res+4);o.regenLock=34;const chip=dmg*.10;this.hurt(f,o,chip,true);f.hitDone=true;o.vel.x+=dx*m.kb*.55;o.vel.z+=dz*m.kb*.55;this.stop=m.kind==='light'||m.kind==='air'?3:5;this.emit('block',{f:o.slot,p,v:m.guard});
   if(o.god.id==='jupiter'&&!proj){this.hurt(o,f,dmg*.4,false,true);this.emit('reflect',{f:o.slot,p,d:{...f.pos}})}
   if(o.sta<=0){o.sta=0;o.set('break',78);this.stop=6;this.emit('gbreak',{f:o.slot,p});f.canChase=40}
   return true}
  // connected
  f.hitDone=true;
  if(f.lastHit>70||!o.helpless&&f.lastHit>34){f.comboN=0;f.comboDmg=0}f.comboN++;f.lastHit=0;f.stats.hits++;f.stats.maxCombo=Math.max(f.stats.maxCombo,f.comboN);
  const scale=Math.max(.22,1-.085*(f.comboN-1));let D=dmg*f.god.power*scale;if(f.formT>0)D*=1.22;if(f.god.id==='mars')D*=1+.4*(1-f.hp/f.max);if(f.bite){D*=1.5;f.bite=false;f.hideT=0}if(o.st==='stone'){D*=1.25}if(o.st==='break')D*=1.15;
  this.hurt(f,o,D,false);f.sur=Math.min(f.surMax,f.sur+D*.085);f.spi=Math.min(100,f.spi+3.2);
  const heavy=m.kind!=='light'&&m.kind!=='air';this.stop=m.kind==='charge'?6:heavy?5:3;this.emit('hit',{f:o.slot,p,d:v3(dx,m.up*.08,dz),v:D,k:m.kind});if(o.hp<=0)return true;
  const armoured=(o.god.id==='vulcan'&&(o.st==='attack'&&o.move!.kind!=='light'||o.st==='windup')||o.st==='cast'&&o.spec?.id==='shield')&&!m.down;
  if(armoured){this.emit('armor',{f:o.slot,p});return true}
  if(o.st==='stone'&&!m.down&&m.up<=0)return true;
  this.shove(f,o,m.kb,m.up,m.stun,m.down,dx,dz);return true}
 shove(f:Fighter,o:Fighter,kb:number,up:number,stun:number,down=false,dx?:number,dz?:number){
  if(dx===undefined){dx=o.pos.x-f.pos.x;dz=o.pos.z-f.pos.z;const d=hyp(dx,dz!)||1;dx/=d;dz=dz!/d}
  const wasAir=!o.ground;if(o.st!=='hit'&&o.st!=='launch')o.juggle=0;if(wasAir||up>0)o.juggle++;const j=Math.max(.45,1-.07*o.juggle);
  o.vel=v3(dx*kb,wasAir&&up>=0?Math.max(up*j,3.4*j):up*j,dz!*kb);o.chain=0;
  if(down&&(wasAir||o.fly)){o.fly=false;o.knocked=true;o.set('fall');o.ground=false;if(up<0)o.vel.y=up*1.6;f.canChase=60;this.emit('knockfall',{f:o.slot})}
  else if(up>0||wasAir){if(!o.fly||up>4)o.fly=false;o.set('launch',stun+6);o.ground=false;if(o.pos.y<.02)o.pos.y=.02;o.knocked=!!down||up>4;f.canChase=60}
  else{o.set('hit',stun);if(kb>4)f.canChase=30}
  if(kb>8)f.canChase=60}
 hurt(f:Fighter,o:Fighter,D:number,chip:boolean,raw=false){
  D*=(1-(o.god.armor||0))*(o.formT>0?.88:1);if((f as any).cpuDmg&&!raw)D*=(f as any).cpuDmg;
  if(this.training&&o.slot===1){o.hp=Math.max(1,o.hp-D);if(o.hp<o.max*.1)o.hp=o.max}else o.hp-=D;
  if(!chip){o.res=Math.min(100,o.res+D*.13);o.sur=Math.min(o.surMax,o.sur+D*.035)}f.comboDmg+=D;f.stats.dealt+=D;if(f.god.id==='pluto'&&!raw){f.hp=Math.min(f.max,f.hp+D*.14);if(D>8)this.emit('steal',{f:f.slot,p:{...o.pos}})}
  if(chip&&o.hp<=0)o.hp=1;
  if(o.hp<=0&&this.over<0&&this.ultT<0)this.ko(f,o)}
 ko(f:Fighter,o:Fighter){o.hp=0;const vx=o.vel.x;o.set('dead');o.fly=false;o.vel.y=3;o.vel.x+=vx;this.over=f.slot;this.slow=100;this.stop=16;this.emit('ko',{f:o.slot,p:{...o.pos}})}
 quake(f:Fighter,m:Move){const o=this.foe(f);this.emit('crater',{p:{...f.pos},v:m.kind==='charge'?1.7:1.35});if(!f.hitDone&&hyp(o.pos.x-f.pos.x,o.pos.z-f.pos.z)<3.6&&o.pos.y<1.4)this.land(f,o,{...m,up:6,down:true},m.dmg*.75)}
 spawn(kind:string,f:Fighter,p:V3,v:V3,r:number,life:number,dmg:number,o:Partial<Ent>={}){const e:Ent={id:this.nextId++,kind,own:f.slot,p:{...p},v:{...v},r,h:1.4,t:0,life,dmg,hit:0,delay:0,tick:0,data:{},...o};this.ents.push(e);this.emit('spawn',{id:e.id,k:kind,f:f.slot});return e}
 reflection(f:Fighter,n:number){const o=this.foe(f);for(let i=0;i<n;i++){const a=f.yaw+Math.PI*(.55+.9*i)+this.rnd()*.4;f.ghosts.push({x:o.pos.x+Math.sin(a)*2.1,y:o.pos.y,z:o.pos.z+Math.cos(a)*2.1,t:0,yaw:Math.atan2(-Math.sin(a),-Math.cos(a))})}this.emit('ghost',{f:f.slot})}
 castSpecial(f:Fighter,p:Special){const o=this.foe(f),fx=Math.sin(f.yaw),fz=Math.cos(f.yaw),up=o.air&&o.pos.y>1?o.pos.y:0;const at=v3(f.pos.x+fx*.8,f.cy+.25,f.pos.z+fz*.8);const aim=(s:number):V3=>{const x=o.pos.x-at.x,y=o.cy-at.y,z=o.pos.z-at.z,d=hyp(x,y,z)||1;return f.track?v3(x/d*s,y/d*s,z/d*s):v3(fx*s,0,fz*s)};const T0=f.track?v3(o.pos.x,up,o.pos.z):v3(cl(f.pos.x+fx*5.5,-15,15),f.air?f.pos.y:0,cl(f.pos.z+fz*5.5,-15,15));const rot=(v:V3,a:number)=>v3(v.x*Math.cos(a)+v.z*Math.sin(a),v.y,-v.x*Math.sin(a)+v.z*Math.cos(a));this.emit('fire',{f:f.slot,k:p.id,p:at});
  switch(p.id){
   case 'javelin':this.spawn('javelin',f,at,aim(34),.75,60,86);break;
   case 'skyfall':for(let i=0;i<3;i++)this.spawn('strike',f,v3(T0.x+fx*i*(f.track?0:1.6),T0.y,T0.z+fz*i*(f.track?0:1.6)),v3(),1.7,46,42,{delay:20+i*20,data:{track:f.track?14+i*20:0}});break;
   case 'wave':{const y=f.air?f.pos.y:0;const d=aim(13.5);this.spawn('wave',f,v3(at.x,y,at.z),v3(d.x,f.air?d.y:0,d.z),1.9,66,92,{h:2.6});break}
   case 'whirl':this.spawn('whirl',f,T0,v3(),3.6,96,12,{h:3,delay:16});break;
   case 'hands':this.spawn('hands',f,T0,v3(),1.75,80,30,{delay:19,data:{track:f.track?10:0}});break;
   case 'shade':f.hideT=240;f.bite=true;this.emit('hide',{f:f.slot,p:{...f.pos}});break;
   case 'pilum':this.spawn('pilum',f,at,aim(31),.7,64,84);break;
   case 'shield':f.hits=0;break;
   case 'blades':for(let i=-1;i<=1;i++)this.spawn('gust',f,at,rot(aim(23),i*.16),.8,52,32);break;
   case 'gale':f.hits=0;break;
   case 'rocks':for(let i=0;i<3;i++){const T=.62+i*.14,q=f.track?v3(o.pos.x+o.vel.x*T*.5+(this.rnd()-.5)*1.6*i,o.pos.y+.6,o.pos.z+o.vel.z*T*.5+(this.rnd()-.5)*1.6*i):v3(T0.x+(this.rnd()-.5)*1.6*i,T0.y+.3,T0.z+(this.rnd()-.5)*1.6*i);this.spawn('rock',f,at,v3((q.x-at.x)/T,(q.y-at.y)/T+.5*18*T,(q.z-at.z)/T),1.05,Math.ceil(T*60)+16,40)}break;
   case 'spikes':{const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz)||1,ux=f.track?dx/d:fx,uz=f.track?dz/d:fz;for(let i=0;i<7;i++){const q=1.5+i*1.35;this.spawn('spike',f,v3(f.pos.x+ux*q,up,f.pos.z+uz*q),v3(),1.15,54,i>4?30:26,{delay:3+i*4,h:2.4})}break}
   case 'moons':for(let i=-2;i<=2;i++)this.spawn('moon',f,at,rot(aim(19),i*.22),.75,62,24,{data:{home:.03}});break;
   case 'step':{const a=Math.atan2(o.pos.x-f.pos.x,o.pos.z-f.pos.z);this.emit('blink',{f:f.slot,p:{...f.pos}});f.pos=v3(o.pos.x+Math.sin(a)*1.5,o.pos.y,o.pos.z+Math.cos(a)*1.5);if(o.air){f.ground=false;f.fly=true}f.yaw=wrap(a+Math.PI);f.vel=v3();f.prev={...f.pos,yaw:f.yaw};this.nudge(f,0,0);f.invuln=12;this.reflection(f,2);this.emit('blink2',{f:f.slot,p:{...f.pos}});break}
   case 'owls':for(let i=0;i<3;i++)this.spawn('owl',f,v3(at.x,at.y+.5,at.z),v3(rot(v3(fx*7,3,fz*7),(i-1)*.8).x,3+i,rot(v3(fx*7,3,fz*7),(i-1)*.8).z),.7,190,32,{delay:i*7,data:{home:.11}});break;
   case 'aegis':{const d=this.dist(f,o),a=Math.abs(wrap(Math.atan2(o.pos.x-f.pos.x,o.pos.z-f.pos.z)-f.yaw));this.emit('gaze',{f:f.slot,p:at});if(d<7.2&&a<.75&&o.invuln<=0&&o.st!=='dash'){const looking=Math.abs(wrap(Math.atan2(f.pos.x-o.pos.x,f.pos.z-o.pos.z)-o.yaw))<1.5;if(o.st==='block'&&looking){o.sta-=34;this.emit('block',{f:o.slot,p:v3(o.pos.x,o.cy,o.pos.z),v:30});if(o.sta<=0){o.sta=0;o.set('break',78);this.emit('gbreak',{f:o.slot,p:{...o.pos}})}}else if(looking){this.hurt(f,o,24,false);if(o.hp>0){o.set('stone',84);o.vel=v3();this.emit('stone',{f:o.slot,p:{...o.pos}})}}}break}
  }}
 entities(){
  for(const f of this.f){const o=this.foe(f);
   if(f.st==='cast'&&f.spec){const p=f.spec;if(p.id==='shield'&&f.t>p.s&&f.t<p.s+22&&f.hits<1&&this.dist(f,o)<2.0){f.hits=1;this.land(f,o,{kb:13,up:4,stun:36,guard:44,kind:'heavy',down:true},92)}
    if(p.id==='gale'&&f.t>p.s&&f.t<p.s+64&&(f.t-p.s)%9===0&&this.dist(f,o)<2.7){const last=f.t-p.s>=54;this.land(f,o,{kb:last?9:-1.5,up:last?7:0,stun:last?34:22,guard:8,kind:'light'},15)}}
   for(const g of f.ghosts){g.t++;if(g.t===17&&hyp(g.x-o.pos.x,g.y-o.pos.y,g.z-o.pos.z)<3)this.land(f,o,{kb:2,up:o.air?3:0,stun:22,guard:9,kind:'light'},30,v3(g.x,g.y,g.z),true)}f.ghosts=f.ghosts.filter(g=>g.t<34);
  }
  for(const e of this.ents){const f=this.f[e.own],o=this.foe(f);e.t++;
   const near=(r=e.r)=>{const vx=e.v.x*DT,vy=e.v.y*DT,vz=e.v.z*DT,L=vx*vx+vy*vy+vz*vz,ax=o.pos.x-e.p.x,ay=o.cy-e.p.y,az=o.pos.z-e.p.z;const k=L>1e-9?cl((ax*vx+ay*vy+az*vz)/L,0,1):0;return hyp(ax-vx*k,ay-vy*k,az-vz*k)<r+.75}, inZone=(r=e.r,h=e.h)=>hyp(o.pos.x-e.p.x,o.pos.z-e.p.z)<r+.3&&o.pos.y<e.p.y+h&&o.pos.y>e.p.y-1.7;
   const proj=(m:any,D=e.dmg)=>{if(near()){const ok=this.land(f,o,{kind:'light',guard:14,kb:3,up:o.air?3:0,stun:24,...m},D,v3(e.p.x-e.v.x,e.p.y,e.p.z-e.v.z),true);if(ok||o.invuln<=0&&o.st!=='dash'){this.emit('burstp',{k:e.kind,p:{...e.p},f:e.own});e.dead=true}}};
   switch(e.kind){
    case 'javelin':proj({kind:'heavy',kb:7,up:3,stun:30,guard:24});break;
    case 'pilum':proj({kind:'heavy',kb:8,up:2,stun:30,guard:46});break;
    case 'gust':proj({guard:9});break; case 'moon':proj({guard:8});break;
    case 'owl':if(e.t>e.delay+10){const x=o.pos.x-e.p.x,y=o.cy-e.p.y,z=o.pos.z-e.p.z,d=hyp(x,y,z)||1,s=13;e.v.x+=(x/d*s-e.v.x)*e.data.home;e.v.y+=(y/d*s-e.v.y)*e.data.home;e.v.z+=(z/d*s-e.v.z)*e.data.home}proj({guard:10,stun:26});break;
    case 'rock':e.v.y-=18*DT;proj({kind:'heavy',kb:5,up:4,stun:28,guard:16});if(e.p.y<.25&&!e.dead){e.dead=true;this.emit('burstp',{k:'rock',p:{...e.p},f:e.own});this.emit('crater',{p:{...e.p},v:.75});if(inZone(1.6,1.2))this.land(f,o,{kind:'heavy',kb:4,up:4,stun:28,guard:14},e.dmg*.7,e.p,true)}break;
    case 'strike':if(e.t<e.data.track&&o.hideT<=0){e.p.x+=(o.pos.x-e.p.x)*.16;e.p.z+=(o.pos.z-e.p.z)*.16;e.p.y=o.air&&o.pos.y>1?o.pos.y:0}if(e.t===e.delay){this.emit('bolt',{p:{...e.p},f:e.own});if(e.p.y<.5)this.emit('crater',{p:{...e.p},v:.7});if(inZone())this.land(f,o,{kind:'heavy',kb:2.5,up:4.5,stun:30,guard:16},e.dmg,e.p,true)}if(e.t>e.delay+16)e.dead=true;break;
    case 'wave':if(e.t%16===8&&e.p.y<1)this.emit('wet',{p:{...e.p}});if(!e.hit&&inZone(1.9)){e.hit=1;this.land(f,o,{kind:'heavy',kb:9,up:6,stun:34,guard:30,down:true},e.dmg,v3(e.p.x-e.v.x,e.p.y,e.p.z-e.v.z),true)}break;
    case 'whirl':if(e.t>e.delay){if(inZone(4.2)&&o.st!=='dash'&&o.invuln<=0&&o.st!=='victim'){const dx=e.p.x-o.pos.x,dz=e.p.z-o.pos.z,d=hyp(dx,dz)||1,k=Math.min(d*3,5.2);this.nudge(o,dx/d*k*DT,dz/d*k*DT)}if((e.t-e.delay)%14===7&&inZone(2.6))this.land(f,o,{kind:'light',kb:0,up:0,stun:20,guard:7},e.dmg,e.p,true);if(e.t===e.life-6){this.emit('geyser',{p:{...e.p}});if(inZone(2.9))this.land(f,o,{kind:'heavy',kb:2,up:10.5,stun:46,guard:22},46,e.p,true)}}break;
    case 'hands':if(e.t<e.data.track&&o.hideT<=0){e.p.x=o.pos.x;e.p.z=o.pos.z;e.p.y=o.air&&o.pos.y>1?o.pos.y:0}if(e.t===e.delay&&inZone(1.75,2)&&o.invuln<=0&&o.st!=='dash'&&o.st!=='victim'){if(o.st==='block'){this.land(f,o,{kind:'heavy',kb:0,up:0,stun:20,guard:26},e.dmg,e.p,true)}else{this.hurt(f,o,e.dmg,false);if(o.hp>0){o.set('held',52);o.vel=v3();e.hit=1;this.emit('hold',{f:o.slot,p:{...o.pos}})}}}if(e.hit&&o.st==='held'&&e.t%13===0)this.hurt(f,o,9,false);break;
    case 'spike':if(e.t===e.delay){this.emit('spike',{p:{...e.p},f:e.own});if(inZone()&&!(f as any).spk||inZone()&&this.frame-(f as any).spk>6){(f as any).spk=this.frame;this.land(f,o,{kind:'heavy',kb:2,up:5.6,stun:32,guard:12},e.dmg,e.p,true)}}break;
    case 'ring':e.r=1+e.t*.28;if(!e.hit&&o.pos.y<1&&Math.abs(hyp(o.pos.x-e.p.x,o.pos.z-e.p.z)-e.r)<.8){e.hit=1;this.land(f,o,{kind:'heavy',kb:4,up:6,stun:30,guard:18},e.dmg,e.p,true)}break;
   }
   e.p.x+=e.v.x*DT;e.p.y+=e.v.y*DT;e.p.z+=e.v.z*DT;if(e.t>=e.life)e.dead=true;
   if(['javelin','pilum','gust','moon'].includes(e.kind)&&!e.dead){if(e.p.y<.05||hyp(e.p.x,e.p.z)>18.3&&e.p.y<8.4){e.dead=true;this.emit('burstp',{k:e.kind,p:{...e.p},f:e.own});if(hyp(e.p.x,e.p.z)>17.5)this.emit('smashp',{p:{...e.p},d:{...e.v},v:e.kind==='javelin'||e.kind==='pilum'?9:4})}else for(const b of this.obs)if(b.alive&&e.p.y<b.h&&hyp(e.p.x-b.x,e.p.z-b.z)<b.r+.2){b.alive=false;e.dead=true;this.emit('smash',{id:b.id,p:{...e.p},d:v3(e.v.x*.05,.3,e.v.z*.05),v:9})}}
  }
  // charged heavies mark the ground once
  for(const f of this.f)if(f.st==='attack'&&f.move!.kind==='charge'&&f.t===f.move!.s+2){if(f.ground&&f.move!.clip!=='Sword_Dash')this.emit('crater',{p:v3(f.pos.x+Math.sin(f.yaw)*1.5,0,f.pos.z+Math.cos(f.yaw)*1.5),v:1.5});if(f.god.id==='neptune')this.spawn('ring',f,v3(f.pos.x,0,f.pos.z),v3(),1,34,44)}
  this.ents=this.ents.filter(e=>!e.dead)}
 meters(){for(const f of this.f){const b=f.st==='block';if(f.regenLock<=0&&!b)f.sta=Math.min(100,f.sta+(f.formT>0?.62:.46));if(f.st==='charge'){f.spi=Math.min(100,f.spi+.62);f.sur=Math.min(f.surMax,f.sur+.07);f.sta=Math.min(100,f.sta+.3)}else f.spi=Math.min(100,f.spi+.045);if(f.formT>0&&--f.formT===0)this.emit('formend',{f:f.slot});if(f.hideT>0&&--f.hideT===0){f.bite=false;this.emit('unhide',{f:f.slot,p:{...f.pos}})}if(this.training){f.sta=100;f.spi=100;f.sur=f.sur<100?100:Math.min(f.surMax,f.sur+.35);f.res=100}}
  if(!this.infinite&&this.over<0&&--this.time<=0){const [a,b]=this.f;const w=a.hp/a.max>=b.hp/b.max?0:1;this.ko(this.f[w],this.f[1-w])}
  if(this.over>=0){const w=this.f[this.over];if(w.st==='idle'&&w.ground&&w.t>40){w.set('win')}if(w.fly&&w.st==='idle')w.vel.y=-5}}
 // ---- ultimates: both fighters are staged for 6.5 s while beats land ----
 beginUlt(f:Fighter){const o=this.foe(f);this.ultBy=f.slot;this.ultT=0;this.ents=[];this.blockedUlt=o.st==='block';o.hideT=0;f.hideT=0;f.set('ult');f.vel=v3();o.set('victim');o.vel=v3();
  let dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,d=hyp(dx,dz);if(d<.1){dx=Math.sin(f.yaw);dz=Math.cos(f.yaw);d=1}f.yaw=Math.atan2(dx,dz);o.yaw=wrap(f.yaw+Math.PI);this.ultStart=[{...f.pos},{...o.pos}];const S:Record<string,number[]>={jupiter:[120,150,180,210,240,268,332],neptune:[150,190,230,270,335],pluto:[110,150,190,230,270,330],mars:[100,125,150,175,200,225,250,275,335],mercury:[80,100,120,140,160,180,200,220,240,260,280,300,335],vulcan:[150,215,330],diana:[90,115,140,165,190,215,240,265,335],minerva:[130,165,200,235,335]};const b=this.gates?GATE_BEATS:S[f.god.id],tot=(this.gates?560:330)*(this.blockedUlt?.5:1),lastW=.36;this.ultLen=this.gates?GATE_LEN:390;this.beats=b.map((t,i)=>[t,i===b.length-1?tot*lastW:tot*(1-lastW)/(b.length-1),i===b.length-1?'final':'beat']);this.emit('ult',{f:f.slot})}
 ultStep(){const f=this.f[this.ultBy],o=this.foe(f),t=++this.ultT;f.t++;o.t++;
  for(const [bt,D,k] of this.beats)if(t===bt){this.hurt(f,o,D*(f.formT>0?1.12:1),true);if(o.hp<=1)o.hp=k==='final'&&!this.training?0:1;f.comboN++;f.lastHit=0;this.emit('ubeat',{f:f.slot,k,p:{...o.pos},v:this.beats.findIndex(b=>b[0]===bt)})}
  if(t>=this.ultLen){this.ultT=-1;f.set('idle');f.invuln=20;const a=f.yaw;const base=this.gates?[{...f.pos,y:0},{...o.pos,y:0}]:this.ultStart;this.gates=false;f.pos={...base[0]};if(hyp(f.pos.x,f.pos.z)>RADIUS){f.pos.x*=.8;f.pos.z*=.8}f.ground=f.pos.y<.02;o.pos={...base[1]};const d=hyp(o.pos.x-f.pos.x,o.pos.z-f.pos.z);if(d<2.5){o.pos.x=f.pos.x+Math.sin(a)*3.4;o.pos.z=f.pos.z+Math.cos(a)*3.4}const r=hyp(o.pos.x,o.pos.z);if(r>RADIUS-.5){o.pos.x*=(RADIUS-.5)/r;o.pos.z*=(RADIUS-.5)/r}o.ground=o.pos.y<.02;o.fly=false;this.emit('ultend',{f:f.slot});if(o.hp<=0){o.hp=1;this.hurt(f,o,999,false,true)}else{o.set(o.ground?'down':'fall');o.vel=v3()}}}
}
