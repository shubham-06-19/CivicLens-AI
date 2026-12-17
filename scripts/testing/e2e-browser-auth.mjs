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
  const end = Date.now() + 30000;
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
  const enhancements = process.argv.includes('--enhancement-results');
  const batch2 = process.argv.includes('--batch2-results');
  const uiOnly = process.argv.includes('--final-ui-only');
  const final = process.argv.includes('--final-results') || uiOnly;
  const select = async value => {
    const selector = `[...document.querySelectorAll('select')].find(s=>[...s.options].some(o=>o.value===${JSON.stringify(value)}))`;
    await waitFor(() => evaluate(`!!(${selector})`), 'select option ' + value);
    await evaluate(`{const s=${selector}; Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(s,${JSON.stringify(value)}); s.dispatchEvent(new Event('change',{bubbles:true}));} true`);
  };
  for (const origin of enhancements || batch2 || uiOnly ? ['http://localhost:5173'] : ['http://localhost:5173', 'http://127.0.0.1:5173']) {
    for (const route of enhancements ? ['/nutrition','/roads','/sanitation','/education'] : uiOnly ? ['/sanitation', '/education', '/development'] : batch2 ? ['/nutrition', '/roads', '/intelligence'] : ['/', '/water', '/flood', '/heat', '/atmosphere', '/nutrition', '/roads', '/intelligence', '/sanitation', '/education', '/development']) {
      await send('Page.navigate', { url: origin + '/' });
      await waitFor(() => evaluate(`location.origin === ${JSON.stringify(origin)} && !!document.body`), 'frontend origin');
      await evaluate('sessionStorage.clear(); localStorage.clear(); true');
      await send('Network.clearBrowserCookies');
      await send('Page.navigate', { url: origin + route });
      await waitFor(() => evaluate(`[...document.querySelectorAll('button')].some(b => b.textContent.trim() === 'Sign in')`), 'sign-in button');
      await evaluate(`[...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Sign in').click(); true`);
      await waitFor(() => evaluate(`location.origin === 'http://localhost:8180' && !!document.querySelector('#kc-form-login')`), 'Keycloak login form');
      const login = JSON.stringify(env.DEV_ANALYST_USERNAME), password = JSON.stringify(env.DEV_ANALYST_PASSWORD);
      await evaluate(`document.querySelector('#username').value=${login}; document.querySelector('#password').value=${password}; document.querySelector('#kc-form-login').requestSubmit(document.querySelector('#kc-login')); true`);
      await waitFor(() => evaluate(`location.origin === ${JSON.stringify(origin)} && location.pathname === ${JSON.stringify(route)} && [...document.querySelectorAll('button')].some(b => b.textContent.trim() === 'Sign out')`), 'authenticated return to ' + route);
      if (enhancements) {
        if (route === '/nutrition') {
          await select(process.env.CIVICLENS_TEST_INSTITUTION);
          await waitFor(() => evaluate("!!document.querySelector('.nutrition-history button')"), 'nutrition history');
          await evaluate("document.querySelector('.nutrition-history button').click(); true");
        }
        if (route === '/roads') {
          await select(process.env.CIVICLENS_TEST_ROADS_AREA);
          await select(process.env.CIVICLENS_TEST_ROADS_JOB);
        }
        if (route === '/sanitation') {
          await select(process.env.CIVICLENS_TEST_SANITATION_AREA);
          await select(process.env.CIVICLENS_TEST_SANITATION_RUN);
          await select(process.env.CIVICLENS_TEST_SANITATION_OBSERVATION);
        }
        if (route === '/education') {
          await select(process.env.CIVICLENS_TEST_FACILITY);
          await select(process.env.CIVICLENS_TEST_PHOTO);
        }
        await waitFor(() => evaluate("!!document.querySelector('[aria-label=\"Visual suggestions\"]')"), 'visual review suggestions');
        await waitFor(() => evaluate("document.body.innerText.includes('Unconfirmed') || document.body.innerText.includes('No suggestion is available')"), 'suggestion status');
      }
      if (batch2 && route === '/nutrition') {
        await select('84bf1972-63b9-4404-8ec3-2c6803005a18');
        await waitFor(() => evaluate("!!document.querySelector('.nutrition-history button')"), 'nutrition history');
        await evaluate("document.querySelector('.nutrition-history button').click(); true");
        await waitFor(() => evaluate("document.body.innerText.includes('Evidence inspection') && document.body.innerText.includes('Food recognition requires human review')"), 'nutrition evidence');
      }
      if (batch2 && route === '/roads') {
        await select('6d58eca3-6d92-4e02-b17d-3f32d9fbe4ba');
        await select('1a6aba14-acb8-4a31-bc0b-f8039b07f911');
        await waitFor(() => evaluate("document.body.innerText.includes('Observation review') && document.body.innerText.includes('20 photographs')"), 'roads observations');
        const image = await waitFor(() => evaluate("[...document.querySelectorAll('label')].find(l=>l.textContent.trim().startsWith('Image'))?.querySelector('select option:nth-child(2)')?.value"), 'road photograph');
        await select(image);
        await waitFor(() => evaluate("!!document.querySelector('.roads-image img') && !!document.querySelector('.community-suggestions')"), 'road image and suggestion status');
        await evaluate("document.querySelector('.community-box-fields summary').click();true");
        await evaluate("{const inputs=[...document.querySelectorAll('.community-box-fields input')];inputs.forEach((e,i)=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,['10','10','20','20'][i]);e.dispatchEvent(new Event('input',{bubbles:true}));});}true");
        await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Apply box').click();true");
        await waitFor(() => evaluate("document.body.innerText.includes('Box applied to the image.')"), 'keyboard annotation');
        await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Add marked candidate').click();true");
        await waitFor(() => evaluate("document.body.innerText.includes('marked area')"), 'annotation draft');
      }
      if (batch2 && route === '/intelligence') {
        await select('f0644051-9bf9-428e-a536-df06dbfa2438');
        await waitFor(() => evaluate("!!document.querySelector('#intelligence-question')"), 'intelligence question');
        await evaluate("{const t=document.querySelector('#intelligence-question');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(t,'Summarize water');t.dispatchEvent(new Event('input',{bubbles:true}));} true");
        await waitFor(() => evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='Ask question'&&!b.disabled)"), 'enabled question');
        await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Ask question').click(); true");
        await waitFor(() => evaluate("document.body.innerText.includes('Evidence summary') && document.body.innerText.includes('Sources')"), 'grounded answer');
      }
      if (final && origin === 'http://localhost:5173') {
        const firstOption = async label => {
          const expression = `[...document.querySelectorAll('label')].find(l=>l.textContent.trim().startsWith(${JSON.stringify(label)}))?.querySelector('select')?.querySelector('option[value]:not([value=""])')?.value`;
          const value = await waitFor(() => evaluate(expression), 'available result');
          await select(value);
        };
        if (route === '/sanitation') {
          await select(process.env.CIVICLENS_FINAL_AREA);
          await firstOption('Analysis');
          await waitFor(() => evaluate("document.body.innerText.includes('Choose observation')"), 'sanitation run');
          await firstOption('Observation');
          await waitFor(() => evaluate("document.body.innerText.includes('Human-assisted review')"), 'sanitation review');
        }
        if (route === '/education') {
          await select(process.env.CIVICLENS_FINAL_FACILITY);
          await firstOption('Photograph');
          await waitFor(() => evaluate("!!document.querySelector('.education-page .education-image') && document.querySelector('.education-page').textContent.includes('Similarity VERIFIED') && !![...document.querySelectorAll('button')].find(b=>b.textContent.includes('Save review version'))"), 'education inspection');
        }
        if (route === '/development') {
          await select(process.env.CIVICLENS_FINAL_PROJECT);
          await select(process.env.CIVICLENS_FINAL_DEV_JOB);
          await waitFor(() => evaluate("document.body.innerText.includes('Review landscape change') && document.body.innerText.includes('exploratory candidates')"), 'development result');
        }
      }
      console.log(`Browser PKCE sign-in and return: PASS ${origin}${route}`);
    }
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : 'Browser authentication check failed');
  process.exitCode = 1;
} finally {
  socket?.close(); chrome.kill();
  await sleep(300); await rm(profile, { recursive: true, force: true });
}
