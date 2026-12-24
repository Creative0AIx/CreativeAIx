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
  const state = { app, lastPing: null };
  const ctx = {
    storage: { get: async (k) => structuredClone(data.get(k)), put: async (k, v) => { data.set(k, structuredClone(v)); } },
    getWebSockets: () => (state.app ? [socket] : []),
    getWebSocketAutoResponseTimestamp: () => state.lastPing,
    acceptWebSocket() {},
  };
  const r = new Relay(ctx, { RELAY_SECRET: "s".repeat(40) });
  return { r, socket, state, data };
}

/** Login completo; devolve os tokens e o cliente. */
async function connected(r, socket) {
  const { client, verifier, status } = await login(r, socket);
  const tokens = await (await form(r, "/token", { grant_type: "authorization_code", client_id: client.client_id,
    code: new URL(status.redirect).searchParams.get("code"), redirect_uri: REDIRECT, code_verifier: verifier })).json();
  const rpc = async (method, params, token = tokens.access_token) => call(r, "/mcp", { method: "POST",
    headers: { Authorization: "Bearer " + token }, body: JSON.stringify({ jsonrpc: "2.0", id: 7, method, params }) });
  const renew = (refresh_token) => form(r, "/token", { grant_type: "refresh_token", refresh_token, client_id: client.client_id });
  return { client, tokens, rpc, renew };
}

/** O app responde cada RPC com `results[method]`. */
function answer(r, socket, results) {
  socket.onSend = (msg) => {
    if (msg.type !== "rpc") return;
    queueMicrotask(() => r.webSocketMessage(socket, JSON.stringify({ type: "rpc_result", id: msg.id,
      message: { jsonrpc: "2.0", id: msg.message.id, result: results[msg.message.method] } })));
  };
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

test("login completo: aprovação no app, PKCE, token, chamada MCP e renovação", async (t) => {
  let now = Date.now();
  t.mock.method(Date, "now", () => now);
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
  now += 61_000;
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

test("app fechado: a conexão continua valendo e a chamada explica", async () => {
  const { r, socket, state } = relay();
  const { rpc } = await connected(r, socket);
  const tools = { tools: [{ name: "brain_search" }] };
  const init = { protocolVersion: "2025-06-18", capabilities: {}, serverInfo: { name: "Creative AIx", version: "1.1.0" } };
  answer(r, socket, { initialize: init, "tools/list": tools });
  await rpc("initialize", { protocolVersion: "2025-06-18" });
  await rpc("tools/list");

  state.app = false;
  const hello = await (await rpc("initialize", { protocolVersion: "2025-03-26" })).json();
  assert.equal(hello.error, undefined);
  assert.equal(hello.result.protocolVersion, "2025-03-26");
  assert.equal(hello.result.serverInfo.version, "1.1.0");          // o último que o app anunciou
  assert.deepEqual((await (await rpc("tools/list")).json()).result, tools);
  assert.deepEqual((await (await rpc("ping")).json()).result, {});
  const used = await (await rpc("tools/call", { name: "brain_search", arguments: {} })).json();
  assert.equal(used.result.isError, true);
  assert.match(used.result.content[0].text, /continua autorizada/);
  assert.equal((await rpc("ping", {}, "token-errado")).status, 401);   // fechado não dispensa o token
});

test("app fechado sem catálogo guardado ainda completa o aperto de mão", async () => {
  const { r, socket, state } = relay();
  const { rpc } = await connected(r, socket);
  state.app = false;
  const hello = await (await rpc("initialize", { protocolVersion: "1999-01-01" })).json();
  assert.equal(hello.result.protocolVersion, "2025-06-18");
  assert.deepEqual((await (await rpc("tools/list")).json()).result, { tools: [] });
});

test("conexão sem sinal do app vale como fechado", async () => {
  const { r, socket, state } = relay();
  const { rpc } = await connected(r, socket);
  state.lastPing = new Date(Date.now() - 120_000);
  const sent = socket.sent.length;
  const res = await (await rpc("tools/call", { name: "x" })).json();
  assert.equal(res.result.isError, true);
  assert.equal(socket.sent.length, sent);                          // não manda a ação para um app que não responde
});

test("envio que falha: aperto de mão responde e a chamada avisa que o efeito é desconhecido", async () => {
  const { r, socket } = relay();
  const { rpc } = await connected(r, socket);
  socket.send = () => { throw new Error("caiu"); };
  assert.equal((await (await rpc("ping")).json()).error, undefined);
  const res = await (await rpc("tools/call", { name: "x" })).json();
  assert.match(res.error.message, /pode ou não ter sido feita/);
});

test("resposta de renovação perdida não exige login de novo", async (t) => {
  let now = Date.now();
  t.mock.method(Date, "now", () => now);
  const { r, socket } = relay();
  const { tokens, renew, rpc } = await connected(r, socket);
  assert.equal((await renew(tokens.refresh_token)).status, 200);   // a resposta se perde
  now += 30_000;
  const retry = await renew(tokens.refresh_token);
  assert.equal(retry.status, 200);
  const fresh = await retry.json();
  answer(r, socket, { ping: {} });
  assert.equal((await rpc("ping", {}, fresh.access_token)).status, 200);
  now += 31_000;                                                   // o prazo não se estende a cada uso
  assert.equal((await renew(tokens.refresh_token)).status, 400);
});

test("status mostra quem continua autorizado e revogar tira o acesso", async () => {
  const { r, socket } = relay();
  const { tokens, renew, rpc } = await connected(r, socket);
  await r.webSocketMessage(socket, JSON.stringify({ type: "status", id: "status" }));
  assert.deepEqual(socket.sent.at(-1), { type: "status", id: "status", clients: ["Claude"] });
  await r.webSocketMessage(socket, JSON.stringify({ type: "revoke_all", id: "revoke" }));
  assert.equal(socket.sent.at(-1).type, "revoked");
  assert.equal((await rpc("ping")).status, 401);
  assert.equal((await renew(tokens.refresh_token)).status, 400);
  await r.webSocketMessage(socket, JSON.stringify({ type: "status", id: "status" }));
  assert.deepEqual(socket.sent.at(-1).clients, []);
});
