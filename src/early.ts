// Runs before anything else. Does nothing in the normal game; with ?capture it fixes the random seed and counts graphics memory.
export const CAPTURE=new URLSearchParams(location.search).has('capture');
let s=1;export const reseed=(n:number)=>{s=n>>>0||1};
export interface Mem{t:Map<WebGLTexture,{w:number;h:number;f:string;bytes:number}>;b:Map<WebGLBuffer,number>;rb:Map<WebGLRenderbuffer,number>}
export const MEM:Mem={t:new Map(),b:new Map(),rb:new Map()};
if(CAPTURE){
 reseed(+(new URLSearchParams(location.search).get('seed')??7));
 Math.random=()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}; // mulberry32
 const P=WebGL2RenderingContext.prototype as any,G=WebGL2RenderingContext;
 const BPP:Record<number,[string,number]>={[G.RGBA8]:['RGBA8',4],[G.SRGB8_ALPHA8]:['sRGB8A8',4],[G.RGBA16F]:['RGBA16F',8],[G.RGBA32F]:['RGBA32F',16],[G.R8]:['R8',1],[G.RG8]:['RG8',2],[G.R16F]:['R16F',2],[G.RG16F]:['RG16F',4],[G.R32F]:['R32F',4],[G.R32UI]:['R32UI',4],[G.R11F_G11F_B10F]:['R11G11B10F',4],[G.DEPTH_COMPONENT16]:['D16',2],[G.DEPTH_COMPONENT24]:['D24',4],[G.DEPTH_COMPONENT32F]:['D32F',4],[G.DEPTH24_STENCIL8]:['D24S8',4]};
 const cur=(gl:any,target:number)=>gl.getParameter(target===G.TEXTURE_3D?G.TEXTURE_BINDING_3D:target===G.TEXTURE_2D_ARRAY?G.TEXTURE_BINDING_2D_ARRAY:target===G.TEXTURE_2D?G.TEXTURE_BINDING_2D:G.TEXTURE_BINDING_CUBE_MAP);
 const put=(gl:any,target:number,lv:number,f:number,w:number,h:number,d=1)=>{const t=cur(gl,target);if(!t)return;const[n,b]=BPP[f]??['0x'+f.toString(16),4];let bytes=0;const cube=target===G.TEXTURE_CUBE_MAP?6:1;for(let i=0;i<lv;i++)bytes+=Math.max(1,w>>i)*Math.max(1,h>>i)*(target===G.TEXTURE_3D?Math.max(1,d>>i):d)*b*cube;MEM.t.set(t,{w,h,f:n,bytes})};
 const w2=P.texStorage2D;P.texStorage2D=function(t:number,l:number,f:number,w:number,h:number){put(this,t,l,f,w,h);return w2.apply(this,arguments)};
 const w3=P.texStorage3D;P.texStorage3D=function(t:number,l:number,f:number,w:number,h:number,d:number){put(this,t,l,f,w,h,d);return w3.apply(this,arguments)};
 const i2=P.texImage2D;P.texImage2D=function(...a:any[]){if(a.length>=9&&a[1]===0&&a[0]===G.TEXTURE_2D)put(this,a[0],1,a[2],a[3],a[4]);return i2.apply(this,a)};
 const dt=P.deleteTexture;P.deleteTexture=function(t:any){MEM.t.delete(t);return dt.call(this,t)};
 const bb=(gl:any,t:number)=>t===G.ELEMENT_ARRAY_BUFFER?gl.getParameter(G.ELEMENT_ARRAY_BUFFER_BINDING):t===G.ARRAY_BUFFER?gl.getParameter(G.ARRAY_BUFFER_BINDING):null;
 const bd=P.bufferData;P.bufferData=function(t:number,d:any){const b=bb(this,t);if(b)MEM.b.set(b,typeof d==='number'?d:d?.byteLength??0);return bd.apply(this,arguments)};
 const db=P.deleteBuffer;P.deleteBuffer=function(b:any){MEM.b.delete(b);return db.call(this,b)};
 const rs=P.renderbufferStorageMultisample;P.renderbufferStorageMultisample=function(t:number,n:number,f:number,w:number,h:number){const r=this.getParameter(G.RENDERBUFFER_BINDING);if(r)MEM.rb.set(r,Math.max(1,n)*w*h*(BPP[f]?.[1]??4));return rs.apply(this,arguments)};
 const r1=P.renderbufferStorage;P.renderbufferStorage=function(t:number,f:number,w:number,h:number){const r=this.getParameter(G.RENDERBUFFER_BINDING);if(r)MEM.rb.set(r,w*h*(BPP[f]?.[1]??4));return r1.apply(this,arguments)};
 const dr=P.deleteRenderbuffer;P.deleteRenderbuffer=function(r:any){MEM.rb.delete(r);return dr.call(this,r)};
}
