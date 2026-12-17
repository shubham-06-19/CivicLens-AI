// Isolated, unauthenticated browser smoke test. Requires local Chrome and Node 24+.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,rm,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath,URL} from 'node:url';
import process from 'node:process';
import {Buffer} from 'node:buffer';
import {setTimeout} from 'node:timers';
const {fetch,WebSocket,console}=globalThis;
import assert from 'node:assert/strict';

const root=fileURLToPath(new URL('../',import.meta.url));
const profile=await mkdtemp(join(tmpdir(),'civiclens-shell-'));
const vite=spawn(join(root,'node_modules/.bin/vite'),['--host','127.0.0.1','--port','5179','--strictPort'],{cwd:root,stdio:'ignore'});
const chrome=spawn(process.env.CHROME_BIN||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new','--remote-debugging-port=0',`--user-data-dir=${profile}`,'--no-first-run','--no-default-browser-check','about:blank'],{stdio:'ignore'});
const wait=async(fn,label)=>{const end=Date.now()+20000;while(Date.now()<end){try{const value=await fn();if(value)return value;}catch{/* startup/navigation */}await new Promise(r=>setTimeout(r,150));}throw new Error('Timed out: '+label);};
let socket;
try {
  await wait(async()=> (await fetch('http://127.0.0.1:5179/')).ok,'Vite');
  const port=await wait(async()=> (await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0],'Chrome');
  const target=await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`,{method:'PUT'})).json();
  socket=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let id=0;const pending=new Map();
  socket.onmessage=e=>{const m=JSON.parse(e.data),p=pending.get(m.id);if(p){pending.delete(m.id);if(m.error)p.reject(new Error(m.error.message));else p.resolve(m.result);}};
  const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});socket.send(JSON.stringify({id:n,method,params}));});
  const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});return r.result?.value;};
  await send('Page.enable');await send('Runtime.enable');
  const routes=['/','/water','/flood','/heat','/atmosphere','/roads','/nutrition','/sanitation','/education','/development','/intelligence'];
  for(const width of [1440,768,390]){
    await send('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:false});
    for(const path of routes){
      await send('Page.navigate',{url:'http://127.0.0.1:5179'+path});
      await wait(()=>evaluate(`location.pathname===${JSON.stringify(path)} && !!document.querySelector('main h1')`),'route '+path);
      assert.equal(await evaluate("document.querySelectorAll('nav a').length"),11);
      if(path==='/'){
        assert.equal(await evaluate("document.documentElement.scrollWidth <= innerWidth"),true,'overview overflow at '+width);
        assert.equal(await evaluate("getComputedStyle(document.querySelector('.menu-toggle')).display !== 'none'"),width<=760);
        if(width===1440&&process.env.CIVICLENS_SCREENSHOT){
          await wait(()=>evaluate("!!document.querySelector('.maplibregl-canvas') || document.body.innerText.includes('Map unavailable')"),'map canvas');
          const shot=await send('Page.captureScreenshot',{format:'png'});
          await writeFile(process.env.CIVICLENS_SCREENSHOT,Buffer.from(shot.data,'base64'));
        }
        await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab'});
        await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab'});
        assert.equal(await evaluate("document.activeElement?.textContent?.trim()"),'Skip to content');
        if(width<=760){
          await evaluate("document.querySelector('.menu-toggle').click(); true");
          assert.equal(await evaluate("document.querySelector('.menu-toggle').getAttribute('aria-expanded')"),'true');
          await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});
          await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape'});
          assert.equal(await evaluate("document.querySelector('.menu-toggle').getAttribute('aria-expanded')"),'false');
        }
      }
    }
    console.log(`PASS ${width}px: 11 routes, overview width and keyboard checks`);
  }
} finally {
  socket?.close();chrome.kill();vite.kill();
  await rm(profile,{recursive:true,force:true,maxRetries:5,retryDelay:200});
}
