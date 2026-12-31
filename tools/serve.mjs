// node tools/serve.mjs [folder] [port] : small static server for playing locally
import http from 'http';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const T={'.html':'text/html','.js':'text/javascript','.css':'text/css','.glb':'model/gltf-binary','.json':'application/json','.webp':'image/webp','.png':'image/png','.bin':'application/octet-stream'};
export function serve(dir,port){return new Promise(ok=>{const s=http.createServer((q,r)=>{const p=path.join(dir,decodeURIComponent(q.url.split('?')[0]).replace(/\.\./g,''));const f=p.endsWith('/')?p+'index.html':p;fs.readFile(f,(e,b)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':T[path.extname(f)]??'application/octet-stream'});r.end(b)})}).listen(port,()=>ok(s))})}
if(process.argv[1]===fileURLToPath(import.meta.url)){const d=process.argv[2]??'dist',p=+(process.argv[3]??8080);await serve(path.resolve(d),p);console.log(`Wrath of the Gods at http://localhost:${p}/`)}
