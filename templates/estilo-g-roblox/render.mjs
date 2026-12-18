import {chromium} from '/home/antigravity/video-studio/node_modules/playwright/index.mjs';
import http from 'http';import fs from 'fs';import path from 'path';import {spawn} from 'child_process';
const T=process.argv[2];const DUR=+(process.argv[3]||28.4);const only=process.argv[4]?process.argv[4].split(',').map(Number):null;const FPS=24;
const root='/home/antigravity/estilo-fg/g',three='/home/antigravity/video-studio/node_modules/three';
const srv=http.createServer((q,s)=>{let p=q.url.split('?')[0];let f=p.startsWith('/three/')?path.join(three,p.slice(7)):path.join(root,p==='/'?'scene.html':p);
 fs.readFile(f,(e,d)=>{if(e){s.writeHead(404);s.end();return}s.writeHead(200,{'Content-Type':f.endsWith('.js')?'text/javascript':'text/html'});s.end(d)})}).listen(8799);
const b=await chromium.launch({args:['--use-gl=swiftshader','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const pg=await b.newPage({viewport:{width:720,height:1280}});pg.on('console',m=>console.log('[b]',m.text()));pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.goto('http://localhost:8799/');await pg.waitForFunction('window.render',null,{timeout:60000});
if(only){for(const t of only){await pg.evaluate(t=>window.render(t),t);await pg.screenshot({path:`/home/antigravity/estilo-fg/qc/g_t${t}.png`});console.log('shot',t)}await b.close();srv.close();process.exit(0)}
const ff=spawn('ffmpeg',['-y','-f','image2pipe','-framerate',String(FPS),'-i','-','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',T],{stdio:['pipe','inherit','inherit']});
const n=Math.round(DUR*FPS);for(let i=0;i<n;i++){await pg.evaluate(t=>window.render(t),i/FPS);const buf=await pg.screenshot({type:'jpeg',quality:92});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(i%48==0)console.log('f',i,'/',n)}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();srv.close();
