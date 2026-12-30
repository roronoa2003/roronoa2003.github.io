import {build} from 'esbuild';import fs from 'fs';const DL=JSON.parse(fs.readFileSync('/home/claude/dl/manifest.json'));
await build({entryPoints:['src/site.js'],bundle:true,minify:true,format:'esm',outfile:'pub/site.js',define:{__DL__:JSON.stringify(DL)},legalComments:'none',alias:{'three/addons':'three/examples/jsm'}});console.log((fs.statSync('pub/site.js').size/1e3|0)+' KB');
