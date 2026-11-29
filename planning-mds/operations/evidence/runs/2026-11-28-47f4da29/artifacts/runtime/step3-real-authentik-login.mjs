import http from 'node:http'; import fs from 'node:fs';
import { firefox } from 'playwright';
const p1 = JSON.parse(fs.readFileSync('p1.json','utf8'));
let callback = null;
const srv = http.createServer((q,r)=>{ if (q.url.startsWith('/api/auth/callback')) callback = 'http://localhost:5173'+q.url; r.end('stub'); }).listen(5173);
const br = await firefox.launch(); const page = await (await br.newContext()).newPage();
await page.goto(p1.authorize); await page.waitForTimeout(1500);
const search = new URL(page.url()).search.slice(1);
const step = (data) => page.evaluate(async ([search, data]) => {
  const csrf = (document.cookie.match(/authentik_csrf=([^;]+)/)||[])[1] || '';
  const r = await fetch('/api/v3/flows/executor/default-authentication-flow/?query=' + encodeURIComponent(search), {method: data?'POST':'GET', credentials:'same-origin', headers:{'Content-Type':'application/json','X-authentik-CSRF':csrf}, body: data?JSON.stringify(data):undefined});
  return r.json(); }, [search, data]);
await step(null); await step({uid_field:'alice.tenant-a'}); const r = await step({password:'devpassword'});
await page.goto('http://localhost:9010'+r.to); await page.waitForURL(/localhost:5173/, {timeout:20000});
fs.writeFileSync('cb.json', JSON.stringify({callback})); await br.close(); srv.close();
