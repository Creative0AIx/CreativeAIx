// Testes do relé sem rede: Durable Object com armazenamento e socket do app falsos.  node --test relay/test
import { test } from "node:test";
import assert from "node:assert/strict";
import { Relay, redirectAllowed, sha256, randomToken } from "../worker.js";

class FakeSocket {
  constructor() { this.sent = []; this.onSend = null; }
  send(text) { const msg = JSON.parse(text); this.sent.push(msg); if (this.onSend) this.onSend(msg); }
  close() {}
}

function relay({ app = true } = {}) {
  const data = new Map();
  const socket = new FakeSocket();
  const ctx = {
    storage: { get: async (k) => structuredClone(data.get(k)), put: async (k, v) => { data.set(k, structuredClone(v)); } },
    getWebSockets: () => (app ? [socket] : []),
    acceptWebSocket() {},
  };
  const r = new Relay(ctx, { RELAY_SECRET: "s".repeat(40) });
  return { r, socket };
}

const ORIGIN = "https://relay.example.workers.dev";
const REDIRECT = "https://claude.ai/api/mcp/auth_callback";
const call = (r, path, init = {}) => r.fetch(new Request(ORIGIN + path, init));
const form = (r, path, body) => call(r, path, { method: "POST", body: new URLSearchParams(body).toString(),
  headers: { "content-type": "application/x-www-form-urlencoded" } });

async function register(r, uris = [REDIRECT]) {
  const res = await call(r, "/register", { method: "POST", body: JSON.stringify({ client_name: "Claude", redirect_uris: uris }) });
  return { res, body: await res.json() };
}

async function login(r, socket, approve = true) {
  const { body: client } = await register(r);
  const verifier = randomToken(40);
  const challenge = await sha256(verifier);
  const q = new URLSearchParams({ response_type: "code", client_id: client.client_id, redirect_uri: REDIRECT,
    code_challenge: challenge, code_challenge_method: "S256", state: "xyz" });
  const page = await call(r, "/authorize?" + q);
  assert.equal(page.status, 200);
  const pair = socket.sent.filter((m) => m.type === "pair").at(-1);
  assert.match(await page.text(), new RegExp(pair.code));
  assert.equal(pair.redirect_host, "claude.ai");
  let status = await (await call(r, "/authorize/status?id=" + pair.id)).json();
  assert.equal(status.status, "waiting");
  await r.webSocketMessage(socket, JSON.stringify({ type: "pair_result", id: pair.id, ok: approve }));
  status = await (await call(r, "/authorize/status?id=" + pair.id)).json();
  return { client, verifier, status };
}

test("só destinos permitidos", () => {
  const hosts = ["claude.ai", "localhost"];
  assert.ok(redirectAllowed("https://claude.ai/cb", hosts));
  assert.ok(redirectAllowed("http://localhost:3000/cb", hosts));
  assert.ok(!redirectAllowed("http://claude.ai/cb", hosts));
  assert.ok(!redirectAllowed("https://evil.com/cb", hosts));
  assert.ok(!redirectAllowed("https://claude.ai.evil.com/cb", hosts));
  assert.ok(!redirectAllowed("javascript:alert(1)", hosts));
});

test("metadados OAuth e 401 com resource_metadata", async () => {
  const { r } = relay();
  const meta = await (await call(r, "/.well-known/oauth-authorization-server")).json();
  assert.deepEqual(meta.code_challenge_methods_supported, ["S256"]);
  assert.equal(meta.registration_endpoint, ORIGIN + "/register");
  const res = await call(r, "/mcp", { method: "POST", body: "{}" });
  assert.equal(res.status, 401);
  assert.match(res.headers.get("WWW-Authenticate"), /resource_metadata=".*oauth-protected-resource"/);
});

test("registro recusa destino fora da lista", async () => {
  const { r } = relay();
  const { res } = await register(r, ["https://evil.com/cb"]);
  assert.equal(res.status, 400);
});

test("login completo: aprovação no app, PKCE, token, chamada MCP e renovação", async () => {
  const { r, socket } = relay();
  const { client, verifier, status } = await login(r, socket);
  assert.equal(status.status, "approved");
  const redirect = new URL(status.redirect);
  assert.equal(redirect.searchParams.get("state"), "xyz");
  const code = redirect.searchParams.get("code");

  const bad = await form(r, "/token", { grant_type: "authorization_code", code, client_id: client.client_id,
    redirect_uri: REDIRECT, code_verifier: "errado".repeat(8) });
  assert.equal(bad.status, 400);                                   // e o código já foi consumido

  const again = await login(r, socket);
  const code2 = new URL(again.status.redirect).searchParams.get("code");
  const tok = await (await form(r, "/token", { grant_type: "authorization_code", code: code2,
    client_id: again.client.client_id, redirect_uri: REDIRECT, code_verifier: again.verifier })).json();
  assert.ok(tok.access_token && tok.refresh_token);
  const reuse = await form(r, "/token", { grant_type: "authorization_code", code: code2,
    client_id: again.client.client_id, redirect_uri: REDIRECT, code_verifier: again.verifier });
  assert.equal(reuse.status, 400);                                 // código de uso único

  socket.onSend = (msg) => {
    if (msg.type === "rpc") {
      queueMicrotask(() => r.webSocketMessage(socket, JSON.stringify({ type: "rpc_result", id: msg.id,
        message: { jsonrpc: "2.0", id: msg.message.id, result: { tools: [] } } })));
    }
  };
  const res = await call(r, "/mcp", { method: "POST", headers: { Authorization: "Bearer " + tok.access_token },
    body: JSON.stringify({ jsonrpc: "2.0", id: 9, method: "tools/list" }) });
  assert.deepEqual(await res.json(), { jsonrpc: "2.0", id: 9, result: { tools: [] } });

  const renewed = await (await form(r, "/token", { grant_type: "refresh_token", refresh_token: tok.refresh_token,
    client_id: again.client.client_id })).json();
  assert.ok(renewed.access_token);
  const replay = await form(r, "/token", { grant_type: "refresh_token", refresh_token: tok.refresh_token,
    client_id: again.client.client_id });
  assert.equal(replay.status, 400);                                // renovação gira

  await r.webSocketMessage(socket, JSON.stringify({ type: "revoke_all" }));
  const after = await call(r, "/mcp", { method: "POST", headers: { Authorization: "Bearer " + renewed.access_token },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "ping" }) });
  assert.equal(after.status, 401);
});

test("recusa no app não gera código", async () => {
  const { r, socket } = relay();
  const { status } = await login(r, socket, false);
  assert.equal(status.status, "denied");
  assert.equal(status.redirect, undefined);
});

test("sem app conectado: login e MCP explicam", async () => {
  const { r } = relay({ app: false });
  const { body: client } = await register(r);
  const q = new URLSearchParams({ response_type: "code", client_id: client.client_id, redirect_uri: REDIRECT,
    code_challenge: "a".repeat(43), code_challenge_method: "S256" });
  assert.equal((await call(r, "/authorize?" + q)).status, 503);
});

test("conexão do app exige o segredo", async () => {
  const { r } = relay();
  const res = await call(r, "/connect", { headers: { Upgrade: "websocket", Authorization: "Bearer errado" } });
  assert.equal(res.status, 401);
});

test("limite de pedidos de login pendentes", async () => {
  const { r } = relay();
  const { body: client } = await register(r);
  const q = new URLSearchParams({ response_type: "code", client_id: client.client_id, redirect_uri: REDIRECT,
    code_challenge: "a".repeat(43), code_challenge_method: "S256" });
  for (let i = 0; i < 3; i++) assert.equal((await call(r, "/authorize?" + q)).status, 200);
  assert.equal((await call(r, "/authorize?" + q)).status, 429);
});

test("retorno do login leva iss (RFC 9207) e páginas públicas existem", async () => {
  const { r, socket } = relay();
  const { status } = await login(r, socket);
  assert.equal(new URL(status.redirect).searchParams.get("iss"), ORIGIN);
  const meta = await (await call(r, "/.well-known/oauth-authorization-server")).json();
  assert.equal(meta.authorization_response_iss_parameter_supported, true);
  for (const path of ["/privacidade", "/termos", "/docs"]) {
    const res = await call(r, path);
    assert.equal(res.status, 200, path);
    assert.match(res.headers.get("content-type"), /text\/html/);
  }
  assert.match(await (await call(r, "/icon.svg")).text(), /<svg/);
  assert.equal((await call(r, "/.well-known/openai-apps-challenge")).status, 404);   // só com o token configurado
});
