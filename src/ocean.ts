// The sea as a wind-driven spectrum (JONSWAP) instead of a few sine waves: two square patches of water, each a loop of
// 64 pictures worked out once while loading. x = height, y and z = slope, w = how tightly the crest is pinched (foam).
import * as T from 'three';
const rng_=(s:number)=>()=>{s=(s+0x6D2B79F5)|0;let t=Math.imul(s^(s>>>15),1|s);t=(t+Math.imul(t^(t>>>7),61|t))^t;return((t^(t>>>14))>>>0)/4294967296};
const FR=64;
function fft(re:Float64Array,im:Float64Array,n:number,o:number,s:number,cs:Float64Array,sn:Float64Array){for(let i=1,j=0;i<n;i++){let b=n>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){const a=o+i*s,c=o+j*s;let t=re[a];re[a]=re[c];re[c]=t;t=im[a];im[a]=im[c];im[c]=t}}
 for(let l=2;l<=n;l<<=1){const h=l>>1,q=n/l;for(let i=0;i<n;i+=l)for(let k=0;k<h;k++){const a=o+(i+k)*s,b=o+(i+k+h)*s,c=cs[k*q],d=sn[k*q],x=re[b]*c-im[b]*d,y=re[b]*d+im[b]*c;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}}
export function sea(n:number,size:number,loop:number,wind:number,fetch:number,lo:number,hi:number,hs:number,seed:number){const G=9.81,R=rng_(seed),gs=()=>Math.sqrt(-2*Math.log(R()+1e-12))*Math.cos(6.28318*R()),N=n*n;const ar=new Float64Array(N),ai=new Float64Array(N),br=new Float64Array(N),bi=new Float64Array(N),W=new Float64Array(N),K=new Float64Array(N),KX=new Float64Array(N),KZ=new Float64Array(N);
 const wp=22*Math.pow(G*G/(wind*fetch),1/3),al=.076*Math.pow(wind*wind/(fetch*G),.22),w0=2*Math.PI/loop,dk=2*Math.PI/size;let e=0;
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const q=j*n+i,kx=(i<n/2?i:i-n)*dk,kz=(j<n/2?j:j-n)*dk,k=Math.hypot(kx,kz);K[q]=k;KX[q]=kx;KZ[q]=kz;if(!k||k<2*Math.PI/hi||k>2*Math.PI/lo)continue;const w=Math.sqrt(G*k);W[q]=Math.max(1,Math.round(w/w0))*w0;const sg=w<=wp?.07:.09,r=Math.exp(-((w-wp)**2)/(2*sg*sg*wp*wp)),S=al*G*G/w**5*Math.exp(-1.25*(wp/w)**4)*Math.pow(3.3,r);
  /* spread around the wind, which blows toward (.92,.39) */const c=(kx*.92+kz*.39)/k,D=(c>0?Math.pow(c,3)*.9:0)+.06,a=Math.sqrt(S*D*(.5*G/w)/k*dk*dk);ar[q]=gs()*a;ai[q]=gs()*a;e+=ar[q]**2+ai[q]**2}
 const f=hs/4/Math.sqrt(e*1.0),cs=new Float64Array(n/2),sn=new Float64Array(n/2);for(let i=0;i<n/2;i++){cs[i]=Math.cos(2*Math.PI*i/n);sn[i]=Math.sin(2*Math.PI*i/n)}for(let q=0;q<N;q++){ar[q]*=f;ai[q]*=f}
 const out=new Uint16Array(N*FR*4),H=T.DataUtils.toHalfFloat,re=new Float64Array(N),im=new Float64Array(N);void br;void bi;const sr=new Float64Array(N),si=new Float64Array(N);let cv=0;
 for(let t=0;t<FR;t++){const tt=t/FR*loop;re.fill(0);im.fill(0);sr.fill(0);si.fill(0);
  /* each wave travels one way only: real part taken after the transform would lose the second field, so both halves of the spectrum are filled as mirror images */
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){const q=j*n+i;if(!W[q])continue;const m=((n-j)%n)*n+(n-i)%n,c=Math.cos(W[q]*tt),s=Math.sin(W[q]*tt),hr=(ar[q]*c+ai[q]*s)*.7071,hi_=(ai[q]*c-ar[q]*s)*.7071;
   const put=(o:number,r:number,y:number,kx:number,kz:number,k:number)=>{/* h + i*slopeX */re[o]+=r-(kx*r);im[o]+=y-(kx*y);/* slopeZ + i*pinch */sr[o]+=-kz*y-k*y;si[o]+=kz*r+k*r};put(q,hr,hi_,KX[q],KZ[q],K[q]);put(m,hr,-hi_,-KX[q],-KZ[q],K[q])}
  for(const[a,b]of[[re,im],[sr,si]]){for(let j=0;j<n;j++)fft(a,b,n,j*n,1,cs,sn);for(let i=0;i<n;i++)fft(a,b,n,i,n,cs,sn)}
  for(let q=0;q<N;q++){const o=(t*N+q)*4;out[o]=H(re[q]);out[o+1]=H(im[q]);out[o+2]=H(sr[q]);out[o+3]=H(si[q]);cv+=im[q]**2+sr[q]**2}}
 const x=new T.Data3DTexture(out,n,n,FR);x.format=T.RGBAFormat;x.type=T.HalfFloatType;x.wrapS=x.wrapT=x.wrapR=T.RepeatWrapping;x.magFilter=T.LinearFilter;x.minFilter=T.LinearMipmapLinearFilter;x.generateMipmaps=true;x.needsUpdate=true;(x as any).slope=Math.sqrt(cv/(N*FR));return x}
