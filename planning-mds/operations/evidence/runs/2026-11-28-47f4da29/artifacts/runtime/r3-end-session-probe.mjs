import http from 'node:http';
import { firefox } from 'playwright';
const seen = [];
const srv = http.createServer((q,r)=>{ seen.push(q.url); r.setHeader('content-type','text/plain'); r.end('shell-stub ' + q.url); }).listen(5173);
const base = 'http://localhost:9010';
const br = await firefox.launch(); const ctx = await br.newContext(); const page = await ctx.newPage();
const log = (...a)=>console.log(...a);
async function login(prompt) {
  const u = `${base}/application/o/authorize/?client_id=brain&response_type=code&redirect_uri=${encodeURIComponent('http://localhost:5173/api/auth/callback')}&scope=openid%20offline_access&state=s1&nonce=n1${prompt?'&prompt=login':''}`;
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
log('1 first login:', await login(false), page.url().slice(0,90));
log('2 second login without prompt (SSO session alive):', await login(false));
async function endSession(label, query) {
  seen.length = 0;
  await page.goto(`${base}/application/o/brain/end-session/?${query}`);
  await page.waitForTimeout(3000);
  log(label, '-> final url:', page.url().slice(0,160), '| stub saw:', seen.map(s=>s.slice(0,110)));
}
await endSession('3 end-session with registered post_logout_redirect_uri+state:', `client_id=brain&post_logout_redirect_uri=${encodeURIComponent('http://localhost:5173/api/auth/end-session/return')}&state=xyz`);
log('4 login after end-session:', await login(false));
await endSession('5 end-session with unregistered redirect:', `client_id=brain&post_logout_redirect_uri=${encodeURIComponent('http://evil.example/x')}&state=xyz`);
log('6 login after (5):', await login(false));
await endSession('7 end-session without redirect:', `client_id=brain`);
await br.close(); srv.close();
