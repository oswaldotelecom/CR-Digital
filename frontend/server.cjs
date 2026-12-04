// Serve the production bundle and forward the existing read-only API routes.
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, 'dist/cr-digital/browser');
const target = new URL(process.env.API_TARGET || 'http://localhost:3300');
const types = {'.html':'text/html; charset=utf-8','.js':'application/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.ico':'image/x-icon'};
const server = http.createServer((req,res)=>{
 if(req.method !== 'GET' && req.method !== 'HEAD'){res.writeHead(405).end();return;}
 const url = new URL(req.url,'http://localhost');
 if(url.pathname === '/health' || url.pathname.startsWith('/api/')){
  const upstream = http.request(new URL(url.pathname+url.search,target),{method:req.method},r=>{res.writeHead(r.statusCode,{'content-type':r.headers['content-type']||'application/json'});r.pipe(res)});
  upstream.setTimeout(30000,()=>upstream.destroy());upstream.on('error',()=>{if(!res.headersSent)res.writeHead(502,{'content-type':'application/json'});res.end(JSON.stringify({erro:'API indisponível'}))});upstream.end();return;
 }
 const file=path.resolve(root,'.'+url.pathname);
 if(file!==root&&!file.startsWith(root+path.sep)){res.writeHead(404).end();return;}
 const resolved=fs.existsSync(file)&&fs.statSync(file).isFile()?file:path.join(root,'index.html');
 res.writeHead(200,{'content-type':types[path.extname(resolved)]||'application/octet-stream','cache-control':resolved.endsWith('index.html')||resolved.endsWith('config.js')?'no-cache':'public, max-age=3600'});
 if(req.method==='HEAD')res.end();else fs.createReadStream(resolved).pipe(res);
});
server.listen(Number(process.env.PORT||4200),'0.0.0.0');
