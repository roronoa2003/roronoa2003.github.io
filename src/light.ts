// Light that belongs to the place: a baked grid of bounced light, drifting cloud shade, and a private sun shadow for each fighter.
// The maths follows src/cinematicKit.ts; the hooks go into three's shared light chunks so every lit surface, batched, instanced or skinned, takes part.
import * as T from 'three';
import {U} from './gfx';
import type {SkyId} from './arena';
/** every new feature has a switch */
export {FX15} from './visuals';import {FX15} from './visuals';
const N=[17,7,17],MIN=new T.Vector3(-24,.15,-24),SIZE=new T.Vector3(48,11.85,48);
const tex=(d:Uint16Array)=>{const t=new T.Data3DTexture(d as any,N[0],N[1],N[2]*3);t.format=T.RGBAFormat;t.type=T.HalfFloatType;t.minFilter=t.magFilter=T.LinearFilter;t.unpackAlignment=8;t.needsUpdate=true;return t};
Object.assign(U,{kP:{value:tex(new Uint16Array(N[0]*N[1]*N[2]*12))},kPk:{value:0},kPg:{value:1},uCloud:{value:0},kTime:(U as any).uTime});
const L=U as any,grids:Record<string,T.Data3DTexture>={};
export async function loadProbes(){const r=await fetch('env/probes.bin');if(!r.ok)throw new Error('probes '+r.status);const b=new Uint16Array(await r.arrayBuffer()),n=N[0]*N[1]*N[2]*12;(['day','sunset','storm','moon']as SkyId[]).forEach((s,i)=>grids[s]=tex(b.slice(i*n,(i+1)*n)))}
export const setProbes=(s:SkyId,on=true)=>{if(grids[s])L.kP.value=grids[s];L.kPk.value=on&&FX15.probes&&grids[s]?1:0;L.uCloud.value=on&&FX15.clouds?({day:.30,sunset:.22,storm:.12,moon:.18}as any)[s]:0};
// ---- shared shader text
{const C=T.ShaderChunk as any;const swap=(k:string,a:string,b:string)=>{if(!C[k].includes(a))throw new Error('light.ts: text not found in '+k);C[k]=C[k].replace(a,b)};
 C.lights_pars_begin+=`
#ifdef STANDARD
uniform highp sampler3D kP;uniform float kPk,kPg,uCloud,kTime,uSpin;
vec3 kWorld(){return cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;}
vec3 kProbe(vec3 p,vec3 N){vec3 C=vec3(${N.map(x=>x+'.').join(',')}),g=clamp((p+N*.5-vec3(${MIN.toArray().map(x=>x.toFixed(2))}))/vec3(${SIZE.toArray().map(x=>x.toFixed(2))}),0.,1.),t=g*(C-1.)+.5;vec2 q=t.xy/C.xy;vec4 b=vec4(1.,N);return max(vec3(dot(texture(kP,vec3(q,t.z/(3.*C.z))),b),dot(texture(kP,vec3(q,(t.z+C.z)/(3.*C.z))),b),dot(texture(kP,vec3(q,(t.z+2.*C.z)/(3.*C.z))),b)),0.)*kPg;}
/* slow cloud shade: broad and soft, lighter over the plaza so the fight stays readable */
float kCloud(vec3 p){vec2 q=p.xz*.011+vec2(kTime*.010,kTime*.006);float n=sin(q.x+1.7*sin(q.y*.8+.5))+sin(q.y*1.3-.9*sin(q.x*1.1))+.6*sin((q.x+q.y)*2.1+sin(q.x*1.7)*1.3)+.35*sin(q.x*4.3-q.y*3.1);float k=smoothstep(.0,1.5,n);return 1.-uCloud*k*mix(.55,1.6,smoothstep(20.,70.,length(p.xz)));}
#ifdef KIT_PS
uniform highp sampler2D kS;uniform mat4 kSM;uniform float kST,kSR;
float kIgn(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
vec2 kSp(int i,float n,float a){float r=sqrt((float(i)+.5)/n),t=float(i)*2.39996323+a;return r*vec2(cos(t),sin(t));}
float kPrivate(vec3 p,vec3 N,vec3 L){float sl=sqrt(max(1.-dot(N,L)*dot(N,L),0.));vec4 c=kSM*vec4(p+N*max(kST*(1.4+2.4*sl),.0022+.0030*sl),1.);if(any(lessThan(c.xyz,vec3(0.)))||any(greaterThan(c.xyz,vec3(1.))))return 1.;float a=kIgn(gl_FragCoord.xy+uSpin*5.588238)*6.2831853,w=kST*float(textureSize(kS,0).x),s=0.,h=0.;vec2 v=vec2(cos(a),sin(a)),v0=v;float n=uSpin>0.?9.:14.;for(int i=0;i<7;i++){float d=texture(kS,c.xy+v*sqrt((float(i)+.5)/7.)*.02/w).r;if(d<c.z){s+=d;h+=1.;}v=mat2(-.7373688,.6754903,-.6754903,-.7373688)*v;}if(h<.5)return 1.;float gap=(c.z-s/h)*kSR,r=clamp(gap*.022,kST*1.25,.028)/w,l=0.,b=kST*.6/kSR;v=v0;for(int i=0;i<14;i++){if(float(i)>=n)break;l+=step(c.z-b,texture(kS,c.xy+v*sqrt((float(i)+.5)/n)*r).r);v=mat2(-.7373688,.6754903,-.6754903,-.7373688)*v;}return l/n;}
#endif
#endif`;
 const call='getDirectionalLightInfo( directionalLight, directLight );';
 swap('lights_fragment_begin',call,call+`
  #ifdef STANDARD
  if(uCloud>0.)directLight.color*=kCloud(kWorld());
  #ifdef KIT_PS
  if(kST>0.){directLight.color*=kPrivate(kWorld(),inverseTransformDirection(nonPerturbedNormal,viewMatrix),inverseTransformDirection(directLight.direction,viewMatrix));}
  #endif
  #endif`);
 // on fighters the wide plaza map only has to show shade from elsewhere: move its test 65 cm toward the sun (its blocker search is 30 cm wide and would find the head itself), the private map does the rest
 {const k=/vDirectionalShadowCoord\[ i \] \)/;if(!k.test(C.lights_fragment_begin))throw new Error('light.ts: shadow lookup not found');C.lights_fragment_begin=C.lights_fragment_begin.replace(k,'vDirectionalShadowCoord[ i ]-KSB )');C.lights_pars_begin+=`
#ifdef KIT_PS
#define KSB vec4(0.,0.,kST>0.?.0045:0.,0.)
#else
#define KSB vec4(0.)
#endif`}
 // the baked grid takes over from the plain sky and ground light, and hands back over the last four metres
 C.lights_fragment_maps+=`
#if defined(STANDARD)&&defined(RE_IndirectDiffuse)
 if(kPk>0.){vec3 w_=kWorld();float e_=max(max(abs(w_.x),abs(w_.z))-20.,w_.y-9.);float q_=kPk*(1.-smoothstep(0.,4.,e_));if(q_>0.){irradiance*=1.-q_;iblIrradiance=mix(iblIrradiance,kProbe(w_,inverseTransformDirection(geometryNormal,viewMatrix)),q_);}}
#endif`;
 // reflections on fighters come from the plaza itself, corrected for where the fighter stands
 swap('envmap_physical_pars_fragment','reflectVec = inverseTransformDirection( reflectVec, viewMatrix );',`reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
			#ifdef KIT_BOX
			{vec3 p_=clamp(cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz,vec3(-19.,.02,-19.),vec3(19.,11.9,19.)),d_=reflectVec+vec3(1e-5);vec3 t_=max((vec3(-20.5,0.,-20.5)-p_)/d_,(vec3(20.5,12.,20.5)-p_)/d_);reflectVec=normalize(p_+d_*min(min(t_.x,t_.y),t_.z)-vec3(0.,1.6,0.));}
			#endif`);
 // materials without their own hook still need the shared values
 (T.Material.prototype as any).onBeforeCompile=function(s:any){if(s?.uniforms)Object.assign(s.uniforms,{kP:L.kP,kPk:L.kPk,kPg:L.kPg,uCloud:L.uCloud,kTime:L.kTime,uSpin:L.uSpin})};
}
/** a tight sun map around one fighter, about a millimetre a point in close-ups */
export class PrivateShadow{cam=new T.OrthographicCamera(-1,1,1,-1,.01,10);rt:T.WebGLRenderTarget|null=null;un={kS:{value:null as any},kSM:{value:new T.Matrix4()},kST:{value:0},kSR:{value:1}};scene=new T.Scene();mat=new T.MeshDepthMaterial({side:T.DoubleSide});
 constructor(){this.scene.matrixWorldAutoUpdate=false;this.scene.overrideMaterial=this.mat;const d=new T.DepthTexture(1,1,T.UnsignedIntType);d.needsUpdate=true;this.un.kS.value=d}
 off(){this.un.kST.value=0}
 render(r:T.WebGLRenderer,objs:T.Object3D[],at:T.Vector3,radius:number,sun:T.Vector3,res:number){if(this.rt?.width!==res){this.rt?.dispose();this.rt=new T.WebGLRenderTarget(res,res,{minFilter:T.NearestFilter,magFilter:T.NearestFilter});this.rt.depthTexture=new T.DepthTexture(res,res,T.UnsignedIntType);this.un.kS.value=this.rt.depthTexture}
  const c=this.cam,tx=2*radius/res;c.left=c.bottom=-radius;c.right=c.top=radius;c.near=.01;c.far=radius*4;c.up.set(0,1,0);c.position.copy(sun).multiplyScalar(radius*2).add(at);c.lookAt(at);c.updateMatrixWorld(true);const x=new T.Vector3().setFromMatrixColumn(c.matrixWorld,0),y=new T.Vector3().setFromMatrixColumn(c.matrixWorld,1),a=at.dot(x),b=at.dot(y);c.position.addScaledVector(x,Math.round(a/tx)*tx-a).addScaledVector(y,Math.round(b/tx)*tx-b);c.updateProjectionMatrix();c.updateMatrixWorld(true);
  const old=r.getRenderTarget(),ac=r.autoClear;r.autoClear=true;r.setRenderTarget(this.rt);(this.scene.children as any)=objs;r.render(this.scene,c);(this.scene.children as any)=[];r.setRenderTarget(old);r.autoClear=ac;
  this.un.kSM.value.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);this.un.kST.value=tx;this.un.kSR.value=c.far-c.near}
 dispose(){this.rt?.dispose();this.mat.dispose()}}
/** the plaza as seen from its middle, without fighters, for reflections on armour */
export class LocalSky{rt:T.WebGLRenderTarget|null=null;tex:{value:T.Texture|null}={value:null};
 take(r:T.WebGLRenderer,scene:T.Scene,hide:T.Object3D[]){const vis=hide.map(o=>o.visible);hide.forEach(o=>o.visible=false);const cube=new T.WebGLCubeRenderTarget(256,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),c=new T.CubeCamera(.1,2600,cube);c.position.set(0,1.6,0);c.updateMatrixWorld(true);const sm=r.shadowMap.autoUpdate;r.shadowMap.autoUpdate=true;c.update(r,scene);r.shadowMap.autoUpdate=sm;const g=new T.PMREMGenerator(r),n=g.fromCubemap(cube.texture);g.dispose();cube.dispose();this.rt?.dispose();this.rt=n;this.tex.value=n.texture;hide.forEach((o,i)=>o.visible=vis[i])}}
