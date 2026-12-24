/**
 * Relé MCP do Creative AIx (Cloudflare Worker + um Durable Object).
 *
 *   Claude / ChatGPT ──HTTPS + OAuth──> /mcp ──> Relay (DO) ──WebSocket de saída do app──> app no PC
 *
 * - O app abre a conexão (/connect, com o segredo do relé); nenhuma porta do PC fica aberta.
 * - Login OAuth 2.1 simples: registro dinâmico de cliente, PKCE S256, sem senha. A página de login mostra um
 *   código; a pessoa confere o mesmo código numa janela do app e aprova lá. Sem app aberto, não há login.
 * - Destinos de retorno (redirect_uri) só em hosts permitidos (ALLOWED_REDIRECT_HOSTS).
 * - Tokens guardados só como hash SHA-256; acesso 1 h, renovação 30 dias com rotação (o anterior ainda vale 60 s,
 *   para uma resposta perdida na rede não exigir login de novo).
 * - App fechado não desfaz a conexão: o relé responde o aperto de mão com o último catálogo de ferramentas, e
 *   cada chamada diz que o app precisa estar aberto.
 * - O relé não interpreta as ferramentas: repassa JSON-RPC ao app, que aplica as mesmas regras e aprovações locais.
 */

const ACCESS_TTL_S = 3600;
const REFRESH_TTL_S = 30 * 24 * 3600;
const CODE_TTL_S = 300;
const PAIR_TTL_S = 180;
const RPC_TIMEOUT_MS = 280_000;
const MAX_BODY = 60_000;
const MAX_CLIENTS = 50;
const MAX_PENDING_PAIRS = 3;
const REFRESH_GRACE_S = 60;
const STALE_APP_MS = 90_000;          // o app manda "ping" a cada 25 s
const PROTOCOLS = ["2024-11-05", "2025-03-26", "2025-06-18"];
const OFFLINE = "O Creative AIx está fechado ou sem internet neste momento. A conexão continua autorizada: "
  + "abra o app no computador e repita o pedido.";
const DEFAULT_REDIRECT_HOSTS = "claude.ai,claude.com,chatgpt.com,localhost,127.0.0.1";

export default {
  async fetch(request, env) {
    const stub = env.RELAY.get(env.RELAY.idFromName("default"));
    return stub.fetch(request);
  },
};

const enc = new TextEncoder();

const ICON = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#14161c"/>
<path d="M20 22h24M20 32h16M20 42h24" stroke="#7ce0c3" stroke-width="5" stroke-linecap="round"/><circle cx="46" cy="32" r="4" fill="#7ce0c3"/></svg>`;

function contact(env) {
  const value = env.SUPPORT_CONTACT || "";
  if (!value) return "pelo repositório do projeto";
  return value.includes("@") ? `<a href="mailto:${escapeHtml(value)}">${escapeHtml(value)}</a>` : `<a href="${escapeHtml(value)}">${escapeHtml(value)}</a>`;
}

function privacyHtml(origin, env) {
  return `<p>Última atualização: 22/12/2026.</p>
  <h2>O que é</h2><p>O Creative AIx é um assistente que roda no computador da própria pessoa. Este conector
  (${escapeHtml(origin)}) é só um relé: repassa as chamadas de ferramentas do seu cliente de IA (Claude, ChatGPT e
  outros) para o app aberto no seu computador e devolve a resposta.</p>
  <h2>O que o relé guarda</h2><ul>
  <li>Registro do cliente OAuth (nome do cliente e endereços de retorno).</li>
  <li>Somente o hash SHA-256 dos tokens de acesso (1 hora) e de renovação (30 dias). Os tokens em si não ficam guardados.</li>
  <li>A lista de ferramentas que o app oferece (nomes e descrições, sem dados seus), para responder com o app fechado.</li>
  </ul><p>O relé não guarda o conteúdo das chamadas, dos arquivos nem das respostas, e não usa cookies, rastreadores ou
  análise de uso. O conteúdo passa pela infraestrutura da Cloudflare só durante a chamada.</p>
  <h2>O que fica no seu computador</h2><p>O app executa as ações localmente e registra o histórico das tarefas no
  próprio computador. Cada mudança pedida por um cliente de IA aparece numa janela do app para você aprovar ou
  recusar. Aprovar planos, promover versões, chaves e configurações de segurança nunca passam pelo conector.</p>
  <h2>Compartilhamento</h2><p>Nenhum dado é vendido ou compartilhado com terceiros. O que você pede ao cliente de IA
  segue a política do provedor desse cliente.</p>
  <h2>Seus controles</h2><p>Remova o conector no seu cliente de IA a qualquer momento; feche o app para cortar o
  acesso na hora. Todos os tokens podem ser revogados pelo app.</p>
  <h2>Contato</h2><p>Dúvidas ou pedidos sobre dados: ${contact(env)}.</p>`;
}

function termsHtml(env) {
  return `<p>Última atualização: 15/12/2026.</p>
  <p>O conector é oferecido como está, para uso pessoal com o app Creative AIx instalado no seu computador. Você é
  responsável pelas ações que aprovar no app. Não use o conector para atividades ilegais, para acessar computadores
  de terceiros nem para contornar as aprovações do app. O serviço pode ficar indisponível ou mudar sem aviso; quando
  o app está fechado, as ferramentas não funcionam. Contato: ${contact(env)}.</p>`;
}

function docsHtml(origin, env) {
  return `<p>Conecte o Creative AIx ao Claude, ao ChatGPT ou a outro cliente MCP usando a URL
  <code>${escapeHtml(origin)}/mcp</code>.</p>
  <ol><li>Instale e abra o Creative AIx no seu computador (Windows).</li>
  <li>No cliente de IA, adicione um conector personalizado com a URL acima.</li>
  <li>Na página de login, confira o código e aprove a conexão na janela do app.</li></ol>
  <h2>Ferramentas</h2><ul>
  <li><b>agents_catalog</b> e <b>agents_run_plan</b>: o seu assistente planeja e os agentes do app (arquivos,
  planilhas, documentos, projetos, navegador, programas do Windows, Claude Code e Codex) executam, sem o app chamar
  modelo de IA.</li>
  <li><b>harness_update</b> e <b>brain_note_create</b>: ajustes no harness e notas no Cérebro, com aprovação no app.</li>
  <li><b>run_task</b>: pedido em linguagem natural para os modelos do próprio app.</li>
  <li>Consultas só de leitura: Cérebro de fábrica, capacidades, workflows aprovados e resultado das tarefas.</li></ul>
  <p>Toda ação com efeito pede aprovação no app. Suporte: ${contact(env)}.</p>`;
}

export function b64url(bytes) {
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function randomToken(n = 32) {
  return b64url(crypto.getRandomValues(new Uint8Array(n)));
}

export async function sha256(text) {
  return b64url(new Uint8Array(await crypto.subtle.digest("SHA-256", enc.encode(text))));
}

function safeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function json(body, status = 200, headers = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store", ...headers },
  });
}

function oauthError(error, description, status = 400) {
  return json({ error, error_description: description }, status);
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

export function redirectAllowed(uri, hosts) {
  let url;
  try {
    url = new URL(uri);
  } catch {
    return false;
  }
  if (url.hash || url.username || url.password) return false;
  const local = url.hostname === "localhost" || url.hostname === "127.0.0.1";
  if (url.protocol !== "https:" && !(local && url.protocol === "http:")) return false;
  return hosts.includes(url.hostname);
}

function pairCode() {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const bytes = crypto.getRandomValues(new Uint8Array(6));
  const chars = [...bytes].map((b) => alphabet[b % alphabet.length]).join("");
  return chars.slice(0, 3) + "-" + chars.slice(3);
}

export class Relay {
  constructor(ctx, env) {
    this.ctx = ctx;
    this.env = env;
    this.pending = new Map(); // id -> {resolve, timer}  (requisições /mcp aguardando o app)
    this.pairs = new Map(); // id -> {code, client_id, redirect_uri, state, challenge, scope, created, status}
    if (ctx.setWebSocketAutoResponse && globalThis.WebSocketRequestResponsePair) {
      ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
    }
  }

  hosts() {
    return (this.env.ALLOWED_REDIRECT_HOSTS || DEFAULT_REDIRECT_HOSTS).split(",").map((h) => h.trim()).filter(Boolean);
  }

  appSocket() {
    const sockets = this.ctx.getWebSockets("app");
    const socket = sockets.length ? sockets[sockets.length - 1] : null;
    if (!socket) return null;
    // Conexão meio aberta (PC suspenso, rede trocada): sem "ping" recente, o app não está lá
    const last = this.ctx.getWebSocketAutoResponseTimestamp?.(socket);
    if (last && Date.now() - last.getTime() > STALE_APP_MS) {
      try {
        socket.close(4001, "sem sinal do app");
      } catch {}
      return null;
    }
    return socket;
  }

  async fetch(request) {
    const url = new URL(request.url);
    const origin = url.origin;
    const path = url.pathname;
    try {
      if (path === "/connect") return this.connect(request);
      if (path === "/.well-known/oauth-protected-resource" || path === "/.well-known/oauth-protected-resource/mcp") {
        return json({ resource: origin + "/mcp", authorization_servers: [origin], bearer_methods_supported: ["header"],
          resource_name: "Creative AIx" });
      }
      if (path === "/.well-known/oauth-authorization-server") {
        return json({
          issuer: origin,
          authorization_endpoint: origin + "/authorize",
          token_endpoint: origin + "/token",
          registration_endpoint: origin + "/register",
          revocation_endpoint: origin + "/revoke",
          response_types_supported: ["code"],
          grant_types_supported: ["authorization_code", "refresh_token"],
          code_challenge_methods_supported: ["S256"],
          token_endpoint_auth_methods_supported: ["none"],
          scopes_supported: ["mcp"],
          authorization_response_iss_parameter_supported: true,
          service_documentation: origin + "/docs",
          op_policy_uri: origin + "/privacidade",
          op_tos_uri: origin + "/termos",
        });
      }
      if (path === "/register" && request.method === "POST") return this.register(request);
      if (path === "/authorize" && request.method === "GET") return this.authorize(url);
      if (path === "/authorize/status" && request.method === "GET") return this.pairStatus(url);
      if (path === "/token" && request.method === "POST") return this.token(request);
      if (path === "/revoke" && request.method === "POST") return this.revoke(request);
      if (path === "/mcp") return this.mcp(request, origin);
      if (path === "/.well-known/openai-apps-challenge" && this.env.OPENAI_APPS_CHALLENGE) {
        return new Response(this.env.OPENAI_APPS_CHALLENGE, { headers: { "content-type": "text/plain" } });
      }
      if (path === "/privacidade" || path === "/privacy") return this.page("Política de privacidade — Creative AIx", privacyHtml(origin, this.env), 200);
      if (path === "/termos" || path === "/terms") return this.page("Termos de uso — Creative AIx", termsHtml(this.env), 200);
      if (path === "/docs") return this.page("Creative AIx — conector MCP", docsHtml(origin, this.env), 200);
      if (path === "/icon.svg") {
        return new Response(ICON, { headers: { "content-type": "image/svg+xml", "cache-control": "public, max-age=86400" } });
      }
      if (path === "/" && request.method === "GET") {
        return new Response("Creative AIx — relé MCP. Adicione " + origin + "/mcp como conector.", {
          headers: { "content-type": "text/plain; charset=utf-8" },
        });
      }
      return json({ error: "not_found" }, 404);
    } catch (error) {
      return json({ error: "server_error" }, 500);
    }
  }

  // ── conexão do app ────────────────────────────────────────────────
  connect(request) {
    if (request.headers.get("Upgrade") !== "websocket") return json({ error: "websocket_required" }, 426);
    const secret = this.env.RELAY_SECRET || "";
    const supplied = (request.headers.get("Authorization") || "").replace(/^Bearer /, "");
    if (secret.length < 32 || !safeEqual(supplied, secret)) return json({ error: "unauthorized" }, 401);
    for (const old of this.ctx.getWebSockets("app")) {
      try {
        old.close(4000, "substituída por conexão nova");
      } catch {}
    }
    const pair = new WebSocketPair();
    this.ctx.acceptWebSocket(pair[1], ["app"]);
    return new Response(null, { status: 101, webSocket: pair[0] });
  }

  async webSocketMessage(ws, raw) {
    let msg;
    try {
      msg = JSON.parse(typeof raw === "string" ? raw : new TextDecoder().decode(raw));
    } catch {
      return;
    }
    if (msg.type === "rpc_result" && this.pending.has(msg.id)) {
      const entry = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      clearTimeout(entry.timer);
      entry.resolve(msg.message ?? null);
    } else if (msg.type === "pair_result" && this.pairs.has(msg.id)) {
      const pair = this.pairs.get(msg.id);
      if (pair.status === "waiting") pair.status = msg.ok === true ? "approved" : "denied";
    } else if (msg.type === "revoke_all") {
      await this.revokeAll();
      ws.send(JSON.stringify({ type: "revoked", id: "revoke" }));
    } else if (msg.type === "status") {
      ws.send(JSON.stringify({ type: "status", id: "status", clients: await this.authorizedClients() }));
    }
  }

  /** Nomes dos clientes com renovação válida, para o app mostrar quem continua autorizado. */
  async authorizedClients() {
    const tokens = (await this.ctx.storage.get("tokens")) || {};
    const clients = (await this.ctx.storage.get("clients")) || {};
    const now = Date.now();
    const ids = new Set(Object.entries(tokens)
      .filter(([key, value]) => key.startsWith("r:") && !value.rotated && value.expires > now)
      .map(([, value]) => value.client_id));
    return [...ids].slice(0, 20).map((id) => clients[id]?.client_name || "Cliente MCP");
  }

  webSocketClose(ws, code) {
    try {
      ws.close(code === 1005 ? 1000 : code, "fechado");
    } catch {}
  }

  // ── OAuth ─────────────────────────────────────────────────────────
  async register(request) {
    const text = await request.text();
    if (text.length > 10_000) return oauthError("invalid_client_metadata", "Metadados grandes demais.");
    let meta;
    try {
      meta = JSON.parse(text);
    } catch {
      return oauthError("invalid_client_metadata", "JSON inválido.");
    }
    const uris = Array.isArray(meta.redirect_uris) ? meta.redirect_uris : [];
    if (!uris.length || uris.length > 5 || !uris.every((u) => typeof u === "string" && redirectAllowed(u, this.hosts()))) {
      return oauthError("invalid_redirect_uri", "Destino de retorno não permitido neste relé.");
    }
    const clients = (await this.ctx.storage.get("clients")) || {};
    const ids = Object.keys(clients);
    if (ids.length >= MAX_CLIENTS) {
      ids.sort((a, b) => clients[a].created - clients[b].created);
      delete clients[ids[0]];
    }
    const client_id = randomToken(16);
    const name = typeof meta.client_name === "string" ? meta.client_name.slice(0, 80) : "Cliente MCP";
    clients[client_id] = { redirect_uris: uris, client_name: name, created: Date.now() };
    await this.ctx.storage.put("clients", clients);
    return json({ client_id, client_name: name, redirect_uris: uris, grant_types: ["authorization_code", "refresh_token"],
      response_types: ["code"], token_endpoint_auth_method: "none", client_id_issued_at: Math.floor(Date.now() / 1000) }, 201);
  }

  async authorize(url) {
    const p = url.searchParams;
    const clients = (await this.ctx.storage.get("clients")) || {};
    const client = clients[p.get("client_id") || ""];
    const redirect = p.get("redirect_uri") || "";
    if (!client || !client.redirect_uris.includes(redirect)) {
      return new Response("Cliente ou destino de retorno inválido.", { status: 400 });
    }
    if (p.get("response_type") !== "code" || p.get("code_challenge_method") !== "S256"
        || !/^[A-Za-z0-9_-]{43,128}$/.test(p.get("code_challenge") || "")) {
      return this.backWithError(redirect, p.get("state"), "invalid_request", url.origin);
    }
    const app = this.appSocket();
    if (!app) return this.page("O Creative AIx não está conectado", "<p>Abra o Creative AIx no seu computador e tente de novo.</p>", 503);
    this.prunePairs();
    if ([...this.pairs.values()].filter((x) => x.status === "waiting").length >= MAX_PENDING_PAIRS) {
      return this.page("Muitos pedidos de conexão", "<p>Aguarde alguns minutos e tente de novo.</p>", 429);
    }
    const id = randomToken(16);
    const code = pairCode();
    const host = new URL(redirect).hostname;
    this.pairs.set(id, { code, client_id: p.get("client_id"), redirect_uri: redirect, state: p.get("state"),
      challenge: p.get("code_challenge"), created: Date.now(), status: "waiting" });
    app.send(JSON.stringify({ type: "pair", id, code, client: client.client_name, redirect_host: host }));
    const body = `<p>Confira no Creative AIx, no seu computador, a janela de conexão com este código:</p>
      <p class="code">${escapeHtml(code)}</p>
      <p>Destino: <b>${escapeHtml(host)}</b> · Cliente: <b>${escapeHtml(client.client_name)}</b></p>
      <p id="s">Aguardando aprovação no app…</p>
      <script>
        const id = ${JSON.stringify(id)};
        async function poll() {
          const r = await fetch("/authorize/status?id=" + encodeURIComponent(id), { cache: "no-store" });
          const d = await r.json();
          if (d.redirect) { location.replace(d.redirect); return; }
          if (d.status === "denied" || d.status === "expired") { document.getElementById("s").textContent = d.status === "denied" ? "Conexão recusada no app." : "O prazo acabou; tente de novo."; return; }
          setTimeout(poll, 1500);
        }
        poll();
      </script>`;
    return this.page("Conectar ao Creative AIx", body, 200);
  }

  async pairStatus(url) {
    this.prunePairs();
    const pair = this.pairs.get(url.searchParams.get("id") || "");
    if (!pair) return json({ status: "expired" });
    if (pair.status !== "approved") return json({ status: pair.status });
    this.pairs.delete(url.searchParams.get("id"));
    const code = randomToken(32);
    const codes = (await this.ctx.storage.get("codes")) || {};
    const now = Date.now();
    for (const [k, v] of Object.entries(codes)) if (v.expires < now) delete codes[k];
    codes[await sha256(code)] = { client_id: pair.client_id, redirect_uri: pair.redirect_uri, challenge: pair.challenge,
      expires: now + CODE_TTL_S * 1000 };
    await this.ctx.storage.put("codes", codes);
    const target = new URL(pair.redirect_uri);
    target.searchParams.set("code", code);
    if (pair.state) target.searchParams.set("state", pair.state);
    target.searchParams.set("iss", url.origin);                       // RFC 9207 (exigido pelo ChatGPT)
    return json({ status: "approved", redirect: target.toString() });
  }

  prunePairs() {
    const now = Date.now();
    for (const [id, pair] of this.pairs) {
      if (now - pair.created > PAIR_TTL_S * 1000) this.pairs.delete(id);
    }
  }

  backWithError(redirect, state, error, issuer) {
    const target = new URL(redirect);
    target.searchParams.set("error", error);
    if (state) target.searchParams.set("state", state);
    if (issuer) target.searchParams.set("iss", issuer);
    return Response.redirect(target.toString(), 302);
  }

  page(title, body, status) {
    const html = `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
      <title>${escapeHtml(title)}</title><style>body{font:16px system-ui;max-width:520px;margin:12vh auto;padding:0 20px;color:#222}
      .code{font:700 34px ui-monospace,monospace;letter-spacing:4px;margin:18px 0}</style>
      <h1>${escapeHtml(title)}</h1>${body}</html>`;
    return new Response(html, { status, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store",
      "x-frame-options": "DENY", "referrer-policy": "no-referrer" } });
  }

  async token(request) {
    const form = new URLSearchParams(await request.text());
    const grant = form.get("grant_type");
    const tokens = (await this.ctx.storage.get("tokens")) || {};
    const now = Date.now();
    for (const [k, v] of Object.entries(tokens)) if (v.expires < now) delete tokens[k];
    let client_id;
    if (grant === "authorization_code") {
      const codes = (await this.ctx.storage.get("codes")) || {};
      const key = await sha256(form.get("code") || "");
      const entry = codes[key];
      delete codes[key];
      await this.ctx.storage.put("codes", codes);
      if (!entry || entry.expires < now) return oauthError("invalid_grant", "Código inválido ou expirado.");
      if (entry.client_id !== form.get("client_id") || entry.redirect_uri !== form.get("redirect_uri")) {
        return oauthError("invalid_grant", "Cliente ou destino diferente do autorizado.");
      }
      if ((await sha256(form.get("code_verifier") || "")) !== entry.challenge) {
        return oauthError("invalid_grant", "PKCE não confere.");
      }
      client_id = entry.client_id;
    } else if (grant === "refresh_token") {
      const key = "r:" + (await sha256(form.get("refresh_token") || ""));
      const entry = tokens[key];
      if (!entry || entry.client_id !== form.get("client_id")) {
        delete tokens[key];
        await this.ctx.storage.put("tokens", tokens);
        return oauthError("invalid_grant", "Renovação inválida ou expirada.");
      }
      // A resposta pode se perder na rede: o token trocado ainda vale por um instante, sem estender o prazo
      if (!entry.rotated) tokens[key] = { client_id: entry.client_id, expires: now + REFRESH_GRACE_S * 1000, rotated: true };
      client_id = entry.client_id;
    } else {
      return oauthError("unsupported_grant_type", "Use authorization_code ou refresh_token.");
    }
    const access = randomToken(32);
    const refresh = randomToken(32);
    tokens["a:" + (await sha256(access))] = { client_id, expires: now + ACCESS_TTL_S * 1000 };
    tokens["r:" + (await sha256(refresh))] = { client_id, expires: now + REFRESH_TTL_S * 1000 };
    await this.ctx.storage.put("tokens", tokens);
    return json({ access_token: access, token_type: "Bearer", expires_in: ACCESS_TTL_S, refresh_token: refresh, scope: "mcp" });
  }

  async revoke(request) {
    const form = new URLSearchParams(await request.text());
    const hash = await sha256(form.get("token") || "");
    const tokens = (await this.ctx.storage.get("tokens")) || {};
    delete tokens["a:" + hash];
    delete tokens["r:" + hash];
    await this.ctx.storage.put("tokens", tokens);
    return new Response(null, { status: 200 });
  }

  async revokeAll() {
    await this.ctx.storage.put("tokens", {});
    await this.ctx.storage.put("codes", {});
  }

  async authorized(request) {
    const header = request.headers.get("Authorization") || "";
    if (!header.startsWith("Bearer ")) return false;
    const tokens = (await this.ctx.storage.get("tokens")) || {};
    const entry = tokens["a:" + (await sha256(header.slice(7)))];
    return Boolean(entry && entry.expires > Date.now());
  }

  // ── MCP ───────────────────────────────────────────────────────────
  async mcp(request, origin) {
    if (!(await this.authorized(request))) {
      return json({ error: "invalid_token" }, 401, {
        "WWW-Authenticate": `Bearer resource_metadata="${origin}/.well-known/oauth-protected-resource"`,
      });
    }
    if (request.method === "GET") return json({ error: "Use POST; o relé não abre fluxo SSE." }, 405, { allow: "POST" });
    if (request.method === "DELETE") return new Response(null, { status: 405, headers: { allow: "POST" } });
    if (request.method !== "POST") return json({ error: "method_not_allowed" }, 405);
    const text = await request.text();
    if (!text || text.length > MAX_BODY) return json({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Mensagem vazia ou grande demais." } }, 413);
    let message;
    try {
      message = JSON.parse(text);
    } catch {
      return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON inválido." } }, 400);
    }
    if (!message || typeof message !== "object" || Array.isArray(message)) {
      return json({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Lotes não são aceitos." } }, 400);
    }
    if (message.id === undefined || message.id === null) return new Response(null, { status: 202 });
    const app = this.appSocket();
    if (!app) return json(await this.offline(message));
    const id = randomToken(12);
    const reply = await new Promise((resolve) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        resolve(null);
      }, RPC_TIMEOUT_MS);
      this.pending.set(id, { resolve, timer });
      try {
        app.send(JSON.stringify({ type: "rpc", id, message }));
      } catch {
        clearTimeout(timer);
        this.pending.delete(id);
        resolve(null);
      }
    });
    if (!reply) {
      if (message.method !== "tools/call") return json(await this.offline(message));
      return json({ jsonrpc: "2.0", id: message.id, error: { code: -32001, message: "O app não respondeu a tempo; a "
        + "ação pode ou não ter sido feita. Confira com task_result antes de repetir." } });
    }
    await this.remember(message.method, reply);
    return json(reply);
  }

  /** App fechado: o aperto de mão continua valendo (o cliente não descarta a autorização) e a chamada explica. */
  async offline(message) {
    const ok = (result) => ({ jsonrpc: "2.0", id: message.id, result });
    const catalog = (await this.ctx.storage.get("catalog")) || {};
    if (message.method === "initialize") {
      const base = catalog.initialize || { protocolVersion: PROTOCOLS.at(-1),
        capabilities: { tools: { listChanged: false } }, serverInfo: { name: "Creative AIx", version: "0" } };
      const asked = message.params?.protocolVersion;
      return ok({ ...base, protocolVersion: PROTOCOLS.includes(asked) ? asked : base.protocolVersion });
    }
    if (message.method === "ping") return ok({});
    if (message.method === "tools/list") return ok(catalog["tools/list"] || { tools: [] });
    if (message.method === "tools/call") return ok({ content: [{ type: "text", text: OFFLINE }], isError: true });
    return { jsonrpc: "2.0", id: message.id, error: { code: -32000, message: OFFLINE } };
  }

  async remember(method, reply) {
    if ((method !== "initialize" && method !== "tools/list") || !reply.result) return;
    const catalog = (await this.ctx.storage.get("catalog")) || {};
    if (JSON.stringify(catalog[method]) === JSON.stringify(reply.result)) return;
    catalog[method] = reply.result;
    await this.ctx.storage.put("catalog", catalog);
  }
}
