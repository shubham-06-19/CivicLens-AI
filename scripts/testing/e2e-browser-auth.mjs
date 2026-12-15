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
  for (const origin of ['http://localhost:5173', 'http://127.0.0.1:5173']) {
    for (const route of ['/', '/water', '/flood', '/heat', '/atmosphere']) {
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
