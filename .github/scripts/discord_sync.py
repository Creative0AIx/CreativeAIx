#!/usr/bin/env python3
"""Publica no Discord o que mudou no repositorio (usado pelo workflow discord-sync.yml).

Somente biblioteca padrao. Le os webhooks do segredo DISCORD_WEBHOOKS (JSON):
  {"commits": "<url>", "changelog": "<url>", "status": "<url>", "releases": "<url>"}

Modos (evento -> acao):
  schedule / workflow_dispatch(modo=commits)   resumo dos commits desde a ultima execucao agendada bem-sucedida
  push                                         linhas novas do CHANGELOG.md e, se um relatorio executivo mudou, o status
  release                                      nova release
  workflow_dispatch(modo=status|changelog)     republica o status ou a secao [Unreleased] agora

Texto de commit e de release e dado nao confiavel: vai so como texto de embed, com mencoes desativadas,
e nunca passa por shell. Nenhum URL de webhook e impresso.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

BLUE = 0x1349C3
REPO = os.environ.get("GITHUB_REPOSITORY", "")
SERVER = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
EVENT = os.environ.get("GITHUB_EVENT_NAME", "")
DRY = os.environ.get("DRY_RUN") == "1"
ICON = {"VERIFIED": "✅", "INTEGRATED": "🟢", "PARTIAL": "🟡", "BLOCKED": "🔴"}


KEYS = ("commits", "changelog", "status", "releases")


def fail(msg):
    print(f"::error::{msg}")
    sys.exit(1)


def load_hooks():
    raw = os.environ.get("DISCORD_WEBHOOKS", "").strip()
    if not raw:
        print("::notice::DISCORD_WEBHOOKS ausente; nada a publicar (normal em forks).")
        sys.exit(0)
    try:
        hooks = json.loads(raw)
    except ValueError as e:
        fail(f"O segredo DISCORD_WEBHOOKS não é um JSON válido ({type(e).__name__}, posição {getattr(e, 'pos', '?')}). "
             f"Esperado: um objeto com as chaves {', '.join(KEYS)}.")
    if not isinstance(hooks, dict):
        fail(f"O segredo DISCORD_WEBHOOKS deve ser um objeto JSON, mas é do tipo {type(hooks).__name__}.")
    missing = [k for k in KEYS if k not in hooks]
    if missing:
        fail(f"Faltam chaves no segredo DISCORD_WEBHOOKS: {', '.join(missing)}. Chaves encontradas: {', '.join(map(str, hooks))}.")
    bad = [k for k in KEYS if not str(hooks[k]).startswith("https://discord.com/api/webhooks/")]
    if bad:
        fail(f"Valor inválido (não é uma URL de webhook do Discord) nas chaves: {', '.join(bad)}.")
    for url in hooks.values():
        print(f"::add-mask::{url}")  # valores de um JSON nao sao mascarados automaticamente
    return hooks


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def event_payload():
    p = os.environ.get("GITHUB_EVENT_PATH")
    return json.load(open(p, encoding="utf8")) if p and os.path.exists(p) else {}


# ----------------------------------------------------------------------------- Discord
def E(title=None, desc=None, fields=None, url=None, footer=None):
    e = {"color": BLUE}
    if title: e["title"] = title[:256]
    if url: e["url"] = url
    if desc: e["description"] = desc[:4000]
    if fields: e["fields"] = [{"name": n[:256], "value": v[:1024], "inline": False} for n, v in fields]
    e["footer"] = {"text": footer or "Creative AIx · GitHub"}
    return e


def esize(e):
    return (len(e.get("title", "")) + len(e.get("description", "")) + len(e["footer"]["text"])
            + sum(len(f["name"]) + len(f["value"]) for f in e.get("fields", [])))


def groups(embeds):
    cur, tot, out = [], 0, []
    for e in embeds:
        if cur and (tot + esize(e) > 5500 or len(cur) >= 10):
            out.append(cur); cur, tot = [], 0
        cur.append(e); tot += esize(e)
    if cur: out.append(cur)
    return out


def post(url, embeds):
    for grp in groups(embeds):
        payload = {"username": "Creative AIx · GitHub", "embeds": grp, "allowed_mentions": {"parse": []}}
        if DRY:
            print(f"[dry-run] {len(grp)} embed(s), {sum(esize(e) for e in grp)} caracteres")
            continue
        for _ in range(5):
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf8"), method="POST",
                                         headers={"Content-Type": "application/json", "User-Agent": "creative-aix-github-sync"})
            try:
                urllib.request.urlopen(req, timeout=30).read()
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    time.sleep(float(json.loads(e.read() or b"{}").get("retry_after", 2)) + 0.5)
                    continue
                detail = e.read().decode("utf8", "replace")[:300]
                fail(f"O Discord recusou a publicação (HTTP {e.code}): {detail}")  # a URL do webhook nunca e impressa
        else:
            fail("O Discord manteve o limite de requisições após 5 tentativas; a publicação não foi concluída.")
        time.sleep(0.7)


# ----------------------------------------------------------------------------- commits
def last_digest_sha():
    """SHA da main na ultima execucao bem-sucedida que publicou o resumo (agendada ou manual 'commits').
    O titulo da execucao (run-name no workflow) diz o que ela publicou."""
    if os.environ.get("BASE_SHA"):  # so para testes locais
        return os.environ["BASE_SHA"]
    token, wf = os.environ.get("GITHUB_TOKEN"), os.environ.get("WORKFLOW_FILE", "discord-sync.yml")
    if not token or not REPO:
        return None
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/runs?status=success&per_page=50",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "creative-aix-github-sync"})
        for run in json.load(urllib.request.urlopen(req, timeout=30)).get("workflow_runs", []):
            if (run.get("display_title") or "").endswith(("· schedule", "· commits")):
                return run["head_sha"]
    except Exception:
        pass
    return None


def is_ancestor(sha):
    return subprocess.run(["git", "merge-base", "--is-ancestor", sha, "HEAD"], capture_output=True).returncode == 0


MAX_COMMITS = 120


def commits_digest(hooks):
    fmt = "--pretty=format:%H%x1f%s%x1f%cI"
    hours = os.environ.get("HOURS", "").strip()
    base = None if hours.isdigit() else last_digest_sha()
    if base and is_ancestor(base):
        # tudo o que entrou na main desde o ultimo resumo, mesmo commits antigos trazidos por um merge
        out, how = git("log", fmt, f"{base}..HEAD").strip(), f"desde {base[:7]}"
    else:
        h = int(hours) if hours.isdigit() else 24
        since = (datetime.now(timezone.utc) - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        out, how = git("log", f"--since={since}", fmt, "HEAD").strip(), f"nas últimas {h} h"
    rows = [l.split("\x1f") for l in out.splitlines() if l]
    if not rows:
        print("sem commits novos", how); return
    total, rows = len(rows), rows[:MAX_COMMITS]
    head = git("rev-parse", "--short", "HEAD").strip()
    days = {}
    for sha, subj, when in rows:
        days.setdefault(when[:10], []).append(f"[`{sha[:7]}`]({SERVER}/{REPO}/commit/{sha}) {subj[:110]}")
    foot = f"main @ {head} · {total} commit(s)"
    embeds = []
    for d, lines in sorted(days.items(), reverse=True):
        title, cur, n = f"Atualizações de {d[8:]}/{d[5:7]}/{d[:4]}", [], 0
        for ln in lines:
            if cur and n + len(ln) + 1 > 3800:
                embeds.append(E(title + " (cont.)" if embeds and embeds[-1]["title"].startswith(title) else title, "\n".join(cur), footer=foot))
                cur, n = [], 0
            cur.append(ln); n += len(ln) + 1
        if cur:
            embeds.append(E(title + (" (cont.)" if embeds and embeds[-1]["title"].startswith(title) else ""), "\n".join(cur), footer=foot))
    if total > MAX_COMMITS:
        embeds.append(E(None, f"… e mais {total - MAX_COMMITS} commits mais antigos. [Ver todos]({SERVER}/{REPO}/commits/main)", footer=foot))
    post(hooks["commits"], embeds)
    print(f"{len(rows)} de {total} commits publicados ({how})")


# ----------------------------------------------------------------------------- changelog
def bullet(it):
    it = re.sub(r"\s+", " ", it).strip()
    m = re.match(r"\*\*(.+?)\*\*[.:]?\s*(.*)", it)
    t = f"**{m.group(1)}** {m.group(2)}" if m else it
    return "• " + (t[:170] + "…" if len(t) > 170 else t)


def changelog_diff(hooks, before, after):
    diff = git("diff", "-U0", before, after, "--", "CHANGELOG.md")
    added = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
    items = [l[2:] for l in added if l.startswith("- ")]
    if not items:
        print("CHANGELOG.md mudou, sem itens novos"); return
    lines = [bullet(i) for i in items[:15]]
    if len(items) > 15:
        lines.append(f"• … e mais {len(items) - 15} itens no [CHANGELOG]({SERVER}/{REPO}/blob/main/CHANGELOG.md)")
    post(hooks["changelog"], [E("Changelog · novidades", "\n".join(lines), footer=f"main @ {after[:7]}")])
    print(f"{len(items)} itens do changelog publicados")


def changelog_unreleased(hooks):
    cl = open("CHANGELOG.md", encoding="utf8").read()
    unrel = cl.split("## [Unreleased]")[1].split("\n## [")[0]
    embeds = []
    for sec in re.split(r"\n### ", "\n" + unrel)[1:]:
        title, _, body = sec.partition("\n")
        items = [b for b in re.split(r"\n- ", "\n" + body) if b.strip()]
        lines = [bullet(i) for i in items[:12]]
        if len(items) > 12:
            lines.append(f"• … e mais {len(items) - 12} itens no [CHANGELOG]({SERVER}/{REPO}/blob/main/CHANGELOG.md)")
        embeds.append(E(f"Changelog · {title.strip()}", "\n".join(lines)))
    post(hooks["changelog"], embeds[:8])
    print("secao Unreleased publicada")


# ----------------------------------------------------------------------------- status
def fit_fields(name, lines, limit=1000):
    out, cur = [], ""
    for ln in lines:
        if cur and len(cur) + len(ln) + 1 > limit:
            out.append(cur); cur = ""
        cur += ("\n" if cur else "") + ln
    if cur: out.append(cur)
    return [(name if i == 0 else name + " (cont.)", v) for i, v in enumerate(out)]


def status_report(hooks):
    files = sorted(f for f in os.listdir("docs/architecture") if f.startswith("relatorio-executivo") and f.endswith(".md"))
    if not files:
        print("nenhum relatorio executivo encontrado"); return
    name = files[-1]
    rep = open(f"docs/architecture/{name}", encoding="utf8").read()
    sec1 = rep.split("## 1.")[1].split("## 2.")[0]
    ind = [tuple(c.strip() for c in l.strip("|").split("|")[:2]) for l in sec1.splitlines()
           if l.startswith("|") and not l.startswith("| ---") and not l.startswith("| Indicador")]
    rows = [[c.strip() for c in l.strip("|").split("|")] for l in rep.splitlines() if re.match(r"^\|\s*\d+\s*\|", l)]
    by = {}
    for r in rows:
        if len(r) >= 5:
            st = r[2].split("(")[0].split("/")[0].strip().replace("*", "")
            by.setdefault(st, []).append(f"{ICON.get(st, '•')} **{r[1]}**: {r[4][:180]}")
    foot = f"main @ {git('rev-parse', '--short', 'HEAD').strip()}"
    head = E("Status do sistema",
             f"Retrato extraído de [{name}]({SERVER}/{REPO}/blob/main/docs/architecture/{name}). ✅ verificado no escopo declarado · "
             f"🟢 integrado · 🟡 parcial · 🔴 bloqueado por recurso externo. Em cada linha: a lacuna principal.",
             [("Indicadores", "\n".join(f"**{a}:** {b}" for a, b in ind)[:1000])], footer=foot)
    embeds, cur = [head], []
    for st in ("VERIFIED", "INTEGRATED", "PARTIAL", "BLOCKED"):
        if st in by:
            cur += fit_fields(f"{ICON[st]} {st} ({len(by[st])})", by[st])
    chunk = []
    for f in cur:
        chunk.append(f)
        if sum(len(a) + len(b) for a, b in chunk) > 3500:
            embeds.append(E(None, None, chunk, footer=foot)); chunk = []
    if chunk: embeds.append(E(None, None, chunk, footer=foot))
    post(hooks["status"], embeds)
    print("status publicado a partir de", name)


# ----------------------------------------------------------------------------- release
def release(hooks, payload):
    r = payload.get("release") or {}
    if not r:
        return
    tag = r.get("tag_name", "?")
    flag = " (pré-release)" if r.get("prerelease") else ""
    post(hooks["releases"], [E(f"Release {tag}{flag}", (r.get("body") or r.get("name") or "")[:3500], url=r.get("html_url"))])
    print("release", tag, "publicada")


def main():
    hooks = load_hooks()
    payload = event_payload()
    mode = (payload.get("inputs") or {}).get("modo") or os.environ.get("MODO", "")
    if EVENT == "release":
        release(hooks, payload)
    elif EVENT == "push":
        before, after = payload.get("before", ""), payload.get("after", "")
        if not before or set(before) == {"0"}:
            print("push sem commit anterior; ignorado"); return
        changed = git("diff", "--name-only", before, after).split()
        if "CHANGELOG.md" in changed:
            changelog_diff(hooks, before, after)
        if any(re.match(r"docs/architecture/relatorio-executivo.*\.md$", f) for f in changed):
            status_report(hooks)
    elif EVENT == "workflow_dispatch" and mode == "status":
        status_report(hooks)
    elif EVENT == "workflow_dispatch" and mode == "changelog":
        changelog_unreleased(hooks)
    else:  # schedule, workflow_dispatch(commits) e testes locais
        commits_digest(hooks)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # mensagem curta e sem dados sensiveis
        fail(f"Falha inesperada: {type(exc).__name__}: {str(exc)[:200]}")
