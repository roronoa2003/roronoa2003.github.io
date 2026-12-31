// Shared shader globals, material patching, water, post chain.
import {FX15} from './visuals';
import * as T from 'three';
import {EffectComposer} from 'three/examples/jsm/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/examples/jsm/postprocessing/RenderPass.js';
import {ShaderPass} from 'three/examples/jsm/postprocessing/ShaderPass.js';
import {UnrealBloomPass} from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import {SMAAPass} from 'three/examples/jsm/postprocessing/SMAAPass.js';
import {N8AOPass} from 'n8ao';
import {VISUALS,DBG} from './visuals';
import {Pass} from 'three/examples/jsm/postprocessing/Pass.js';
import {TemporalAA,VelocityPass,SkinScatter,hdrTarget} from './cinematicKit';
/** Random values laid out once in a small texture. Green holds red shifted by (37,17), so one filtered lookup gives smooth 3D noise. */
const VN=(()=>{const N=256,r=new Uint8Array(N*N),d=new Uint8Array(N*N*2);let s=1234567;for(let i=0;i<N*N;i++){s=(Math.imul(s,1664525)+1013904223)>>>0;r[i]=s>>>24}for(let y=0;y<N;y++)for(let x=0;x<N;x++){const i=y*N+x;d[i*2]=r[i];d[i*2+1]=r[((y+17)%N)*N+(x+37)%N]}const t=new T.DataTexture(d,N,N,T.RGFormat,T.UnsignedByteType);t.wrapS=t.wrapT=T.RepeatWrapping;t.minFilter=t.magFilter=T.LinearFilter;t.unpackAlignment=1;t.needsUpdate=true;return t})();
// ---- lights that are off, and the sun on faces turned away from it, cost nothing
{let c=T.ShaderChunk.lights_fragment_begin;const RE='RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';const i=c.indexOf(RE);if(i>0)c=c.slice(0,i)+'if(directLight.visible&&dot(geometryNormal,directLight.direction)>0.){'+RE+'}'+c.slice(i+RE.length);c=c.replace('directionalLightShadow = directionalLightShadows[ i ];\n\t\tdirectLight.color *= ( directLight.visible && receiveShadow )','directionalLightShadow = directionalLightShadows[ i ];\n\t\tdirectLight.color *= ( directLight.visible && receiveShadow && dot(geometryNormal,directLight.direction)>0. )');T.ShaderChunk.lights_fragment_begin=c}
const SPIN={value:0};
/** With the temporal picture on, eight frames together hold more detail than one, so finer texture levels can be read */
export const SHARP='uniform float kMip;\n#undef texture2D\n#define texture2D(a,b) texture(a,b,kMip)\n';
export const U={kMip:{value:0},uSpin:SPIN,tVN:{value:VN as T.Texture},uTime:{value:0},uSun:{value:new T.Vector3(0,1,0)},uSunCol:{value:new T.Color(1,1,1)},uFogCol:{value:new T.Color(.5,.5,.6)},uFogSun:{value:new T.Color(1,.6,.3)},uFogD:{value:.0012},uWet:{value:0},uWind:{value:new T.Vector3(1,0,.3)},uFlash:{value:0},uHole:{value:new T.Vector4(0,0,0,0)},/* the burning lake: height, how fast its light dies upward, radius it is brightest within, strength */uLake:{value:new T.Vector4(0,.16,30,0)},uDbg:{value:0}};
// ---- sun shadows that sharpen at the contact and blur with the distance to whatever casts them
{const c=T.ShaderChunk.shadowmap_pars_fragment,a=c.indexOf('#if defined( SHADOWMAP_TYPE_PCF )'),b=c.indexOf('#elif defined( SHADOWMAP_TYPE_PCF_SOFT )');if(a>0&&b>a)T.ShaderChunk.shadowmap_pars_fragment=c.slice(0,a)+`#if defined( SHADOWMAP_TYPE_PCF )
   float an=6.2832*fract(52.9829189*fract(dot(gl_FragCoord.xy+uSpin*5.588238,vec2(.06711056,.00583715))));vec2 tx=1./shadowMapSize;float zb=0.,nb=0.;float sr=max(.30/48.,2.*tx.x);
   /* the ring turns a little every picture and the temporal step adds eight of them up, so each needs fewer points */vec2 dr=vec2(cos(an),sin(an)),d0=dr;float n1=uSpin>0.?8.:10.,n2=uSpin>0.?11.:18.;for(int i=0;i<10;i++){if(float(i)>=n1)break;float r=sqrt((float(i)+.5)/n1)*sr;float z=unpackRGBAToDepth(texture2D(shadowMap,shadowCoord.xy+dr*r));dr=mat2(-.7373688,.6754903,-.6754903,-.7373688)*dr;if(z<shadowCoord.z){zb+=z;nb+=1.;}}
   if(nb>n1-.5&&(shadowCoord.z-zb/nb)*145.*.022/48.<sr*.8)shadow=0.;else if(nb>0.){float pen=clamp((shadowCoord.z-zb/nb)*145.*.022/48.,1.1*tx.x,sr);shadow=0.;dr=d0;for(int i=0;i<18;i++){if(float(i)>=n2)break;float r=sqrt((float(i)+.5)/n2)*pen;shadow+=texture2DCompare(shadowMap,shadowCoord.xy+dr*r,shadowCoord.z);dr=mat2(-.7373688,.6754903,-.6754903,-.7373688)*dr;}shadow/=n2;}
  `+c.slice(b)}
export const NOISE=`uniform sampler2D tVN;
float vt(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return texture2D(tVN,(i+f+.5)/256.).r;}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
vec2 vor(vec2 p){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(float(x),float(y));vec2 o=vec2(h12(i+g),h12(i+g+31.7));float d=length(g+o-f);if(d<a){b=a;a=d;}else if(d<b)b=d;}return vec2(a,b-a);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vt(p);p=p*2.03+17.1;a*=.5;}return s;}`;
/** a texture laid on from three sides, reading only the sides that show */
export const TRI3=`vec3 tri(sampler2D t,vec3 p,vec3 b){vec3 x=dFdx(p)*exp2(kMip),y=dFdy(p)*exp2(kMip),c=vec3(0.);if(b.x>0.)c+=textureGrad(t,p.zy,x.zy,y.zy).rgb*b.x;if(b.y>0.)c+=textureGrad(t,p.xz,x.xz,y.xz).rgb*b.y;if(b.z>0.)c+=textureGrad(t,p.xy,x.xy,y.xy).rgb*b.z;return c;}`;
/** the plaza can break open: nothing is drawn inside the hole, whose edge follows the broken stone */
export const HOLE='if(uHole.z>0.){vec2 h_=vWP.xz-uHole.xy;float a_=atan(h_.y,h_.x);float r_=uHole.z*(1.+.09*sin(a_*5.+1.)+.06*sin(a_*11.+.4)+.03*sin(a_*23.));if(dot(h_,h_)<r_*r_&&vWP.y>-3.)discard;}';
export const FOGFN=`uniform vec3 uFogCol,uFogSun,uSun;uniform float uFogD,uDbg;
vec3 heightFog(vec3 col,vec3 wp){vec3 d=wp-cameraPosition;float l=length(d);vec3 r=d/max(l,1e-3);float k=.022;float hy=max(cameraPosition.y+9.,0.);float e=abs(r.y)>1e-3?(1.-exp(-k*r.y*l))/(k*r.y):l;float f=1.-exp(-uFogD*exp(-k*hy)*max(e,0.));float s=pow(max(dot(r,uSun),0.),7.);return mix(col,uFogCol+uFogSun*s,clamp(f,0.,.94));}`;
type Patch={vHead?:string;v?:string;vEnd?:string;fHead?:string;map?:string;normal?:string;rough?:string;emissive?:string;out?:string;u?:Record<string,T.IUniform>;key?:string;light?:string};
/** adds world position, height fog and custom hooks to a standard material */
export function patch<M extends T.MeshStandardMaterial>(m:M,p:Patch={}):M{
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,U,p.u);
  s.vertexShader='varying vec3 vWP;\n'+(p.vHead??'')+'\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+(p.v??'')).replace('#include <project_vertex>',`#include <project_vertex>
   {vec4 w_=vec4(transformed,1.);
   #ifdef USE_BATCHING
   w_=batchingMatrix*w_;
   #endif
   #ifdef USE_INSTANCING
   w_=instanceMatrix*w_;
   #endif
   vWP=(modelMatrix*w_).xyz;}
   `+(p.vEnd??''));
  let f=s.fragmentShader; const hook=(tag:string,add?:string,after=true)=>{if(add)f=f.replace(`#include <${tag}>`,after?`#include <${tag}>\n${add}`:`${add}\n#include <${tag}>`)};
  hook('map_fragment',p.map);hook('normal_fragment_maps',p.normal);hook('roughnessmap_fragment',p.rough);hook('emissivemap_fragment',p.emissive);hook('lights_fragment_end',p.light);
  f=f.replace('#include <fog_fragment>',(p.out??'')+'\ngl_FragColor.rgb=heightFog(gl_FragColor.rgb,vWP);\n'+DBG).replace('#include <tonemapping_fragment>','').replace('#include <opaque_fragment>','#include <opaque_fragment>');
  s.fragmentShader=(/^(leaf|bark|ivy|terr2true|terr2false|dist|scree|slab)/.test(p.key??'')?'uniform float kMip;\n':SHARP)+'varying vec3 vWP;uniform float uTime,uWet;\n'+NOISE+FOGFN+'\n'+(p.fHead??'')+'\n'+f;};
 m.customProgramCacheKey=()=>p.key??JSON.stringify([p.v,p.map,p.normal,p.rough,p.emissive,p.out,p.light,p.vEnd,p.vHead]);return m}
export interface Quality{name:string;scale:number;shadow:number;ao:boolean;bloom:boolean;refl:number;gloss:number;ray:number;grass:number;smaa:boolean;rain:number;tex:number}
export const QUAL:Quality[]=[
 {name:'Low',scale:.7,shadow:1024,ao:false,bloom:false,refl:0,gloss:0,ray:0,grass:.25,smaa:false,rain:.4,tex:.5},
 {name:'Medium',scale:.85,shadow:1536,ao:false,bloom:true,refl:.3,gloss:.35,ray:0,grass:.6,smaa:false,rain:.7,tex:1},
 {name:'High',scale:1,shadow:2048,ao:true,bloom:true,refl:.5,gloss:.5,ray:1,grass:1,smaa:true,rain:1,tex:1},
 {name:'Ultra',scale:1.25,shadow:4096,ao:true,bloom:true,refl:.75,gloss:.8,ray:2,grass:1.4,smaa:true,rain:1.3,tex:1}];
const FINAL={uniforms:{uHeat:{value:0},uAd:{value:1},tDiffuse:{value:null as any},tDepth:{value:null as any},uInv:{value:new T.Matrix4()},uVP:{value:new T.Matrix4()},uCam:{value:new T.Vector3()},uSunS:{value:new T.Vector3()},uShaft:{value:.5},uShaftCol:{value:new T.Color(1,.7,.4)},uExp:{value:1},uTint:{value:new T.Color(1,1,1)},uLift:{value:new T.Color(0,0,0)},uSat:{value:1.05},uCon:{value:1.06},uVig:{value:VISUALS.lens.vignette},uTime:U.uTime,uDbg:U.uDbg,uPost:{value:1},uShk:{value:[new T.Vector4(),new T.Vector4(),new T.Vector4(),new T.Vector4()]},uSunD:U.uSun,uFl:U.uFlash,uSpin:SPIN,uWet:U.uWet,uRay:{value:1},uPulse:{value:0},uGray:{value:0},uSh:{value:null as any},uSM:{value:new T.Matrix4()},uDust:{value:.5},uDustC:{value:new T.Color(1,.7,.45)},uDustA:{value:new T.Color(.3,.35,.45)},uNear:{value:new T.Color(1,1,1)},uMid:{value:new T.Color(1,1,1)},uFar:{value:new T.Color(1,1,1)},tAir:{value:null as any},uPart:{value:0}, /* 0 all in one, 1 only contact shadows and air, 2 only the grade */uAir:{value:0},uNF:{value:new T.Vector2(.05,2000)},uWnd:U.uWind,uRes:{value:new T.Vector2(1,1)}},
 vertexShader:`varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`,
 fragmentShader:`varying vec2 vUv;uniform sampler2D tDiffuse,tDepth;uniform mat4 uInv,uVP;uniform vec3 uCam,uSunS,uShaftCol,uTint,uLift,uSunD;uniform vec2 uRes;uniform float uShaft,uExp,uSat,uCon,uVig,uTime,uFl,uWet,uRay,uPulse,uGray,uDust,uDbg,uPost;uniform vec4 uShk[4];uniform sampler2D tAir;uniform vec2 uNF;uniform float uAir,uPart,uSpin,uHeat,uAd;uniform vec3 uNear,uMid,uFar;
 float lz(float d){return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x));}
 float upk(vec4 v){return dot(v,vec4(255./256.,255./65536.,255./16777216.,1./16777216.));}
 float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 vec3 wpos(vec2 uv,float d){vec4 q=uInv*vec4(uv*2.-1.,d*2.-1.,1.);return q.xyz/q.w;}
 vec3 agx(vec3 v){const mat3 a=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);v=a*v;v=clamp(log2(max(v,1e-10)),-12.47393,4.026069);v=(v+12.47393)/16.5;vec3 x2=v*v,x4=x2*x2;return 15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;}
 vec3 agxInv(vec3 v){const mat3 a=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);return a*v;}
 void main(){vec2 uv=vUv;if(uPulse>.001){vec2 c=uv-.5;float r=length(c);uv-=c*uPulse*.05*sin(r*26.-uTime*30.)*smoothstep(.7,.1,r);}
  for(int i=0;i<4;i++){vec4 s=uShk[i];if(s.w>0.){vec2 e=(uv-s.xy)*vec2(uRes.x/uRes.y,1.);float r=length(e),x=(r-s.z)/max(s.z*.34,.012);uv-=normalize(e+1e-5)*vec2(uRes.y/uRes.x,1.)*exp(-x*x)*s.w*sign(1.-x*.6);}}
  if(uHeat>0.&&(uPart<.5||uPart>1.5)){/* air shimmering over the lava: grows with distance, strongest low in the picture */float z=lz(texture2D(tDepth,uv).x);float k=smoothstep(7.,26.,z)*uHeat*smoothstep(1.05,.25,uv.y);vec2 q=uv*vec2(uRes.x/uRes.y,1.)*13.;uv+=k*.0016*vec2(sin(q.y*2.3+q.x*1.1-uTime*5.1)+.6*sin(q.y*5.1-q.x*2.7-uTime*8.3),.6*sin(q.x*3.1+q.y*1.7-uTime*4.3));}
  if(uPart>.5&&uPart<1.5)uv=vUv;vec3 c=texture2D(tDiffuse,uv).rgb;float d=texture2D(tDepth,uv).x;float dith=uPart>.5&&uPart<1.5?fract(52.9829189*fract(dot(gl_FragCoord.xy+uSpin*5.588238,vec2(.06711056,.00583715)))):h1(gl_FragCoord.xy+fract(uTime)*61.);
  if((uPart<.5||uPart>1.5)&&(uDbg>.5||uPost<.5)){if(uDbg>5.5&&uDbg<6.5){float z=d>.99999?1.:clamp(length(wpos(uv,d)-uCam)/60.,0.,1.);c=vec3(pow(z,.6));}if(uDbg<.5||uDbg>6.5||uDbg<1.5)c=agxInv(agx(c*uExp));else c=pow(max(c,0.),vec3(1./2.2));gl_FragColor=vec4(clamp(c,0.,1.),1.);return;}
  if(uPart<1.5){if(uRay>.5&&d<.99999){vec3 p=wpos(uv,d);
   // screen-space traced contact shadow toward the sun
   float cam=length(p-uCam);if(cam<30.){float occ=0.;vec3 sp=p+uSunD*.03;float st=.055;for(int i=0;i<9;i++){sp+=uSunD*st*(.7+.6*dith);vec4 q=uVP*vec4(sp,1.);vec2 s=q.xy/q.w*.5+.5;if(s.x<0.||s.x>1.||s.y<0.||s.y>1.)break;float sd=length(wpos(s,texture2D(tDepth,s).x)-uCam),me=length(sp-uCam);if(sd<me-.02&&sd>me-.35){occ=1.-float(i)/9.;break;}}c*=1.-occ*.30*smoothstep(30.,18.,cam);}
   // screen-space ray-traced reflections on wet or polished paving
   if(uRay>1.5&&p.y<.35&&p.y>-.8&&dot(p.xz,p.xz)<420.){vec2 e=1.5/uRes;vec3 a=wpos(uv+vec2(e.x,0.),texture2D(tDepth,uv+vec2(e.x,0.)).x)-p,b=wpos(uv+vec2(0.,e.y),texture2D(tDepth,uv+vec2(0.,e.y)).x)-p;vec3 n=normalize(cross(a,b));if(n.y<0.)n=-n;
    if(n.y>.94){n=normalize(mix(n,vec3(0,1,0),.8)+vec3(h1(floor(p.xz*40.))-.5,0.,h1(floor(p.zx*40.)+9.)-.5)*.035);vec3 v=normalize(p-uCam),r=reflect(v,n);float F=.04+.96*pow(1.-max(dot(-v,n),0.),5.);vec3 q=p;float st=.10*(1.+dith);vec3 hit=vec3(0.);float ok=0.;for(int i=0;i<30;i++){q+=r*st;st*=1.13;vec4 s4=uVP*vec4(q,1.);vec2 s=s4.xy/s4.w*.5+.5;if(s.x<0.||s.x>1.||s.y<0.||s.y>1.)break;float sd=length(wpos(s,texture2D(tDepth,s).x)-uCam),me=length(q-uCam);if(sd<me&&sd>me-st*2.2-.15){hit=texture2D(tDiffuse,s).rgb;vec2 g=smoothstep(vec2(0.),vec2(.12),s)*smoothstep(vec2(1.),vec2(.88),s);ok=g.x*g.y;break;}}c=mix(c,min(hit,vec3(4.)),ok*clamp(F*(.35+uWet*2.6),0.,.75));}}}
  if(uAir>.5){ // dust and sun shafts, worked out at half size and laid back along the edges of things
   vec2 as=1./vec2(textureSize(tAir,0));vec2 q=uv/as-.5;vec2 b=floor(q),f=q-b;float z0=lz(d);vec4 A=vec4(0.);float W=0.;for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec2 o=vec2(float(x),float(y)),s=(b+o+.5)*as;float w=mix(1.-f.x,f.x,o.x)*mix(1.-f.y,f.y,o.y)+.02;w/=.02+abs(lz(texture2D(tDepth,s).x)-z0)/z0;A+=texture2D(tAir,s)*w;W+=w;}A/=W;c=c*A.a+A.rgb;}}
  if(uPart>.5&&uPart<1.5){gl_FragColor=vec4(c,1.);return;}
  vec3 P=wpos(uv,d);float dist=d>.99999?900.:length(P-uCam);
  c+=uFl*vec3(.10,.12,.16);
  c*=uExp*uAd;
  {float a=smoothstep(5.,16.,dist),b=smoothstep(40.,260.,dist);vec3 g=mix(mix(uNear,uMid,a),uFar,b);c*=g;} // each depth plane has its own balance: fight, plaza, distance
  c=agx(c);
  {float l=dot(c,vec3(.2126,.7152,.0722));vec3 k=c-l;float s=length(k);c=l+k*uSat*(1.-uGray)*mix(1.42,1.16,smoothstep(.10,.34,s));} // vibrance: dull tones gain more than vivid ones
  {vec3 x=clamp(c,0.,1.);vec3 sc=mix(pow(x*2.,vec3(uCon*1.24))*.5,1.-pow((1.-x)*2.,vec3(uCon*1.10))*.5,step(vec3(.5),x));c=sc;}
  float l=dot(c,vec3(.2126,.7152,.0722));c=mix(c*uTint,c,.35)+uLift*(1.-l)*(1.-l);c=clamp(agxInv(c),0.,1.);
  vec2 q=vUv-.5;c*=1.-uVig*smoothstep(.25,.85,length(q*vec2(1.15,1.)));c+=(h1(gl_FragCoord.xy+uTime)-.5)/200.;gl_FragColor=vec4(c,1.);}`};
/** The haze in front of everything: dust that only shows where the sun reaches it, and shafts round the sun. rgb = light added, a = how much of the picture still gets through. */
const AIR=(f:any)=>new T.ShaderMaterial({depthTest:false,depthWrite:false,blending:T.NoBlending,uniforms:{uSpin:SPIN,tDepth:f.tDepth,uInv:f.uInv,uCam:f.uCam,uSunS:f.uSunS,uShaft:f.uShaft,uShaftCol:f.uShaftCol,uTime:f.uTime,uSunD:f.uSunD,uRay:f.uRay,uSh:f.uSh,uSM:f.uSM,uDust:f.uDust,uDustC:f.uDustC,uDustA:f.uDustA,uRes:f.uRes,tVN:U.tVN},vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:`varying vec2 vUv;uniform sampler2D tDepth,uSh,tVN;uniform mat4 uInv,uSM;uniform vec3 uCam,uSunS,uShaftCol,uSunD,uDustC,uDustA;uniform vec2 uRes;uniform float uShaft,uTime,uRay,uDust,uSpin;
 float upk(vec4 v){return dot(v,vec4(255./256.,255./65536.,255./16777216.,1./16777216.));}
 float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 r=texture2D(tVN,(i.xy+vec2(37.,17.)*i.z+f.xy+.5)/256.).rg;return mix(r.x,r.y,f.z);}
 float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 vec3 wpos(vec2 uv,float d){vec4 q=uInv*vec4(uv*2.-1.,d*2.-1.,1.);return q.xyz/q.w;}
 void main(){vec2 uv=vUv;float d=texture2D(tDepth,uv).x,dith=uSpin>0.?fract(52.9829189*fract(dot(gl_FragCoord.xy+uSpin*5.588238,vec2(.06711056,.00583715)))):h1(gl_FragCoord.xy+fract(uTime)*61.);vec4 A=vec4(0.,0.,0.,1.);vec3 P=wpos(uv,d);float dist=d>.99999?900.:length(P-uCam);
  if(uDust>0.&&uRay>.5){ // dust hanging in the air, lit only where the sun really reaches it
   vec3 rd=normalize(P-uCam);float far=min(dist,46.);float nd=uSpin>0.?14.:22.,st=far/nd;float t=st*fract(52.9829189*fract(dot(gl_FragCoord.xy+uSpin*5.588238,vec2(.06711056,.00583715))));float mu=dot(rd,uSunD);float ph=.55*(1.-.42)/pow(1.42-1.296*mu,1.5)+.22;vec3 acc=vec3(0.);float tr=1.;for(int i=0;i<22;i++){if(float(i)>=nd)break;vec3 q=uCam+rd*t;float g=exp(-max(q.y,0.)*.26)*smoothstep(31.,20.,length(q.xz));if(g>.01){vec3 w=vec3(uTime*.32,-uTime*.05,uTime*.14);float n=n3(q*.42+w)*.62+n3(q*1.25+w*1.7)*.38;float den=g*uDust*max(n*1.9-.55,0.)*.055;vec4 s4=uSM*vec4(q,1.);vec3 s=s4.xyz/s4.w;float lit=1.;if(s.x>0.&&s.x<1.&&s.y>0.&&s.y<1.&&s.z<1.)lit=step(s.z-.0012,upk(texture2D(uSh,s.xy)));acc+=tr*den*st*(uDustC*lit*ph+uDustA*.16);tr*=exp(-den*st);}t+=st;}A=vec4(acc,tr);}
  if(uSunS.z>0.&&uShaft>0.){vec2 dl=(uSunS.xy-uv)/18.;vec2 s=uv+dl*dith;float L=0.;for(int i=0;i<18;i++){if(s.x>=0.&&s.x<=1.&&s.y>=0.&&s.y<=1.)L+=step(.99999,texture2D(tDepth,s).x)*(1.-float(i)/26.);s+=dl;}L/=18.;float r=length((uSunS.xy-uv)*vec2(uRes.x/uRes.y,1.));A.rgb+=uShaftCol*L*uShaft*exp(-r*2.4)*uSunS.z;}
  gl_FragColor=A;}`});
/** The lens, for staged scenes only. Depth of field: a disc of samples where near things may spread over far ones but never the reverse. Motion blur: along each pixel's own path, half a frame long. */
const LENS=()=>new T.ShaderMaterial({depthTest:false,depthWrite:false,blending:T.NoBlending,uniforms:{t:{value:null as any},tD:{value:null as any},tV:{value:null as any},uC:{value:new T.Vector2()},uR:{value:new T.Vector2()},uF:{value:new T.Vector3()},uB:{value:0}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 v;uniform sampler2D t,tV;uniform highp sampler2D tD;uniform vec2 uC,uR;uniform vec3 uF;uniform float uB;
 float z(vec2 u){return uC.x*uC.y/(uC.y-texture2D(tD,u).x*(uC.y-uC.x));}
 float coc(float d){float a=uF.y/uF.z,c=a*abs(d-uF.x)/d*uF.y/max(uF.x-uF.y,1e-3);return min(c/.024*uR.y,24.);} /* blur disc across, in pixels: focal length, distance and f-number as on a real 24 mm tall frame */
 float ig(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
 void main(){vec3 c=texture2D(t,v).rgb;float j=ig(gl_FragCoord.xy);
  if(uF.x>0.){float d0=z(v),r0=coc(d0)*.5,mx=12.;vec3 s=c;float w=1.;for(int i=0;i<36;i++){float r=sqrt((float(i)+.5)/36.)*mx,a=float(i)*2.39996323+j*6.283;vec2 o=vec2(cos(a),sin(a))*r;vec2 q=v+o/uR;float d=z(q),rs=coc(d)*.5;if(d>d0)rs=min(rs,r0*1.6);float k=smoothstep(r-.6,r+.6,rs);vec3 e=min(texture2D(t,q).rgb,vec3(14.));s+=mix(s/w,e,k);w+=1.;}c=s/w;}
  if(uB>0.){vec2 m=texture2D(tV,v).xy*uB;float l=length(m*uR);if(l>1.){m*=min(1.,24./l);vec3 s=c;float w=1.;for(int i=0;i<10;i++){float k=(float(i)+j)/10.-.5;s+=texture2D(t,clamp(v+m*k,.001,.999)).rgb;w+=1.;}c=s/w;}}
  gl_FragColor=vec4(c,1.);}`});
let spinN=0;const U_spin=(v?:number)=>{SPIN.value=v===undefined?(spinN=spinN%64+1):v};
class Step extends Pass{constructor(public go:(r:T.WebGLRenderer,w:T.WebGLRenderTarget,rd:T.WebGLRenderTarget)=>void){super()}render(r:T.WebGLRenderer,w:T.WebGLRenderTarget,rd:T.WebGLRenderTarget){this.go(r,w,rd)}}
/** Rebuilds the full-size picture from a smaller one: edges are followed instead of blurred, then fine detail is brought back.
 *  Written after AMD's published FidelityFX Super Resolution 1 (MIT): edge-adaptive upsampling, then contrast-adaptive sharpening. */
const VQ='void main(){gl_Position=vec4(position.xy,0.,1.);}';
const EASU=new T.ShaderMaterial({depthTest:false,depthWrite:false,blending:T.NoBlending,uniforms:{t:{value:null as any},o:{value:new T.Vector2()}},vertexShader:VQ,fragmentShader:`uniform sampler2D t;uniform vec2 o;ivec2 mx;vec3 F(ivec2 p){return clamp(texelFetch(t,clamp(p,ivec2(0),mx),0).rgb,0.,1.);}float Y(vec3 c){return c.g+.5*(c.r+c.b);}
 void tap(inout vec3 a,inout float w,vec2 q,vec2 d,vec2 l,float lob,float cp,vec3 c){vec2 v=vec2(dot(q,d),dot(q,vec2(-d.y,d.x)))*l;float e=min(dot(v,v),cp),b=.4*e-1.,k=lob*e-1.;b*=b;k*=k;b=1.5625*b-.5625;b*=k;a+=c*b;w+=b;}
 void edge(inout vec2 d,inout float l,float w,float A,float B,float C,float D,float E){float dx=D-B,lx=max(abs(D-C),abs(C-B));d.x+=dx*w;lx=lx>0.?clamp(abs(dx)/lx,0.,1.):0.;l+=lx*lx*w;float dy=E-A,ly=max(abs(E-C),abs(C-A));d.y+=dy*w;ly=ly>0.?clamp(abs(dy)/ly,0.,1.):0.;l+=ly*ly*w;}
 void main(){ivec2 sz=textureSize(t,0);mx=sz-1;vec2 pp=gl_FragCoord.xy/o*vec2(sz)-.5,fp=floor(pp),f=pp-fp;ivec2 i=ivec2(fp);
  vec3 cf=F(i),cg=F(i+ivec2(1,0)),cj=F(i+ivec2(0,1)),ck=F(i+ivec2(1,1));{vec3 n4=min(min(cf,cg),min(cj,ck)),x4=max(max(cf,cg),max(cj,ck)),q=x4-n4;if(max(q.r,max(q.g,q.b))<.018){gl_FragColor=vec4(mix(mix(cf,cg,f.x),mix(cj,ck,f.x),f.y),1.);return;}}
  vec3 cb=F(i+ivec2(0,-1)),cc=F(i+ivec2(1,-1)),ce=F(i+ivec2(-1,0)),ch=F(i+ivec2(2,0)),ci=F(i+ivec2(-1,1)),cl=F(i+ivec2(2,1)),cn=F(i+ivec2(0,2)),co=F(i+ivec2(1,2));
  float b=Y(cb),c=Y(cc),e=Y(ce),ff=Y(cf),g=Y(cg),h=Y(ch),ii=Y(ci),j=Y(cj),k=Y(ck),l=Y(cl),n=Y(cn),oo=Y(co);vec2 d=vec2(0.);float len=0.;
  edge(d,len,(1.-f.x)*(1.-f.y),b,e,ff,g,j);edge(d,len,f.x*(1.-f.y),c,ff,g,h,k);edge(d,len,(1.-f.x)*f.y,ff,ii,j,k,n);edge(d,len,f.x*f.y,g,j,k,l,oo);
  float r=dot(d,d);bool z=r<1./32768.;d=z?vec2(1.,0.):d*inversesqrt(r);len*=.5;len*=len;float st=1./max(abs(d.x),abs(d.y));vec2 l2=vec2(1.+(st-1.)*len,1.-.5*len);float lob=.5-.29*len,cp=1./lob;
  vec3 mn=min(min(cf,cg),min(cj,ck)),mxx=max(max(cf,cg),max(cj,ck)),a=vec3(0.);float w=0.;
  tap(a,w,vec2(0,-1)-f,d,l2,lob,cp,cb);tap(a,w,vec2(1,-1)-f,d,l2,lob,cp,cc);tap(a,w,vec2(-1,1)-f,d,l2,lob,cp,ci);tap(a,w,vec2(0,1)-f,d,l2,lob,cp,cj);tap(a,w,-f,d,l2,lob,cp,cf);tap(a,w,vec2(-1,0)-f,d,l2,lob,cp,ce);tap(a,w,vec2(1,1)-f,d,l2,lob,cp,ck);tap(a,w,vec2(2,1)-f,d,l2,lob,cp,cl);tap(a,w,vec2(2,0)-f,d,l2,lob,cp,ch);tap(a,w,vec2(1,0)-f,d,l2,lob,cp,cg);tap(a,w,vec2(1,2)-f,d,l2,lob,cp,co);tap(a,w,vec2(0,2)-f,d,l2,lob,cp,cn);
  gl_FragColor=vec4(min(mxx,max(mn,a/w)),1.);}`});
const RCAS=new T.ShaderMaterial({depthTest:false,depthWrite:false,blending:T.NoBlending,uniforms:{t:{value:null as any},s:{value:.8}},vertexShader:VQ,fragmentShader:`uniform sampler2D t;uniform float s;void main(){ivec2 i=ivec2(gl_FragCoord.xy),m=textureSize(t,0)-1;vec3 b=texelFetch(t,max(i-ivec2(0,1),ivec2(0)),0).rgb,d=texelFetch(t,max(i-ivec2(1,0),ivec2(0)),0).rgb,e=texelFetch(t,min(i,m),0).rgb,f=texelFetch(t,min(i+ivec2(1,0),m),0).rgb,h=texelFetch(t,min(i+ivec2(0,1),m),0).rgb;
  vec3 mn=min(min(b,d),min(f,h)),mx=max(max(b,d),max(f,h));vec3 lo=min(mn,e)/(4.*mx+1e-4),hi=(1.-max(mx,e))/(4.*mn-4.0001);vec3 q=max(-lo,hi);float l=max(-.1875,min(max(q.r,max(q.g,q.b)),0.))*s;
  gl_FragColor=vec4(clamp((l*(b+d+h+f)+e)/(4.*l+1.),0.,1.),1.);}`});
/** Shadows of things that stand still are drawn once and kept; each frame starts from that copy and adds only what moves. */
export function keepShadows(r:T.WebGLRenderer,sun:T.DirectionalLight,still:()=>T.Object3D[]){const sm=r.shadowMap as any,go=sm.render.bind(sm),gl=r.getContext() as WebGL2RenderingContext;let kept:T.WebGLRenderTarget|null=null,sig='',good=false;const fb=(t:any)=>(r.properties.get(t) as any).__webglFramebuffer;
 const copy=(a:T.WebGLRenderTarget,b:T.WebGLRenderTarget)=>{const s=a.width;gl.bindFramebuffer(gl.READ_FRAMEBUFFER,fb(a));gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,fb(b));gl.disable(gl.SCISSOR_TEST);gl.blitFramebuffer(0,0,s,s,0,0,s,s,gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT,gl.NEAREST)};
 sm.render=(L:any[],scene:T.Scene,cam:any)=>{if(!sm.enabled||(!sm.autoUpdate&&!sm.needsUpdate)||!L.length)return;const S=still(),n=sun.shadow.mapSize.x;let k=n+'|'+sun.position.x+sun.position.y;for(const o of S as any[]){const e=o.matrixWorld.elements;k+=(o.visible?1:0)+','+(e[12]+e[13]*3+e[14]*7).toFixed(2)+','+(e[0]+e[5]).toFixed(2)+','+(o.count??0)+','+(o.userData.kept?0:o.instanceMatrix?.version??0)+','+(o._matricesTexture?.version??0)+','+(o.userData.vis??0)+';'}
  if(k!==sig){sig=k;good=false;sm.needsUpdate=true;go(L,scene,cam);return} // something in the arena is moving: draw it all, as usual
  const was=S.map(o=>o.castShadow);
  if(!good){const M:T.Object3D[]=[],st=new Set(S);scene.traverseVisible(o=>{if(o.castShadow&&!st.has(o)){M.push(o);o.castShadow=false}});sm.needsUpdate=true;go(L,scene,cam);for(const o of M)o.castShadow=true;const m=sun.shadow.map!;if(!kept||kept.width!==m.width){kept?.dispose();kept=new T.WebGLRenderTarget(m.width,m.height,{minFilter:T.NearestFilter,magFilter:T.NearestFilter});const o=r.getRenderTarget();r.setRenderTarget(kept);r.setRenderTarget(o)}copy(m,kept);(r as any).state.reset?.();good=true}
  S.forEach(o=>o.castShadow=false);const clear=r.clear;r.clear=()=>{const m=sun.shadow.map!;copy(kept!,m);gl.bindFramebuffer(gl.FRAMEBUFFER,fb(m))};sm.needsUpdate=true;try{go(L,scene,cam)}finally{r.clear=clear;S.forEach((o,i)=>o.castShadow=was[i])}}}
export class Post{
 /** temporal picture: High and Ultra */taa=new TemporalAA(4,4);vel=new VelocityPass(4,4);skin=new SkinScatter(4,4);skinRT=hdrTarget(4,4,T.NearestFilter);pre!:T.ShaderMaterial;lensM!:T.ShaderMaterial;sPre!:Step;sTaa!:Step;sLens!:Step;split=false;cut=true;depth:any=null;lens={focus:0,stop:5.6,blur:0};on={taa:true,skin:true};
 out=1;big=new T.WebGLRenderTarget(4,4,{depthBuffer:false,minFilter:T.NearestFilter,magFilter:T.NearestFilter});cw=0;ch=0;
 air!:T.ShaderMaterial;airRT=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,depthBuffer:false});
 sun:T.DirectionalLight|null=null;dust=.6;shocks:{p:T.Vector3;t:number;L:number;r:number;s:number}[]=[];comp:EffectComposer; fin:ShaderPass; ao:any; bloom:UnrealBloomPass; render:RenderPass; smaa:SMAAPass; rt:T.WebGLRenderTarget; q!:Quality;
 constructor(public r:T.WebGLRenderer,public scene:T.Scene,public cam:T.PerspectiveCamera){
  const dt=new T.DepthTexture(4,4);dt.type=T.UnsignedIntType;this.rt=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,depthTexture:dt,samples:0});
  this.comp=new EffectComposer(r,new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType}));this.render=new RenderPass(scene,cam);
  this.ao=new N8AOPass(scene,cam,4,4);const c=this.ao.configuration;c.aoRadius=VISUALS.ao.radius;c.distanceFalloff=1.2;c.intensity=VISUALS.ao.intensity;c.color=new T.Color(0x0a0705);c.gammaCorrection=false;c.halfRes=true;c.screenSpaceRadius=false;this.ao.setQualityMode('Medium');c.gammaCorrection=false;
  this.bloom=new UnrealBloomPass(new T.Vector2(4,4),VISUALS.bloom.strength,VISUALS.bloom.radius,VISUALS.bloom.threshold);this.fin=new ShaderPass(FINAL as any);this.air=AIR(this.fin.uniforms);this.lensM=LENS();this.airRT.texture.minFilter=this.airRT.texture.magFilter=T.NearestFilter;{const f=this.fin as any,go=f.render.bind(f);f.render=(ren:any,w:any,rd:any,...a:any[])=>{const u=this.fin.uniforms,on=u.uDbg.value<.5&&(u.uDust.value>0&&u.uRay.value>.5||u.uSunS.value.z>0&&u.uShaft.value>0);u.uPart.value=this.split?2:0;if(!this.split){u.uAir.value=on?1:0;if(on){u.tAir.value=null;full(ren,this.air,this.airRT);u.tAir.value=this.airRT.texture}}go(ren,w,rd,...a)}
  const airOn=()=>{const u=this.fin.uniforms;return u.uDbg.value<.5&&(u.uDust.value>0&&u.uRay.value>.5||u.uSunS.value.z>0&&u.uShaft.value>0)};this.pre=new T.ShaderMaterial({uniforms:{...this.fin.uniforms,uPart:{value:1},tDiffuse:{value:null}},vertexShader:(FINAL as any).vertexShader,fragmentShader:(FINAL as any).fragmentShader,depthTest:false,depthWrite:false,blending:T.NoBlending});
  this.sPre=new Step((ren,w,rd)=>{const u=this.fin.uniforms,on=airOn();u.uAir.value=on?1:0;if(on){u.tAir.value=null;full(ren,this.air,this.airRT);u.tAir.value=this.airRT.texture}this.pre.uniforms.tDiffuse.value=rd.texture;full(ren,this.pre,w)});
  this.sTaa=new Step((ren,w,rd)=>{if(this.cut){this.taa.reset=true;this.cut=false}const o=this.taa.resolve(ren,rd.texture,this.vel.target.texture,this.depth);copy(ren,o.texture,w)});
  this.sLens=new Step((ren,w,rd)=>{const m=this.lensM.uniforms,L=this.lens;m.t.value=rd.texture;m.tD.value=this.depth;m.tV.value=this.vel.target.texture;m.uC.value.set(this.cam.near,this.cam.far);m.uR.value.set(w.width,w.height);m.uF.value.set(L.focus,.012/Math.tan(this.cam.fov*Math.PI/360),L.stop);m.uB.value=L.blur*.5;full(ren,this.lensM,w)})}const tr=this.ao.renderTransparency.bind(this.ao);this.ao.renderTransparency=(ren:T.WebGLRenderer)=>{const s=ren.shadowMap.autoUpdate;ren.shadowMap.autoUpdate=false;tr(ren);ren.shadowMap.autoUpdate=s};this.smaa=new SMAAPass();}
 set(q:Quality){this.q=q;const c=this.comp;c.passes.length=0;if(q.ao)c.addPass(this.ao);else c.addPass(this.render);this.split=q.ao&&q.smaa&&this.on.taa;(this.ao as any).configuration.autoRenderBeauty=!this.split;if(this.split){c.addPass(this.sPre);c.addPass(this.sTaa);c.addPass(this.sLens)}if(q.bloom)c.addPass(this.bloom);c.addPass(this.fin);if(q.smaa&&!this.split)c.addPass(this.smaa);U_spin(this.split?undefined:0);U.kMip.value=this.split?-.4:0;this.cut=true;this.fin.uniforms.uRay.value=Math.min(1,q.ray)}
 /** out = canvas pixels per point, pr = how finely the scene itself is drawn. Only a change of window size touches the canvas. */
 size(w:number,h:number,pr:number,out=pr){if(w!==this.cw||h!==this.ch||out!==this.out){this.cw=w;this.ch=h;this.out=out;this.r.setPixelRatio(out);this.r.setSize(w,h,false);this.big.setSize(Math.floor(w*out),Math.floor(h*out))}this.comp.setPixelRatio(pr);this.comp.setSize(w,h);this.comp.renderToScreen=false;const W=Math.max(1,Math.floor(w*pr)),H=Math.max(1,Math.floor(h*pr));this.rt.setSize(W,H);this.fin.uniforms.uRes.value.set(W,H);this.airRT.setSize(Math.ceil(W/2),Math.ceil(H/2));this.taa.setSize(W,H);this.vel.setSize(W,H);this.skin.setSize(W,H);this.skinRT.setSize(W,H);this.cut=true}
 /** the finished picture, brought up to the screen's own pixels */
 show(){const r=this.r,t=this.comp.readBuffer.texture;EASU.uniforms.t.value=t;EASU.uniforms.o.value.set(this.big.width,this.big.height);full(r,EASU,this.big);RCAS.uniforms.t.value=this.big.texture;full(r,RCAS,null)}
 /** the lens and the skin step are not used in every picture, so their shaders are built while loading */
 warm(){const t=hdrTarget(4,4),r=this.r;full(r,this.lensM,t);full(r,(this.skin as any).mat,t);t.dispose()}
 draw(dt:number,depthOnly?:T.Material){const u=this.fin.uniforms,cam=this.cam;cam.updateMatrixWorld();const sp=this.split&&u.uDbg.value<.5;
  if(sp){ /* the picture is drawn a fraction of a pixel aside each time; the resolve puts the pieces together */const r=this.r,ao=this.ao;this.taa.jitter(cam);const b=ao.beautyRenderTarget;this.depth=b.depthTexture;r.setRenderTarget(b);r.render(this.scene,cam);this.vel.render(r,cam,this.taa.cleanProjection,this.taa.jitterUv,b.depthTexture);if(this.on.skin&&this.vel.close){this.skin.render(r,b,b.depthTexture,cam,this.skinRT,this.vel.target.texture);const ac=r.autoClear;r.autoClear=false;copy(r,this.skinRT.texture,b);r.autoClear=ac}if(ao.configuration.transparencyAware)ao.renderTransparency(r);U_spin()}
  else if(this.split){const r=this.r,b=this.ao.beautyRenderTarget;r.setRenderTarget(b);r.render(this.scene,cam);this.depth=b.depthTexture;this.cut=true}
 
  let depth:any;if(this.q.ao)depth=this.ao.beautyRenderTarget?.depthTexture;
  if(!this.q.ao){ // draw straight into a target that owns a depth texture, then copy through
   const r=this.r;r.setRenderTarget(this.rt);r.render(this.scene,cam);depth=this.rt.depthTexture;(this.render as any).render=(ren:any,_w:any,read:any)=>{copy(ren,this.rt.texture,read)}}
  u.tDepth.value=depth;{const L=this.sun?.shadow;u.uSh.value=L?.map?.texture??null;if(L)u.uSM.value.copy(L.matrix);u.uDust.value=L?.map?this.dust:0}u.uVP.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);u.uInv.value.copy(u.uVP.value).invert();u.uCam.value.copy(cam.position);u.uNF.value.set(cam.near,cam.far);for(let i=0;i<4;i++){const v=u.uShk.value[i] as T.Vector4,s=this.shocks[i];v.w=0;if(!s)continue;const q=s.p.clone().applyMatrix4(cam.matrixWorldInverse);if(q.z>-.6)continue;const n=s.p.clone().project(cam),k=s.t/s.L,sc=1/(-q.z*2*Math.tan(cam.fov*Math.PI/360));v.set(n.x*.5+.5,n.y*.5+.5,s.r*(1-Math.pow(1-k,2.4))*sc,.030*s.s*(1-k)*(1-k)*Math.min(1,sc*7))}const s=U.uSun.value.clone().multiplyScalar(900).add(cam.position).project(cam);const f=new T.Vector3();cam.getWorldDirection(f);const k=f.dot(U.uSun.value);u.uSunS.value.set(s.x*.5+.5,s.y*.5+.5,k>0?Math.min(1,k*1.6):0);this.sPre.enabled=this.sTaa.enabled=sp;this.sLens.enabled=sp&&(this.lens.focus>0||this.lens.blur>0);if(this.split&&!sp)u.uAir.value=0;this.comp.render(dt);if(sp){this.taa.unjitter(cam);this.vel.endFrame()}this.show()}
}
const cq=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:{t:{value:null}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 v;uniform sampler2D t;void main(){gl_FragColor=texture2D(t,v);}',depthTest:false,depthWrite:false}));cq.frustumCulled=false;const cs=new T.Scene();cs.add(cq);const cc=new T.OrthographicCamera(-1,1,1,-1,0,1);
function copy(r:T.WebGLRenderer,t:T.Texture,to:any){(cq.material as T.ShaderMaterial).uniforms.t.value=t;r.setRenderTarget(to);r.render(cs,cc)}
const fq=new T.Mesh(new T.PlaneGeometry(2,2));fq.frustumCulled=false;const fs=new T.Scene();fs.add(fq);
function full(r:T.WebGLRenderer,m:T.Material,to:T.WebGLRenderTarget|null){const o=r.getRenderTarget(),s=r.shadowMap.autoUpdate;r.shadowMap.autoUpdate=false;fq.material=m;r.setRenderTarget(to);r.render(fs,cc);r.setRenderTarget(o);r.shadowMap.autoUpdate=s}
/** planar water: mirrored camera render, two scrolling normal layers, depth tint, shore foam */
import {sea} from './ocean';
/** the two patches of sea: 90 m of swell and 17 m of chop */
const SEA={a:{value:null as any},b:{value:null as any},on:{value:1}};
export class Water{
 mesh:T.Mesh;rt=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType});cam=new T.PerspectiveCamera();mat:T.ShaderMaterial;hidden:T.Object3D[]=[];k=.5;mtx=new T.Matrix4();y=-9;
 constructor(hFar:T.Texture,hIsle:T.Texture){
  SEA.a.value??=sea(128,90,12.8,7,60000,4,60,.62,3);SEA.b.value??=sea(64,17,6.4,5,20000,1,9,.13,9);SEA.on.value=FX15.ocean?1:0;
  this.mat=new T.ShaderMaterial({uniforms:{...U,tSa:SEA.a,tSb:SEA.b,uSea:SEA.on,tR:{value:this.rt.texture},uM:{value:this.mtx},hF:{value:hFar},hI:{value:hIsle},uDeep:{value:new T.Color(.01,.05,.07)},uShal:{value:new T.Color(.06,.22,.22)},uRefl:{value:1},uSky:{value:new T.Color(.4,.5,.6)},uChop:{value:1}},vertexShader:`varying vec3 vWP;varying vec4 vR;uniform mat4 uM;uniform float uTime,uChop,uSea;uniform highp sampler3D tSa;void main(){vec4 w=modelMatrix*vec4(position,1.);float r=length(w.xz);float a=smoothstep(420.,30.,r)*uChop;if(uSea>.5)w.y+=a*1.25*textureLod(tSa,vec3(w.xz/90.,uTime/12.8),0.).x;else w.y+=a*(.16*sin(w.x*.22+uTime*1.1)+.12*sin(w.z*.31-uTime*1.3+w.x*.09)+.07*sin((w.x+w.z)*.57+uTime*1.9));vWP=w.xyz;vR=uM*w;gl_Position=projectionMatrix*viewMatrix*w;}`,
   fragmentShader:`varying vec3 vWP;varying vec4 vR;uniform sampler2D tR,hF,hI;uniform vec3 uDeep,uShal,uSunCol,uSky;uniform float uTime,uRefl,uChop,uWet,uSea;uniform highp sampler3D tSa,tSb;${NOISE}${FOGFN}
   float hgt(vec2 p){float n=vn(p*.9+uTime*.35)*.5+vn(p*1.9-uTime*.5)*.28+vn(p*.33+vec2(uTime*.22,-uTime*.12))*.9+vn(p*4.6+uTime*.9)*.12;return n;}
   void main(){vec3 d=cameraPosition-vWP;float l=length(d);vec3 v=d/l;vec2 p=vWP.xz;float e=.12+l*.004;float h0=hgt(p);float amp=uChop*.42/(1.+l*.012);float pin=0.;vec3 n;if(uSea>.5){vec4 A=texture(tSa,vec3(p/90.,uTime/12.8)),B=texture(tSb,vec3(mat2(.8,.6,-.6,.8)*p/17.,uTime/6.4));vec2 b2=mat2(.8,-.6,.6,.8)*B.yz;float fb=1./(1.+l*.010),fa=1./(1.+l*.0016);vec2 fine=vec2(hgt(p+vec2(e,0.))-h0,hgt(p+vec2(0.,e))-h0)/e*.10/(1.+l*.03);pin=(A.w*1.1+B.w*.9*fb)*uChop;n=normalize(vec3(-(A.y*2.0*fa+b2.x*2.1*fb+fine.x)*uChop,1.,-(A.z*2.0*fa+b2.y*2.1*fb+fine.y)*uChop));}else n=normalize(vec3(-(hgt(p+vec2(e,0.))-h0)/e*amp,1.,-(hgt(p+vec2(0.,e))-h0)/e*amp));
    float r=length(p);float bed=r<60.?texture2D(hI,p/128.+.5).r:texture2D(hF,p/1400.+.5).r;float dep=max(-9.-bed,0.);
    float F=.02+.98*pow(1.-max(dot(n,v),0.),5.);vec2 uv=vR.xy/vR.w+n.xz*.09;vec3 re=mix(uSky,texture2D(tR,clamp(uv,.002,.998)).rgb,uRefl);
    vec3 body=mix(uShal,uDeep,1.-exp(-dep*.22));body*=.35+.65*max(uSun.y,.12)*(uSunCol.r+uSunCol.g+uSunCol.b)*.33;vec3 c=mix(body,re,clamp(F,0.,.92));
    vec3 hv=normalize(v+uSun);float gl=uSea>.5?mix(420.,110.,smoothstep(20.,300.,l)):420.;float sp=pow(max(dot(n,hv),0.),gl)*mix(5.,1.9,smoothstep(420.,110.,gl));/* far off, a pixel holds many small waves: a wider, dimmer glint */c+=uSunCol*sp;c+=body*pow(max(dot(-v,uSun),0.),3.)*.5;
    float fo=smoothstep(1.7,.0,dep)*(.45+.55*sin(dep*4.5-uTime*1.5))*smoothstep(.35,.75,fbm(p*1.3+uTime*.15));fo+=uSea>.5?smoothstep(.17,.42,pin)*(.25+.75*smoothstep(.3,.7,vn(p*2.3+uTime*.2)))*.60*smoothstep(260.,40.,l):smoothstep(.80,1.05,h0*.72)*.35*uChop*smoothstep(160.,20.,l);c=mix(c,vec3(.75,.80,.80)*(.25+.5*(uSunCol.r+uSunCol.g+uSunCol.b)*.33*(.3+uSun.y)),clamp(fo,0.,.8));
    gl_FragColor=vec4(heightFog(c,vWP),1.);}`});
  const g=new T.RingGeometry(20,1700,160,70);const pos=g.attributes.position;for(let i=0;i<pos.count;i++){const x=pos.getX(i),y=pos.getY(i),r=Math.hypot(x,y),k=(r-20)/1680,q=(20+1680*Math.pow(Math.max(0,k),2.6))/r;pos.setXYZ(i,x*q,0,-y*q)}this.mesh=new T.Mesh(g,this.mat);this.mesh.position.y=this.y;this.mesh.frustumCulled=false}
 update(r:T.WebGLRenderer,scene:T.Scene,cam:T.PerspectiveCamera,w:number,h:number){this.mat.uniforms.uRefl.value=this.k>0?1:0;if(this.k<=0)return;const vis=this.mesh.visible;this.mesh.visible=false;mirror(r,scene,cam,this.cam,this.rt,this.mtx,this.y,this.hidden,Math.floor(w*this.k),Math.floor(h*this.k));this.mesh.visible=vis}
}
/** render the scene as seen in a horizontal mirror at height y; mtx turns world positions into lookups */
export function mirror(r:T.WebGLRenderer,scene:T.Scene,cam:T.PerspectiveCamera,c:T.PerspectiveCamera,rt:T.WebGLRenderTarget,mtx:T.Matrix4,y:number,hidden:T.Object3D[],W:number,H:number){W=Math.max(64,W);H=Math.max(64,H);if(rt.width!==W||rt.height!==H)rt.setSize(W,H);
  c.copy(cam as any,false);c.position.set(cam.position.x,2*y-cam.position.y,cam.position.z);const f=new T.Vector3();cam.getWorldDirection(f);f.y*=-1;const u=new T.Vector3(0,1,0).applyQuaternion(cam.quaternion);c.up.set(u.x,-u.y,u.z);c.lookAt(c.position.clone().add(f));
  c.updateMatrixWorld();c.projectionMatrix.copy(cam.projectionMatrix);const pl=new T.Plane(new T.Vector3(0,1,0),-(y-.05)).applyMatrix4(c.matrixWorldInverse),q=new T.Vector4(),cp=new T.Vector4(pl.normal.x,pl.normal.y,pl.normal.z,pl.constant),pm=c.projectionMatrix;q.x=(Math.sign(cp.x)+pm.elements[8])/pm.elements[0];q.y=(Math.sign(cp.y)+pm.elements[9])/pm.elements[5];q.z=-1;q.w=(1+pm.elements[10])/pm.elements[14];cp.multiplyScalar(2/cp.dot(q));
  mtx.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1).multiply(pm).multiply(c.matrixWorldInverse);
  pm.elements[2]=cp.x;pm.elements[6]=cp.y;pm.elements[10]=cp.z+1;pm.elements[14]=cp.w;c.projectionMatrixInverse.copy(pm).invert();
  const vis=hidden.map(o=>o.visible);hidden.forEach(o=>o.visible=false);const sa=r.shadowMap.autoUpdate;r.shadowMap.autoUpdate=false;const old=r.getRenderTarget();const bias=U.kMip.value;U.kMip.value=0;/* a small picture gains nothing from finer texture levels */r.setRenderTarget(rt);r.clear();r.render(scene,c);r.setRenderTarget(old);U.kMip.value=bias;r.shadowMap.autoUpdate=sa;hidden.forEach((o,i)=>o.visible=vis[i])}
export const loadTex=(url:string,srgb=false,rep=true,scale=1):Promise<T.Texture>=>new Promise((ok,no)=>{const im=new Image();im.onload=()=>{let src:any=im;if(scale<1){const c=document.createElement('canvas');c.width=im.width*scale;c.height=im.height*scale;c.getContext('2d')!.drawImage(im,0,0,c.width,c.height);src=c}const t=new T.Texture(src);if(srgb)t.colorSpace=T.SRGBColorSpace;if(rep)t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.needsUpdate=true;ok(t)};im.onerror=()=>no(new Error('image '+url));im.src=url});
