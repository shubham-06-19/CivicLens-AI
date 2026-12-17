// Exercise the actual frontend OIDC redirect and return navigation in local Chrome.
// Credentials stay in memory and are never included in output.
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const env = Object.fromEntries((await readFile(join(root, '.env'), 'utf8')).split('\n')
  .filter(line => line.includes('=') && !line.trimStart().startsWith('#')).map(line => {
    const split = line.indexOf('='); return [line.slice(0, split).trim(), line.slice(split + 1).trim()];
  }));
const profile = await mkdtemp(join(tmpdir(), 'civiclens-browser-'));
const chrome = spawn(process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', 'about:blank'],
  { stdio: 'ignore' });
let socket;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
async function waitFor(fn, label) {
  const end = Date.now() + 90000;
  while (Date.now() < end) {
    try { const result = await fn(); if (result) return result; } catch { /* navigation can replace the page */ }
    await sleep(200);
  }
  throw new Error(`Timed out: ${label}`);
}
try {
  const port = await waitFor(async () => (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0], 'Chrome startup');
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let id = 0;
  const pending = new Map();
  socket.onmessage = event => {
    const message = JSON.parse(event.data), entry = pending.get(message.id);
    if (entry) { pending.delete(message.id); message.error ? entry.reject(new Error('Browser command failed')) : entry.resolve(message.result); }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const n = ++id; pending.set(n, { resolve, reject }); socket.send(JSON.stringify({ id: n, method, params }));
  });
  const evaluate = async expression => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    return result.result?.value;
  };
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  const origin='http://localhost:5173';
  await send('Page.navigate',{url:origin+'/'});
  await waitFor(()=>evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Sign in')"),'sign in');
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Sign in').click();true");
  await waitFor(()=>evaluate("!!document.querySelector('#kc-form-login')"),'login form');
  await evaluate("document.querySelector('#username').value="+JSON.stringify(env.DEV_ANALYST_USERNAME)+";document.querySelector('#password').value="+JSON.stringify(env.DEV_ANALYST_PASSWORD)+";document.querySelector('#kc-form-login').requestSubmit(document.querySelector('#kc-login'));true");
  await waitFor(()=>evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Sign out')"),'authenticated session');
  const routes=['/','/water','/flood','/heat','/atmosphere','/roads','/nutrition','/sanitation','/education','/development','/intelligence'];
  let failures=0;
  for(const width of process.argv.includes("--workflow-only")?[]:[1440,768,390]){
    await send('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:false});
    for(const route of routes){
      await send('Page.navigate',{url:origin+route});
      await waitFor(()=>evaluate("location.pathname==="+JSON.stringify(route)+" && !!document.querySelector('main h1') && [...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='Sign out')"),'route '+route);
      await sleep(350);
      const result=await evaluate("(()=>{const w=innerWidth;return {width:w,scroll:document.documentElement.scrollWidth,heading:!!document.querySelector('main h1'),unlabelled:[...document.querySelectorAll('main input,main select,main textarea')].filter(e=>e.offsetParent&&!e.labels?.length&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')).length,overflow:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>w+1&&getComputedStyle(e).position!=='absolute'}).slice(0,5).map(e=>e.tagName+'.'+String(e.className).slice(0,70))}})()");
      if(result.scroll>width||!result.heading||result.unlabelled)failures++;
      if(process.env.AXE_PATH){
        await evaluate(await readFile(process.env.AXE_PATH,'utf8'));
        const violations=await evaluate(`axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}).then(r=>r.violations.map(v=>[v.id,v.impact,v.nodes.length,v.nodes[0].target]))`);
        if(!Array.isArray(violations))throw new Error('Accessibility checker unavailable');
        console.log(JSON.stringify({route,width,violations}));
        if(violations.some(v=>['serious','critical'].includes(v[1])))failures++;
        continue;
      }
      console.log(JSON.stringify({route,width,...result}));
      if(width===1440&&route==='/' || width===390&&route==='/heat'){
        await evaluate("{const style=document.createElement('style');style.textContent='.top-actions,.crumb {visibility:hidden!important}';document.head.appendChild(style)} true");
        const shot=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        const {mkdir,writeFile}=await import('node:fs/promises');
        const dir=join(root,'docs/ux/screenshots');await mkdir(dir,{recursive:true});
        await writeFile(join(dir,width===1440?'explore-desktop.png':'heat-mobile.png'),Buffer.from(shot.data,'base64'));
      }
    }
  }
  if(process.env.CIVICLENS_UX_SAVED_AREAS){
    const areas=JSON.parse(process.env.CIVICLENS_UX_SAVED_AREAS);
    for(const [domain,id] of Object.entries(areas)){
      await send('Page.navigate',{url:origin+'/'+domain});
      await waitFor(()=>evaluate("!!document.querySelector('.location-picker select option[value=\"" + id + "\"]')"),'saved area '+domain);
      await evaluate("{const s=document.querySelector('.location-picker select');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,"+JSON.stringify(id)+");s.dispatchEvent(new Event('change',{bubbles:true}));}true");
      const expression="[...document.querySelectorAll('label')].find(l=>l.textContent.trim().startsWith('Saved analyses'))?.querySelector('option:nth-child(2)')?.value";
      const job=await waitFor(()=>evaluate(expression),'saved analysis '+domain);
      await evaluate("{const s=[...document.querySelectorAll('label')].find(l=>l.textContent.trim().startsWith('Saved analyses')).querySelector('select');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,"+JSON.stringify(job)+");s.dispatchEvent(new Event('change',{bubbles:true}));}true");
      const expected={water:'Detected water area',flood:'Potential newly inundated candidate area',heat:'Analysis summary',atmosphere:'Mean aerosol thickness'}[domain];
      await waitFor(()=>evaluate("document.body.innerText.includes("+JSON.stringify(expected)+") && !![...document.querySelectorAll('summary')].find(s=>s.textContent.includes('Evidence and downloads'))"),'saved result '+domain);
      console.log(JSON.stringify({domain,savedJob:job,resultVisible:true}));
    }
  }
  if(process.env.CIVICLENS_UX_FLOOD_AREA){
    await send('Page.navigate',{url:origin+'/flood'});
    await waitFor(()=>evaluate("!!document.querySelector('.location-picker select option[value=\"" + process.env.CIVICLENS_UX_FLOOD_AREA + "\"]')"),'saved Flood area');
    await evaluate("{const s=document.querySelector('.location-picker select');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,"+JSON.stringify(process.env.CIVICLENS_UX_FLOOD_AREA)+");s.dispatchEvent(new Event('change',{bubbles:true}));}true");
    await waitFor(()=>evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Start flood comparison'&&!b.disabled)"),'Flood submission enabled');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Start flood comparison').click();true");
    await waitFor(()=>evaluate("document.body.innerText.includes('Potential newly inundated candidate area')"),'Flood result');
    console.log(JSON.stringify({freshCachedFloodWorkflow:true}));
  }
  if(process.env.CIVICLENS_UX_HEAT_AREA){
    await send('Page.navigate',{url:origin+'/heat'});
    await waitFor(()=>evaluate("!!document.querySelector('.location-picker select option[value=\"" + process.env.CIVICLENS_UX_HEAT_AREA + "\"]')"),'saved Heat area');
    await evaluate("{const s=document.querySelector('.location-picker select');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,"+JSON.stringify(process.env.CIVICLENS_UX_HEAT_AREA)+");s.dispatchEvent(new Event('change',{bubbles:true}));}true");
    await waitFor(()=>evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Run cached Heat analysis'&&!b.disabled)"),'Heat submission enabled');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Run cached Heat analysis').click();true");
    await waitFor(()=>evaluate("[...document.querySelectorAll('[role=status]')].some(e=>e.textContent.toLowerCase().includes('analysis succeeded'))"),'Heat job completed');
    await waitFor(()=>evaluate("document.body.innerText.includes('Evidence and downloads')"),'Heat evidence');
    console.log(JSON.stringify({freshCachedHeatWorkflow:true}));
  }
  if(process.env.CIVICLENS_UX_WATER_AREA){
    await send('Page.navigate',{url:origin+'/intelligence'});
    await waitFor(()=>evaluate("!!document.querySelector('#intelligence-area option[value=\"" + process.env.CIVICLENS_UX_WATER_AREA + "\"]')"),'authorized water area');
    await evaluate("{const s=document.querySelector('#intelligence-area');Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,"+JSON.stringify(process.env.CIVICLENS_UX_WATER_AREA)+");s.dispatchEvent(new Event('change',{bubbles:true}));}true");
    await evaluate("{const q=document.querySelector('#intelligence-question');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(q,'Summarize water');q.dispatchEvent(new Event('input',{bubbles:true}));}true");
    await waitFor(()=>evaluate("!![...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Ask question'&&!b.disabled)"),'ask enabled');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Ask question').click();true");
    await waitFor(()=>evaluate("!!document.querySelector('.intelligence-answer a[aria-label^=\"Go to source\"]')"),'grounded answer');
    const mode=await evaluate("document.querySelector('.intelligence-mode')?.textContent");
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Preview report').click();true");
    await waitFor(()=>evaluate("!!document.querySelector('.intelligence-preview pre')?.textContent"),'report preview');
    const preview=await evaluate("document.querySelector('.intelligence-preview pre').textContent");
    const fs=await import('node:fs/promises');const downloadDir=join(profile,'downloads');await fs.mkdir(downloadDir);
    await send('Page.setDownloadBehavior',{behavior:'allow',downloadPath:downloadDir});
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Download report').click();true");
    const filename=await waitFor(async()=> (await fs.readdir(downloadDir)).find(f=>f.endsWith('.txt')),'report download');
    const downloaded=await fs.readFile(join(downloadDir,filename),'utf8');
    if(downloaded!==preview)throw new Error('Downloaded report differs from preview');
    console.log(JSON.stringify({aiMode:mode,reportPreviewAndDownloadMatch:true,reportBytes:Buffer.byteLength(downloaded)}));
  }
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:900,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:origin+'/water'});
  await waitFor(()=>evaluate("!!document.querySelector('.location-picker button')"),'location picker');
  await evaluate("document.querySelector('.location-picker button').click();true");
  await waitFor(()=>evaluate("!!document.querySelector('.draw-controls')"),'drawing controls');
  await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Cancel').click();document.querySelector('.menu-toggle').click();true");
  await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});
  await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape'});
  const focus=await evaluate("document.activeElement?.getAttribute('aria-label')==='Toggle navigation' && document.querySelector('.menu-toggle')?.getAttribute('aria-expanded')==='false'");
  console.log(JSON.stringify({drawingControls:true,escapeFocus:focus,overflowFailures:failures}));
  if(failures||!focus)process.exitCode=1;
} catch (error) {
  console.error(error instanceof Error ? error.message : 'Browser acceptance failed');
  process.exitCode = 1;
} finally {
  socket?.close(); chrome.kill();
  await sleep(300); await rm(profile, { recursive: true, force: true });
}
