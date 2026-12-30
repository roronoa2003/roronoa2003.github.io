// looks for bodies that turn over, snap or fold when they should be standing
import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:0,w:160,h:120,init:helpers});await ready(p);
const pairs=[['mars','vulcan'],['jupiter','mercury'],['neptune','diana'],['pluto','minerva']];const T={};const DTS=(process.argv[2]||'60').split(',').map(Number);
for(const pr of pairs){const r=await p.evaluate(async([pr,DTS])=>{const G=__at;G.manual=true;G.demo=true;G.level=3;G.pick=pr;await G.begin('cpu');const o={},ex=[];const V=G.camP.constructor;const prev=[{},{}];const stand=['idle','attack','block','windup','cast','parry','clash','land','break','hit','charge','jump','dash'];let n=0;
 while(G.state==='fight'&&n++<4200){G.tick(1/DTS[n%DTS.length]);for(const i of[0,1]){const v=G.v[i],f=G.w.f[i],R=v.rig;if(v.override||f.st==='ult'||f.st==='victim'){prev[i]={};continue}const up=j=>new V(0,1,0).applyQuaternion(R.D[j]).applyQuaternion(v.root.quaternion).y;const h=up(0),c=up(2),hd=up(4);const add=(k,d)=>{const q=k+' '+f.st+(f.move?':'+f.move.id:'')+(f.fly&&!f.ground?' fly':'');o[q]=(o[q]||0)+1;if(ex.length<14&&!ex.some(e=>e.startsWith(q)))ex.push(q+' t'+f.t+' '+d)};
  if(stand.includes(f.st)&&h<.45)add('hips over',h.toFixed(2));if(stand.includes(f.st)&&f.st!=='dash'&&hd<.05&&!(f.fly&&!f.ground))add('head over',hd.toFixed(2));
  for(const j of[0,2,4,5,6,8,9,11,12,14,15]){const q=R.D[j].clone().premultiply(v.root.quaternion);const l=prev[i][j];if(l&&prev[i].w===G.w.stop){const a=2*Math.acos(Math.min(1,Math.abs(q.dot(l))));if(a>.95)add('snap b'+j,a.toFixed(2))}prev[i][j]=q}prev[i].w=G.w.stop;
  for(const k of v.sk){const d=k.b.quaternion;if(!isFinite(d.x))add('nan','sk')}
  const kn=[[11,12,13],[14,15,16]];for(const[a,b,c2]of kn){const x=R.P[b].clone().sub(R.P[a]),y=R.P[c2].clone().sub(R.P[b]);const fw=new V(0,0,1).applyQuaternion(R.D[0]);const cr=x.clone().normalize(),dv=y.clone().normalize();const bend=dv.sub(cr).dot(fw);if(bend>.35&&stand.includes(f.st)&&f.ground)add('knee backwards',bend.toFixed(2))}
 }}return{o,ex,n}},[pr,DTS]);for(const k in r.o)T[k]=(T[k]||0)+r.o[k];console.log(pr.join(' v '),r.n,'frames',r.ex.slice(0,14).join(' | '))}
console.log(Object.entries(T).sort((a,b)=>b[1]-a[1]).slice(0,24).map(e=>e.join(' = ')).join('\n')||'no faults');
console.log([...new Set(errs)].filter(e=>!/ReadPixels/.test(e)).slice(0,5).join('\n')||'clean');await close();
