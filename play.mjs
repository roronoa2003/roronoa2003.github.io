// Plays the game with nothing to install but Node: node play.mjs
import http from 'http';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const root=path.dirname(fileURLToPath(import.meta.url)),dirs=['built','public'].map(d=>path.join(root,d));
const T={'.html':'text/html','.js':'text/javascript','.css':'text/css','.glb':'model/gltf-binary','.json':'application/json','.webp':'image/webp','.png':'image/png'};
if(!fs.existsSync(dirs[0])){console.log('No built/ folder here. Run: npm install, then npm run dev');process.exit(1)}
const start=port=>http.createServer((q,r)=>{let u;try{u=decodeURIComponent(q.url.split('?')[0])}catch{r.writeHead(400);return r.end()}if(u.endsWith('/'))u+='index.html';
 const f=dirs.map(d=>path.join(d,path.normalize(u))).find((x,i)=>x.startsWith(dirs[i]+path.sep)&&fs.existsSync(x)&&fs.statSync(x).isFile());if(!f){r.writeHead(404);return r.end()}
 r.writeHead(200,{'content-type':T[path.extname(f)]??'application/octet-stream'});fs.createReadStream(f).pipe(r)}).on('error',e=>e.code==='EADDRINUSE'&&port<8100?start(port+1):console.log(String(e))).listen(port,'127.0.0.1',()=>console.log(`Open http://localhost:${port}/ in Chrome or Edge. Press Ctrl+C here to stop.`));
start(8080);
