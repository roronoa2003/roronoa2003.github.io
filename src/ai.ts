// CPU opponent: delayed perception, tactics by level, and an n-gram model of the player's habits.
import {LEVELS,Level} from './data';
import {World,Fighter,Inp,noInp,V3,wrap} from './sim';
const hyp=Math.hypot;
export class Habits{ // variable-order (1..3) n-gram over player actions
 h:string[]=[]; m=new Map<string,Record<string,number>>();
 push(a:string){for(let n=1;n<=3;n++){if(this.h.length<n)break;const k=this.h.slice(-n).join('>');const r=this.m.get(k)??{};r[a]=(r[a]??0)+1;this.m.set(k,r)}this.h.push(a);if(this.h.length>400)this.h.shift()}
 predict():{a:string;p:number}{for(let n=3;n>=1;n--){if(this.h.length<n)continue;const r=this.m.get(this.h.slice(-n).join('>'));if(!r)continue;let s=0,b='',bn=0;for(const k in r){s+=r[k];if(r[k]>bn){bn=r[k];b=k}}if(s>=(n===1?6:3))return{a:b,p:bn/s}}return{a:'',p:0}}
}
interface Snap{st:string;t:number;move:string;kind:string;pos:V3;air:boolean;s:number;seq:number}
export class CPU{save=false;
 lv:Level; hist:Snap[]=[]; habits=new Habits(); plan='';planT=0; blockT=0; heavyT=0; strafe=1; seen=0; decided=-1; comboLeft=0; fc=0; lastSt=''; nav:((a:V3,b:V3)=>{x:number;z:number}|null)|null=null; style={range:1,air:.25};
 constructor(public w:World,public me:number,level:number){this.lv=LEVELS[level];(w.f[me] as any).cpuDmg=this.lv.dmg;const g=w.f[me].god.id;this.style.air={mercury:.4,diana:.35,jupiter:.3}[g as string]??.2}
 r(){return this.w.rnd()}
 observe(o:Fighter){ // learn from every new action
  const key=o.st+(o.move?.id??o.spec?.id??'');if(key!==this.lastSt||o.t<=1&&(o.st==='attack')){if(key!==this.lastSt||o.t===1){this.seen++;let a='';if(o.st==='attack')a=o.move!.kind[0]==='l'&&o.move!.kind==='light'?'L':o.move!.kind==='launch'?'U':o.move!.kind==='air'?'A':o.move!.kind==='dive'?'D':'H';else if(o.st==='cast')a='S';else if(o.st==='block')a='B';else if(o.st==='dash')a='E';else if(o.st==='windup')a='C';if(a)this.habits.push(a)}this.lastSt=key}
  this.hist.push({st:o.st,t:o.t,move:o.move?.id??'',kind:o.move?.kind??'',pos:{...o.pos},air:o.air,s:o.move?.s??o.spec?.s??0,seq:this.seen});if(this.hist.length>40)this.hist.shift()}
 /** blows go where they are aimed, so the CPU has to aim too; weaker levels aim worse */
 think():Inp{const i=this.plan_(),w=this.w,f=w.f[this.me],o=w.f[1-this.me];if((i.light||i.heavy||i.q||i.e||f.st==='windup')&&!i.dash){const a=Math.atan2(o.pos.x-f.pos.x,o.pos.z-f.pos.z)+(this.r()-.5)*Math.max(0,this.lv.react-8)*.035;i.mx=Math.sin(a);i.mz=Math.cos(a)}return i}
 plan_():Inp{
  const i=noInp(),w=this.w,f=w.f[this.me],o=w.f[1-this.me],L=this.lv;this.observe(o);this.fc++;if(w.over>=0||w.ultT>=0)return i;
  const s=this.hist[Math.max(0,this.hist.length-1-L.react)];const dx=o.pos.x-f.pos.x,dz=o.pos.z-f.pos.z,dy=o.pos.y-f.pos.y,d=hyp(dx,dz)||.01,ux=dx/d,uz=dz/d;const go=(x:number,z:number)=>{i.mx+=x;i.mz+=z};
  const hidden=o.hideT>0&&L.react>9;
  // escapes
  if(f.helpless){if(f.res>=50&&f.t===10&&f.st!=='down'&&this.r()<L.recover*.45&&o.comboN>=3)i.resolve=true;if((f.st==='launch'||f.st==='fall')&&f.t===17&&f.pos.y>1.2&&this.r()<L.recover)i.fly=true;if(f.st==='down'&&this.r()<L.recover*.2)i.mx=ux;return i}
  // defence: react to what was seen `react` frames ago, or to a predicted habit
  const threat=(s.st==='attack'&&s.t<s.s+6)||(s.st==='windup'&&s.t>8);const reach=d<4.6&&Math.abs(dy)<2.6;
  if(threat&&reach&&this.decided!==s.seq&&(f.free||f.st==='idle')){this.decided=s.seq;const p=this.habits.predict();const boost=1+L.learn*.12*(p.p>.5?1:0);const q=this.r();
   if(q<L.dodge*.55){i.dash=true;const side=this.r()<.5?1:-1;i.mx=uz*side;i.mz=-ux*side;return i}
   if(q<L.dodge*.55+L.block*boost*.85){this.blockT=16+Math.floor(this.r()*12);if(this.r()<L.parry){this.blockT=10;(this as any).tap=Math.max(1,(s.s||8)-s.t-L.react+1)}}}
  const live=w.ents.some(e=>e.own!==this.me&&hyp(e.p.x-f.pos.x,e.p.y-f.cy,e.p.z-f.pos.z)<4+L.block*2&&e.kind!=='ring');
  if(live&&this.fc%9===0&&this.r()<L.block*.7){if(this.r()<L.dodge+.15){i.dash=true;i.mx=uz*this.strafe;i.mz=-ux*this.strafe;return i}this.blockT=16}
  if(L.learn>0&&f.free&&reach&&d<3.2&&this.fc%14===0&&this.blockT<=0){const p=this.habits.predict();if((p.a==='L'||p.a==='H')&&p.p>.55&&o.st!=='block'&&this.r()<L.learn*.4)this.blockT=12;}
  if((this as any).tap>0){if(--(this as any).tap>0)return i}
  if(this.blockT>0&&(f.free||f.st==='block')&&f.sta>8){this.blockT--;i.block=true;return i}
  // finish or start combos
  if(f.st==='windup'){i.heavyHeld=this.heavyT-->0;return i}
  if(f.st==='attack'||f.st==='chase'||f.st==='dash'){
   if(f.st==='attack'&&f.hitDone&&f.t>f.move!.s+3&&this.comboLeft>0&&!f.buf){this.comboLeft--;const c=f.comboN,q=this.r();
    if(f.canChase>0&&(o.st==='launch'||o.st==='fall')&&d+Math.abs(dy)>2.4&&q<.4+L.aggr*.5)i.dash=true;
    else if(c>=2&&f.move!.kind==='light'&&q<.22+L.special*.25)i.heavy=true,i.back=q<.2+L.special*.12;
    else if(L.special>.5&&c>=3&&f.spi>=f.god.q.cost&&q<.4)i.q=true; else if(L.special>.3&&f.move!.kind==='air'&&q>.72)i.heavy=true; else i.light=true}
   return i}
  // transformations and ultimates
  if(f.sur<20)this.save=f.god.id==='jupiter'&&this.r()<.45;if(f.sur>=(this.save&&f.hp>f.max*.25?200:100)&&this.fc%20===0&&this.r()<L.special*.7&&(d<9)&&(o.st!=='block'||L.special<.5)){i.ult=true;return i}
  if(f.sur>=50&&f.sur<82&&f.formT<=0&&this.fc%40===0&&this.r()<L.special*.35&&d>3){i.form=true;return i}
  if(f.res>=50&&f.hp<f.max*.45&&d>5&&this.fc%30===0&&this.r()<L.recover*.5)i.resolve=true;
  // meet an airborne opponent in the air
  if(o.fly&&!f.fly&&f.ground&&dy>2&&this.fc%12===0&&this.r()<.16+L.aggr*.5){i.fly=true;return i}
  if(f.fly&&!o.air&&f.pos.y>2.4&&d<7&&this.fc%10===0&&this.r()<.12+L.aggr*.38){i.heavy=true;i.down=true;i.back=true;return i}
  if(f.fly&&!o.air&&f.pos.y<=2.4)i.down=true;
  if(!f.fly&&f.ground&&!o.air&&this.fc%180===0&&this.r()<this.style.air*L.special*.8&&d>5){i.fly=true;return i}
  if(hidden){if(this.fc%50<25)go(uz*this.strafe,-ux*this.strafe);if(this.fc%40===0&&this.r()<.4)this.blockT=20;return i}
  // approach and spacing
  const ideal=2.1;if(this.fc%46===0)this.strafe=this.r()<.5?-1:1;
  if(--this.planT<=0){const q=this.r();this.plan=d>7&&f.spi<34&&q<.4?'charge':q<L.aggr?'press':'circle';this.planT=20+Math.floor(this.r()*34*(1.6-L.aggr))}
  const canS=f.spi>=f.god.q.cost&&this.fc%16===0;
  if(canS&&(f.free)&&this.r()<L.special*(d>4.2?.34:.12)){const e=f.spi>=f.god.e.cost&&this.r()<.5;const id=e?f.god.e.id:f.god.q.id;const near=['aegis','gale','shield','spikes','whirl'].includes(id);if(!near||d<(id==='shield'?8:6.5)){if(id!=='shade'||d>3){if(e)i.e=true;else i.q=true;return i}}}
  if(this.plan==='charge'&&d>5.5){i.charge=true;return i}
  let n:{x:number;z:number}|null=null;if(this.nav&&f.ground&&d>4)n=this.nav(f.pos,o.pos);const wx=n?n.x:ux,wz=n?n.z:uz;
  if(this.plan==='press'){if(d>ideal){go(wx,wz);if(d>5.5&&f.sta>45&&this.fc%28===0&&this.r()<L.aggr*.55)i.dash=true}
   if(f.fly&&Math.abs(dy)>.8){i.up=dy>0;i.down=dy<0}
   if(d<3.3&&Math.abs(dy)<1.7&&f.free&&f.sta>10){const wait=L.react>20?.10:L.react>14?.2:.42;if(this.r()<wait){const p=this.habits.predict();const guard=s.st==='block'||(p.a==='B'&&p.p>.5&&this.r()<L.learn);this.comboLeft=1+Math.floor(this.r()*L.combo);if(guard&&this.r()<.30+L.learn*.35&&f.ground){i.heavy=true;i.heavyHeld=true;this.heavyT=24+Math.floor(this.r()*10)}else if(this.r()<.24){i.heavy=true;i.heavyHeld=false;this.heavyT=0}else i.light=true}}}
  else{go(uz*this.strafe*.8,-ux*this.strafe*.8);if(d<3.2)go(-ux*.8,-uz*.8);else if(d>6)go(ux*.7,uz*.7)}
  return i}
}
