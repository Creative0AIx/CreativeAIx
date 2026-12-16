"""Publica o relé MCP (relay/worker.js) na sua conta Cloudflare, em <nome>.<sua-conta>.workers.dev.

    python app/scripts/deploy_relay.py            # publica ou atualiza
    python app/scripts/deploy_relay.py --check    # só confere se o relé publicado responde

Usa a API da Cloudflare direto (sem wrangler nem npm). O token vem de CLOUDFLARE_API_TOKEN (ambiente ou .env na
raiz) e nunca é impresso nem gravado. O segredo de conexão do app com o relé é gerado aqui, enviado como secret
do Worker e guardado só no estado local do app (desktop/mcp_relay.py lê de lá).
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))
API = "https://api.cloudflare.com/client/v4"
WORKER = ROOT / "relay" / "worker.js"
NAME = "mcp"
COMPATIBILITY_DATE = "2025-09-01"


class DeployError(Exception):
    pass


def env_value(name: str) -> str:
    """Variável do ambiente ou do .env da raiz; nunca impressa."""
    value = os.environ.get(name, "")
    if not value:
        env = ROOT / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8-sig").splitlines():
                key, _, raw = line.partition("=")
                if key.strip() == name:
                    value = raw.strip().strip('"').strip("'")
    return value


# Textos públicos do relé (opcionais): contato nas páginas e token de verificação de domínio da OpenAI
PUBLIC_VARS = ("RELAY_SUPPORT_CONTACT", "RELAY_OPENAI_APPS_CHALLENGE")


def api_token() -> str:
    token = env_value("CLOUDFLARE_API_TOKEN")
    if not token:
        raise DeployError("Coloque o token em CLOUDFLARE_API_TOKEN no .env da raiz do projeto.")
    return token


def call(token: str, method: str, path: str, body: bytes | None = None, content_type: str = "application/json") -> dict:
    request = urllib.request.Request(API + path, data=body, method=method,
                                     headers={"Authorization": "Bearer " + token, "Content-Type": content_type})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            data = json.loads(error.read().decode("utf-8"))
        except ValueError:
            raise DeployError(f"Cloudflare respondeu HTTP {error.code} em {path}.") from None
    if not data.get("success"):
        messages = "; ".join(f"{e.get('code')}: {e.get('message')}" for e in data.get("errors") or [])
        raise DeployError(f"Cloudflare recusou {method} {path}: {messages or 'sem detalhe'}")
    return data


def multipart(metadata: dict, source: str) -> tuple[bytes, str]:
    boundary = "caix" + secrets.token_hex(12)
    parts = [
        (f'Content-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n'
         + json.dumps(metadata)).encode("utf-8"),
        (f'Content-Disposition: form-data; name="worker.js"; filename="worker.js"\r\n'
         f'Content-Type: application/javascript+module\r\n\r\n').encode("utf-8") + source.encode("utf-8"),
    ]
    body = b"".join(b"--" + boundary.encode() + b"\r\n" + part + b"\r\n" for part in parts) + b"--" + boundary.encode() + b"--\r\n"
    return body, "multipart/form-data; boundary=" + boundary


def account_id(token: str) -> str:
    chosen = env_value("CLOUDFLARE_ACCOUNT_ID")          # ambiente ou .env, como o token
    if chosen:
        return chosen
    accounts = call(token, "GET", "/accounts")["result"]
    if len(accounts) != 1:
        raise DeployError("O token vê " + str(len(accounts)) + " contas; defina CLOUDFLARE_ACCOUNT_ID no .env.")
    return accounts[0]["id"]


def relay_secret() -> str:
    from desktop.mcp_relay import load_settings
    current = load_settings()
    return current["secret"] if current else secrets.token_urlsafe(48)


def save_settings(url: str, secret: str) -> Path:
    from desktop.mcp_relay import relay_file
    path = relay_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"url": url, "secret": secret}), encoding="utf-8")
    os.replace(temporary, path)
    return path


def deploy() -> str:
    token = api_token()
    account = account_id(token)
    secret = relay_secret()
    metadata = {
        "main_module": "worker.js",
        "compatibility_date": COMPATIBILITY_DATE,
        "bindings": [{"type": "durable_object_namespace", "name": "RELAY", "class_name": "Relay"},
                     {"type": "secret_text", "name": "RELAY_SECRET", "text": secret},
                     *({"type": "plain_text", "name": name.removeprefix("RELAY_"), "text": env_value(name)[:500]}
                       for name in PUBLIC_VARS if env_value(name))],
        "migrations": {"new_tag": "v1", "new_sqlite_classes": ["Relay"]},
        "observability": {"enabled": False},
    }
    source = WORKER.read_text(encoding="utf-8")
    path = f"/accounts/{account}/workers/scripts/{NAME}"
    try:
        body, kind = multipart(metadata, source)
        call(token, "PUT", path, body, kind)
    except DeployError as error:
        if "migration" not in str(error).lower() and "tag" not in str(error).lower():
            raise
        metadata.pop("migrations")                 # já migrado numa publicação anterior
        body, kind = multipart(metadata, source)
        call(token, "PUT", path, body, kind)
    if not call(token, "GET", path + "/subdomain")["result"].get("enabled"):
        try:
            call(token, "POST", path + "/subdomain", json.dumps({"enabled": True}).encode())
        except DeployError:
            # Alguns tokens publicam o Worker mas não podem ligar a rota workers.dev (a API responde 10013).
            print(f"Ligue o endereço no painel: Workers & Pages > {NAME} > Settings > Domains & Routes > "
                  "workers.dev > Enable. Depois rode este script com --check.")
    subdomain = call(token, "GET", f"/accounts/{account}/workers/subdomain")["result"].get("subdomain")
    if not subdomain:
        raise DeployError("A conta não tem subdomínio workers.dev; crie um em Workers & Pages no painel da Cloudflare.")
    url = f"https://{NAME}.{subdomain}.workers.dev"
    save_settings(url, secret)
    return url


def check(url: str) -> bool:
    try:
        request = urllib.request.Request(url + "/.well-known/oauth-authorization-server",
                                         headers={"User-Agent": "CreativeAIx-relay/1.0"})   # o UA padrão do Python é bloqueado (1010)
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8")).get("issuer") == url
    except (OSError, ValueError):
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args(argv)
    try:
        if options.check:
            from desktop.mcp_relay import load_settings
            settings = load_settings()
            if settings is None:
                raise DeployError("Relé ainda não publicado.")
            url = settings["url"]
        else:
            url = deploy()
            print("Relé publicado.")
    except DeployError as error:
        print("Falhou:", error)
        return 1
    import time
    for _ in range(10):
        if check(url):
            break
        time.sleep(3)
    else:
        print(f"{url} ainda não responde (a publicação pode levar alguns segundos).")
        return 1
    print(f"Relé respondendo. URL do conector: {url}/mcp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
