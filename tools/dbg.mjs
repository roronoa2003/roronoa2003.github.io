import {open,ready,helpers} from './h.mjs';
const {p,errs,close}=await open({q:1,w:640,h:360,init:helpers});await ready(p);
await p.evaluate(async()=>{const G=__at;G.pick=['vulcan','neptune'];await G.begin('training');G.manual=true;document.querySelector('#load').hidden=true;tk(30);G.camera=()=>{};G.cam.position.set(5,1.7,5);G.cam.fov=50;G.cam.updateProjectionMatrix();G.cam.lookAt(0,1.2,0)});
const V=['','o=vec3(1.,0.,0.);a=.5;add=0.;','o=vec3(A_);a=.8;add=0.;'];
for(let i=0;i<3;i++){await p.evaluate(s=>{const m=__at.fx.ps.mesh.material;window.F0??=m.fragmentShader;m.fragmentShader=F0.replace('if(a<.004)discard;',s.replace('A_','texture2D(pA,q*.5+.5).a')+'if(a<.004)discard;');m.needsUpdate=true;__at.fx.blast({x:0,y:0,z:0},1.2,{fire:1});tk(12)},V[i]);await p.waitForTimeout(200);await p.screenshot({path:`/tmp/d${i}.png`})}
console.log([...new Set(errs)].filter(e=>!/ReadPix/.test(e)).join('\n').slice(0,1500));await close();
