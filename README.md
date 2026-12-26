# Creative AIx

![Creative AIx — Você é o criador.](docs/images/creative-aix-banner.webp)

Windows desktop assistant that turns natural-language requests into planned, policy-checked actions on the
desktop, the browser, files, spreadsheets and code, with a local, editable knowledge vault. It runs on a small
local model by default, so it can be tried without any paid API. The interface and the requests are in
Brazilian Portuguese.

[![Baixar o Creative AIx](https://img.shields.io/badge/Baixar_%2F_Download-Windows_(ZIP)-0A84FF?style=for-the-badge&logo=windows11&logoColor=white)](https://github.com/Creative0AIx/CreativeAIx/archive/refs/heads/main.zip)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform: Windows 10/11](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0A84FF)
![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB)
[![CI](https://github.com/Creative0AIx/CreativeAIx/actions/workflows/ci.yml/badge.svg)](https://github.com/Creative0AIx/CreativeAIx/actions/workflows/ci.yml)

## Baixar e usar

1. Instale o [Python 3.11](https://www.python.org/downloads/release/python-3119/) e marque **Add python.exe to PATH**.
2. Instale o [Ollama](https://ollama.com/download/windows). É nele que roda o modelo do seu computador, sem chave
   paga.
3. Baixe o **[ZIP do projeto](https://github.com/Creative0AIx/CreativeAIx/archive/refs/heads/main.zip)**. Antes de
   extrair, clique nele com o botão direito, abra **Propriedades** e marque **Desbloquear**, se aparecer.
4. Extraia em uma pasta sua, como Documentos (não use `AppData`), e dê dois cliques em **`iniciar.cmd`**.

Na primeira vez ele instala as dependências, cria um atalho na Área de Trabalho e pergunta se pode baixar o modelo
local (3,3 GB). Nas próximas, abre direto. Precisa de internet na instalação e de uns 5 GB livres em disco.

**In English:** install Python 3.11 and Ollama, download and extract the ZIP, then double-click `iniciar.cmd`.

### O que pedir primeiro

- `que dia é hoje?` (responde, sem agir)
- `crie uma pasta chamada Testes na área de trabalho`, depois `desfaz`
- `desenvolve um jogo de adivinhar número em python`
- `monte uma planilha de gastos: aluguel 1200, mercado 650, internet 100`

The app acts on your real computer with your Windows permissions. For a first test, use a folder and files you
do not care about.

**What to expect from the local model:** routing, files, spreadsheets and short answers are its strong side.
Generated code is written and checked (missing files, names never imported) but **not executed**, so a program
can still fail when you run it. A project usually takes from half a minute to two minutes; when the small model
gets stuck repeating itself, the app cuts the answer and redoes what is missing, which can take three or four.

Hotkeys: `Ctrl+Alt+V` voice, `Ctrl+Alt+X` stop from any app, `Alt+Space` quick entry, `Ctrl+K` search.

## Choose who thinks

| | Local model (default, free) | Anthropic API (optional, paid) |
| --- | --- | --- |
| Setup | [Ollama](https://ollama.com/download) and `ollama pull qwen3.5:4b-q4_K_M` (3.3 GB) | copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY` |
| In the chat selector | **Agentes da plataforma** | pick an API model |
| Data | stays on your computer | sent to the provider you picked |
| Hardware | developed on a GPU with 6 GB of memory; on CPU it works but is much slower | any |

On a smaller GPU, set `chat.platform_model` in `config.yaml` to `ollama:qwen3.5:2b-q4_K_M` (1.9 GB). The app
starts Ollama if it is closed. The selector also offers an MCP connection and your Claude Code / Codex
subscription.

## How it works

1. **Maestro** reads the request and the conversation, retrieves matching vault notes and plans the steps.
2. Deterministic **acceptance policies** (Python, not prompts) validate the plan before anything runs.
3. Domain agents (Desktop, Web, Data, Code, File, Claude Code / Codex) execute: deterministic routine first,
   Windows UI Automation second, vision only as a fallback.
4. Every step is verified and recorded; the outcome goes back to the vault as lessons and procedures you approve.

Who does the thinking depends on the chat selector: the local model (platform agents), an API model that plans
while the agents execute, an MCP connection, or your Claude Code / Codex subscription.

## Architecture

```
Qt window (PySide6)                                   python.exe
 ├─ QtWebEngine view  ── React UI (ui/dist) ──┐
 ├─ mini chat view    ── React UI ────────────┤ ws://127.0.0.1 (per-run token, JSON-RPC 2.0)
 └─ WindowMode, global hotkeys, voice         │
                                              ▼
                    desktop/server.py ─► BridgeCore ─► Controller ─► Maestro ─► agents ─► core
                                                                       │
                                                       vault/ (factory) + Documents/Creative AIx (personal)
```

- The UI runs inside signed processes (`python.exe`, `QtWebEngineProcess.exe`), so it works with Windows
  Smart App Control on.
- One contract for every UI: the Bridge methods and signals, frozen in
  `app/tests/fixtures/bridge_contract.txt` and generated to TypeScript in `ui/src/lib/contract.gen.ts`.
- Design tokens live in `app/design/theme.json` and are generated to `ui/src/styles/tokens.css` (AA contrast checked in CI).
- `python app/main.py` is the only way to start the app. Details: [docs/architecture/overview.md](docs/architecture/overview.md).

## Repository

| Path | Contents |
| --- | --- |
| `iniciar.cmd` | One click: installs on the first run, then opens the app |
| `app/` | Python application: `core/`, `agents/`, `desktop/` (host, server, bridge), `tests/`, `scripts/` |
| `ui/` | React + TypeScript + Tailwind UI; `dist/` is the built UI the app loads |
| `vault/` | Factory knowledge vault (Obsidian): rules, policies, skills, playbooks, speech lexicon |
| `docs/` | Architecture, security review and research reports |
| `relay/` | Optional relay for the remote MCP connector |
| `scripts/` | Setup and release scripts |
| `config.yaml` | Models, voice, UI shell, brain and privacy settings |

## Development

```powershell
git clone https://github.com/Creative0AIx/CreativeAIx.git
cd CreativeAIx
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
.\.venv\Scripts\python.exe app\main.py
```

`setup.ps1` accepts `-NoShortcuts` and `-SkipModel`. Node.js 22 is only needed to rebuild the interface:

```powershell
cd ui
npm ci
npm run dev          # http://127.0.0.1:1420/?demo  (fake core, no Python)
npm run build        # updates ui/dist, loaded by the desktop app
```

| Check | Command |
| --- | --- |
| Release gate (compile, about 2,200 tests, smoke, vault, UI) | `.\.venv\Scripts\python.exe app\scripts\check_release.py --code-only` |
| UI typecheck, tests, build | `cd ui; npm run typecheck; npm test; npm run build` |
| Local mode with the real local model, simulated executor | `.\.venv\Scripts\python.exe app\scripts\eval_local_brain.py --model qwen3.5:4b-q4_K_M` |
| Real app, every screen captured offscreen | `.\.venv\Scripts\python.exe app\scripts\snapshot_web_ui.py <out-dir>` |
| Generated files in sync | `export_ui_contract.py --check` and `export_theme_tokens.py --check` in `app\scripts` |

The gate calls no model. A few test sets need PowerShell 7.4 or newer
(`winget install Microsoft.PowerShell`); without it they are reported as not proven. Run the gate from a folder
outside `AppData`: the app refuses to read or write documents there.

## Web research

The Web agent can progressively read public pages, examine rendered images/charts, compare sources and retain
text evidence for follow-up questions. Chat tools expose the same reader. Results include per-source coverage,
including pages, visuals or embedded content that remain unread. Search snippets are not treated as page reads.
Multimodal reading requires the optional Playwright package and a prepared Chromium, plus a configured vision
model. Task execution does not install packages or download browsers. See
[multimodal web research](docs/architecture/web-research-multimodal.md) for behavior, costs and tested limits.

## Security

The app acts with the current Windows user's permissions. Plans pass acceptance policies before execution,
tools are scoped per agent, deletions go to the recycle bin, generated code is not run on your computer, and
page or window text is treated as data. The local UI server listens on loopback only, requires a per-run token
and an allowed origin. GUI effect-level authorization is still incomplete: use a dedicated environment.
See [SECURITY.md](SECURITY.md) and [docs/security-review.md](docs/security-review.md).

## License

[MIT](LICENSE). Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).
