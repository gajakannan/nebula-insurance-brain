// Back-channel recorder for the F0021 e2e stack (S0009). The engine reaches the identity
// provider only through this proxy, so the suite can count refresh grants per refresh-token
// family, see which token is revoked, inject revocation failures and hide the end-session
// endpoint. It forwards every request unchanged (including the public `Host` header, from which
// authentik derives its issuer) and has no dependencies. Test-only: never deployed.
import { createHash } from "node:crypto";
import http from "node:http";

const upstream = new URL(process.env.UPSTREAM ?? "http://authentik-server:9000");
const port = Number(process.env.PORT ?? 9021);

const log = [];
let fault = null; // { path, mode: "503" | "drop", remaining }
let stripEndSession = false;
const refreshTokens = new Map(); // hash -> value (test-only: lets the suite replay a revoked token)

const short = (value) => createHash("sha256").update(value).digest("hex").slice(0, 12);

function readBody(req) {
  return new Promise((resolve) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks)));
  });
}

async function control(req, res, url) {
  const send = (status, body) => {
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(body));
  };
  if (req.method === "GET" && url.pathname === "/__control/log") return send(200, log);
  if (req.method === "GET" && url.pathname === "/__control/token") {
    return send(200, { value: refreshTokens.get(url.searchParams.get("hash")) ?? null });
  }
  const body = JSON.parse((await readBody(req)).toString() || "{}");
  if (url.pathname === "/__control/reset") {
    log.length = 0;
    fault = null;
    stripEndSession = false;
  } else if (url.pathname === "/__control/fault") {
    fault = body.mode ? { path: body.path, mode: body.mode, remaining: body.count ?? Infinity } : null;
  } else if (url.pathname === "/__control/strip-end-session") {
    stripEndSession = Boolean(body.on);
  } else {
    return send(404, {});
  }
  return send(200, { ok: true });
}

http
  .createServer(async (req, res) => {
    const url = new URL(req.url, "http://recorder");
    if (url.pathname.startsWith("/__control/")) return control(req, res, url);

    const body = await readBody(req);
    const form = new URLSearchParams(body.toString());
    const entry = { at: Date.now(), method: req.method, path: url.pathname };
    const isToken = url.pathname.endsWith("/token/");
    const isRevoke = url.pathname.endsWith("/revoke/");
    if (isToken) {
      entry.grant_type = form.get("grant_type");
      if (form.get("refresh_token")) entry.refresh = short(form.get("refresh_token"));
    }
    if (isRevoke && form.get("token")) entry.revoked = short(form.get("token"));
    log.push(entry);

    if (fault && url.pathname.includes(fault.path) && fault.remaining > 0) {
      fault.remaining -= 1;
      entry.injected = fault.mode;
      if (fault.mode === "drop") return req.socket.destroy();
      res.writeHead(503, { "Content-Type": "application/json" });
      return res.end('{"error":"injected"}');
    }

    const outgoing = http.request(
      {
        host: upstream.hostname,
        port: upstream.port,
        method: req.method,
        path: req.url,
        // Host stays the public issuer host; no content-encoding, so bodies can be read.
        headers: { ...req.headers, "accept-encoding": "identity" },
      },
      (incoming) => {
        const chunks = [];
        incoming.on("data", (c) => chunks.push(c));
        incoming.on("end", () => {
          let payload = Buffer.concat(chunks);
          entry.status = incoming.statusCode;
          const type = String(incoming.headers["content-type"] ?? "");
          if (type.includes("json")) {
            try {
              const parsed = JSON.parse(payload.toString());
              if (isToken && parsed.refresh_token) {
                entry.issued = short(parsed.refresh_token);
                refreshTokens.set(entry.issued, parsed.refresh_token);
              }
              if (stripEndSession && url.pathname.endsWith("openid-configuration")) {
                delete parsed.end_session_endpoint;
                payload = Buffer.from(JSON.stringify(parsed));
              }
            } catch {
              // not JSON after all: forward untouched
            }
          }
          const headers = { ...incoming.headers, "content-length": payload.length };
          res.writeHead(incoming.statusCode ?? 502, headers);
          res.end(payload);
        });
      },
    );
    outgoing.on("error", () => {
      res.writeHead(502);
      res.end();
    });
    outgoing.end(body);
  })
  .listen(port, () => console.log(`idp-recorder listening on ${port} -> ${upstream.origin}`));
