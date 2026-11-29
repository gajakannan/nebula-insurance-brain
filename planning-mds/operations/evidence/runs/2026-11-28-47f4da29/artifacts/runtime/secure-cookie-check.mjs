import http from 'node:http';
import { firefox, chromium } from 'playwright';
const srv = http.createServer((q,r)=>{
  if(q.url==='/set'){r.setHeader('Set-Cookie','__Host-nebula_session=abc; Secure; HttpOnly; SameSite=Lax; Path=/');r.end('set');}
  else r.end(JSON.stringify({cookie:q.headers.cookie||null}));
}).listen(4173);
for (const [n,b] of [['firefox',firefox],['chromium',chromium]]) {
  try{
  const br = await b.launch(n==='chromium'?{executablePath:process.env.HOME+'/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome'}:{}); const p = await br.newPage();
  await p.goto('http://localhost:4173/set');
  const ck = await p.context().cookies();
  await p.goto('http://localhost:4173/echo');
  console.log(n, br.version(), 'stored:', ck.map(c=>c.name+' secure='+c.secure), 'sent:', await p.textContent('body'));
  await br.close();}catch(e){console.log(n,'ERR',String(e).split('\n')[0]);}
}
srv.close();
