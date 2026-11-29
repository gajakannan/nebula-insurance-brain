import http from 'node:http';
import { firefox, chromium } from 'playwright';
const seen = [];
async function login(page) {
  const u = `${base}/application/o/authorize/?client_id=brain&response_type=code&redirect_uri=${encodeURIComponent('http://localhost:5173/api/auth/callback')}&scope=openid%20offline_access&state=s1&nonce=n1`;
  await page.goto(u);
  await page.waitForTimeout(1500);
  if (page.url().startsWith('http://localhost:5173')) return 'no-credentials-asked';
  const search = new URL(page.url()).search.slice(1);
  const step = (data) => page.evaluate(async ([search, data]) => {
    const csrf = (document.cookie.match(/authentik_csrf=([^;]+)/)||[])[1] || '';
    const r = await fetch('/api/v3/flows/executor/default-authentication-flow/?query=' + encodeURIComponent(search), {
      method: data ? 'POST' : 'GET', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-authentik-CSRF': csrf}, body: data ? JSON.stringify(data) : undefined });
    return r.json();
  }, [search, data]);
  await step(null);
  let r = await step({uid_field: 'alice.tenant-a'});
  r = await step({password: 'devpassword'});
  if (r.component !== 'xak-flow-redirect') throw new Error('unexpected ' + JSON.stringify(r).slice(0,200));
  await page.goto(base + r.to);
  await page.waitForURL(/localhost:5173/, {timeout: 20000});
  return 'credentials-asked';
}

const srv = http.createServer((q,r)=>{
  if (q.url === '/set') r.setHeader('Set-Cookie','__Host-nebula_logout=tok123; Secure; HttpOnly; SameSite=Lax; Path=/; Max-Age=180');
  seen.push({url:q.url, cookie:q.headers.cookie||null, site:q.headers['sec-fetch-site']||null}); r.end('ok'); }).listen(5173);
const base='http://localhost:9010';
for (const [n,b,opt] of [['firefox',firefox,{}],['chromium',chromium,{executablePath:process.env.HOME+'/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome'}]]) {
  seen.length = 0;
  const br = await b.launch(opt); const page = await (await br.newContext()).newPage();
  await login(page);
  await page.goto('http://localhost:5173/set');
  await page.goto('http://localhost:9010/application/o/brain/end-session/?client_id=brain');
  await page.waitForURL(/localhost:5173\/api\/auth\/end-session\/return/, {timeout: 20000});
  const last = seen.at(-1); console.log(n, last.url, 'sec-fetch-site=' + last.site, 'logout-cookie-sent=' + /__Host-nebula_logout=tok123/.test(last.cookie||''));
  await br.close();
}
srv.close();
