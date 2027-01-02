# Repository security review

> Historical review below. For the current implementation and executed release checks,
> see [production readiness](research/production-readiness.md) and [SECURITY.md](../SECURITY.md).
> Historical credential revocation remains unconfirmed; source-code hardening does not revoke credentials.

Review date: 2026-09-28. Baseline: commit `b614c94`; documentation and privacy changes were assessed in the working tree.

## Scope and method

The review inspected tracked files, Git exclusions, reachable historical blobs, attached screenshots and the current execution architecture. Pattern searches covered credential formats, email addresses, personal workstation paths and selected personal identifiers. Historical scanning also compared blobs against selected current local secret values without displaying those values. It examined 1,770 reachable blobs at the baseline.

This is a bounded source review, not penetration testing or a guarantee that every secret or personal identifier has been found. Credential validity, remote forks/caches, provider logs, authenticated application state and dependency vulnerability databases were not assessed.

## Findings

| Priority | Finding | Evidence / status |
| --- | --- | --- |
| High | Apparent credentials remain in Git history | Two historical `.env` blobs contained a provider-key format and application secret fields without placeholder markers. Validity is unknown. Revocation and coordinated history cleanup remain external actions. |
| High | Generated code executes with user privileges | `core/automation.py` uses `exec(code, g)` with normal builtins and OS modules; command execution uses `shell=True`. No execution sandbox was found. |
| High | Authorization is incomplete at execution time | Domain-level checks exist, but generic filesystem handlers can write/delete arbitrary resolved paths. The command denylist covers selected strings and cannot constrain arbitrary generated Python. |
| Medium | Operational records were versioned despite ignore rules | Ten generated HTML reports and three dated vault journals were tracked. They are removed from the index while retained locally, and dated journals now have an ignore rule. Prior commits remain reachable. |
| Medium | Sensitive data can persist locally and leave through model context | History retains requests/artifact paths; action logs retain parameter excerpts; capture/model paths can include screen data. Redaction is partial and local storage is not encrypted. |
| Medium | Prompt-injection controls have limited coverage | Page content reaches model context. ContentGuard uses a keyword pattern for selected read actions; browser-pilot instructions do not establish runtime authorization. |
| Medium | Dependencies and automatic installation are not integrity-locked | Requirements include ranges/unpinned packages. Generated-code imports can trigger pip installation without hashes. No dependency vulnerability scan was performed. |
| Medium | Cancellation does not isolate running code | The controller checks run tokens between operations; already executing in-process Python is not forcibly terminated. |
| Medium | Simulation is not enforced centrally | The dispatcher calls handlers even with `dry_run=True`; generic filesystem handlers such as create, write and delete do not all check that flag. Simulation cannot guarantee an unchanged filesystem. |

## Changes included in this review

- Replace the restrictive license with the standard MIT text requested by the owner and align contribution terms.
- Remove the personal contact email from contribution documentation. Keep intentional public copyright attribution and existing author credits.
- Stop tracking generated reports and dated journals without deleting local copies.
- Ignore dated vault journals and legacy learned-route data; repair a malformed glob that broke ripgrep searches.
- Use an explicit non-secret placeholder in `.env.example`.
- Add supplied screenshots as local documentation assets. No credentials, contact details or private workstation paths were visible; the UI screenshot includes generic recent-task labels.
- Document current architectural controls and their limits without claiming a production security guarantee.

## Remaining remediation

1. Revoke or replace historical provider credentials and application secrets; verify provider-side usage. No rotation was performed by this review.
2. Decide whether to rewrite shared history and coordinate a cleanup procedure. No history rewrite or force-push was performed.
3. Introduce an isolated execution worker, restricted capabilities and action-level authorization before expanding autonomous execution.
4. Add stronger data minimization/redaction and explicit retention controls for history, logs, captures and model context.
5. Establish dependency locking, integrity checks and repeatable vulnerability scans.

The MIT text is based on the [Open Source Initiative license reference](https://opensource.org/license/mit). Security references and reporting guidance are in [SECURITY.md](../SECURITY.md).

## Update — 2026-10-07

Re-checked at commit `84bd85d` plus the repository cleanup that followed.

- **Still open (High) at that date; see the 2026-12-07 re-audit below:** the two historical `.env` blobs still contain Anthropic key formats in reachable history. The key currently configured locally is **not** one of them. The historical keys must be revoked in the Anthropic console; rewriting history is optional and needs coordination with collaborators, because forks and caches keep copies.
- **Fixed since the baseline:**
  - `open_path` refuses network/UNC and `file:` paths before touching them, which prevents NTLM hash leakage.
  - The executable-extension blocklist was expanded (`.msc`, `.jar`, `.url`, `.chm`, `.appinstaller`, `.settingcontent-ms`, disk images, `.dll`).
  - The Start-menu fallback refuses names containing paths, arguments or shell symbols.
  - Voice understanding and conversation resolution treat page/window text as data.

  Negative tests: `test_security_guards_round4` in the smoke suite.
- **Hygiene:**
  - Empty vault notes and IDE settings were removed from version control.
  - Local marketing material is ignored.
  - CI fails if a `.env`, `.pem` or `.key` file is tracked.

## Update — 2026-12-07: capability and risk matrix

Re-checked on branch `desenvolvimento`. Every effect passes `AutomationEngine.execute`, which calls `action_policy.authorize`
with the agent of the node (never one chosen by the model) and the user's original request. Arbitrary execution
(`run_python`, `run_command`, `pip_install`) is rejected there for every agent.

| Agent | Tools | Effect class | Boundary controls | Independent verifier | Residual risk |
|---|---|---|---|---|---|
| FILE | read/list/find, create_folder, copy/move, write, delete | Local files | Roots from the request only; realpath scope; UNC and `file:` refused; delete needs explicit confirmation; identity checked before delete | Yes (all) | Content of files the user points at is trusted as data only |
| DATA, CODE | create_workbook/document/project, edit/revert_project, source report | Generated artifacts | Declarative renderers only; source report bound to the requested path; managed folders | Yes (all) | Semantic quality is not proven by the verifier |
| WEB | open_url, web_*, browser_* | Navigation, typing in pages | `egress.web_url`: http(s) with host, no credentials; offline mode; typed text checked for send/publish effects (POL-009); read text never goes into a URL (POL-004) | Observation only | Pages may carry prompt injection; outcomes are at most `observed` |
| DESKTOP | open_app/path, type/click/hotkey, UIA, vision | Real UI | Run/Start/terminal hotkeys blocked; `open_path` refuses executables by the extension Windows uses; point and window re-checked before each click; risky effects ask the user | Observation only | Needs a disposable VM for adversarial UI tests |
| EXTCODE | ext_code_task | External coding agent | A folder the user chose, never the app folder; refused offline | No | Runs a third-party agent; isolation depends on that tool |
| Headless | 9 declarative FILE/DATA/CODE actions | Local files and artifacts | Whole plan validated before effects; structured `{output_path/folder/files_N}` markers re-authorized with the concrete value | Yes (required) | — |
| Providers | AIClient gateway | Paid inference | Budget, admission and cancellation centralized; only `ai_client`, `model_provider` and live voice may open provider connections (`test_provider_boundary`) | — | Live voice has its own per-second quota |

### Historical credentials and CI — re-audit 2026-12-07

Method: every blob reachable from any local ref (branches, `origin/*`, stash, tool checkpoints; 2,301 blobs) and the
locally stored unreachable blobs were scanned for provider-key, token, private-key and secret-assignment formats. The
script printed only format, path, commit and a truncated SHA-256 fingerprint; no value was displayed or copied.

- **The two historical `.env` blobs from the 2026-09-28 review are no longer reachable** from any local ref, and no
  reachable commit touches a `.env` path. Unreachable local objects contain no provider-key format.
- Every provider-key-shaped string still in history is a declared test placeholder (`test_provider_status.py`,
  `test_lab.py`, `test_creator_suggestions.py`, `smoke_code_agent.py`, `snapshot_web_ui.py`). "Secret assignment" hits
  are code constants such as token limits, not credentials.
- **Still required (external, owner only):** revoke the historical Anthropic keys in the provider console and check
  their usage there. Removal from history does not revoke them: GitHub may keep unreferenced objects reachable by SHA,
  and forks, clones and caches may hold copies. No credential was changed and no history was rewritten here.
- CI (`.github/workflows/ci.yml`): `contents: read`, no secrets, no `pull_request_target`. Push to `desenvolvimento`
  now runs the same checks as `main` and `feat/**`. Residual: actions are pinned by version tag, not by commit SHA.

### Fixed in this pass (adversarial tests: `app/tests/test_security_boundaries.py`)

- **Local file read through the browser (High).** `web_new_tab` sent the model's URL straight to Playwright: `file:///…/.ssh/id_rsa`, `javascript:` and `data:` URLs were accepted. `web_goto` accepted `https://user:pass@host`. Both now go through `egress.web_url`, the same rule as `open_url`.
- **Executable hidden by the file name (High).** `programa.exe.`, `programa.exe ` and `programa.exe::$DATA` had a non-executable extension for Python. Windows strips the trailing dot or space and runs the `.exe`. `paths.launch_extension` resolves the name Windows will use, and also follows links. It applies in `open_path`, `open_in_editor`, the chat open tool and the existing-target planner. Alternate data streams are refused.
- **More launchers refused:** `.wsb` (Sandbox with LogonCommand), `.rdp` (sends credentials), `.website`, `.xbap`, `.vsto`, `.psc1`.
- **Host-owned parameters (defense in depth).** A model plan with `_pre_effect_identity`, `_source_request`, `_revert_contract` or similar keys is now rejected by `validate_steps` (POL-008). Before this, the keys were overwritten for some actions only.

## Update — 2026-12-30: step-by-step file and code work, and isolated Python

FILE and CODE now have one more tool, `work_task` (`core/work_loop.py`): the model picks one operation at a time and sees
its result. Every inner operation that changes something or runs a program goes through `action_policy.authorize`, the
scope of the user's request, the second check on disk, the undo record and, for deletion, the on-screen confirmation.
Reads go through `ReadScope`. Text read from files is data.

Corrected on the same day (`in_loop` in `action_policy`, `validate_work` and `reading_roots` in `file_contracts`):

| Gap found | Now |
|---|---|
| Writing text and running Python used the loop's own checks, not `authorize` | Three loop-only actions (`write_file`, `run_code`, `save_result`) are decided by the policy. A plan cannot ask for them |
| An agent limited to some folders could read outside them, and its programs could write there, when the request cited the place | Reading, running and saving stay inside the agent's folders |
| A refused path came back with the names of the files in its folder, for any folder on disk | Names are given only for folders the loop may read, without secret files |
| Stop and the 30-call limit were checked only between model answers | Checked before each tool |

### Search and open inside the loop (2026-12-31)

The loop gained `pesquisar` (public search, two pages read, no model and no paid search service involved) and `abrir`
(opens a file or folder of the request with the Windows default program). `core/tool_registry.py` is now the only list of
file tools; the policy, the plan catalogue and the verifier derive theirs from it, and a card without a check for its
effect is refused at import.

A page or a file can carry text written to steer the model. The code, not the prompt, holds these limits:

| Risk | Control |
|---|---|
| File content leaving through the search text | After any local read, or in a conversation that already has answers, a search may use only the words the person typed. Another word is refused once; if the model insists, the person sees the exact text and decides |
| A page telling the model to change or run something | After a page is read, changing an existing item the person did not name, or running a program, asks the person, once per request |
| Opening something harmful | `abrir` refuses what does not exist, is outside the request, is a web address, or is a program or script |
| A new `.html` carrying file content to a server when it opens | After reading both local content and the web, opening anything but plain text asks the person each time |
| Offline mode, or an agent created without web access | The tool is not offered, and a call to it is refused |

What remains: the search words themselves reach the search engine, and the pages see a visit from this computer. New files
in the folder of the request are created without a question after a search, because that is what was asked for; their
text can repeat something false that a page said, so the answer lists the pages read. A person who answers yes without
reading releases the rest of that request. An instruction planted in a local file, with no page read, can still end up in
an `.html` that the person asked to open.

`run_python`, `run_command` and `pip_install` remain rejected. Python runs only through `core/code_sandbox.py`:

| Control | Enforced by | What it does not cover |
|---|---|---|
| Runs on a copy of the folder; only new or changed files come back, never deletions; undo recorded | The app | Files over the size and count limits are refused |
| Cannot write outside the copy | Windows (low integrity token) | - |
| Time, memory and process limits; ends with the app | Windows (job object) | - |
| No network, no other programs, no reading outside the copy | Python audit hook | A program written to escape the hook could read files the user can read, or use the network |
| Asks once per folder and conversation (`execution.agent_code: ask`) | The app | `on` stops asking; `off` disables it |

Scope changes in the same update (`core/file_contracts.py`):

- Every existing path the person writes in full is in scope, not only the first one. Paths found in files still are not.
- A cited folder or file can be renamed or copied to a free name beside it, or moved into another cited place. Known
  folders (Documents, Desktop and similar) and the top level of the system drive are excluded.
- A cited file can be deleted, still only with the confirmation word in the request and the on-screen confirmation.
  Deleting a whole cited folder stays refused.
- The Windows folder, `AppData` and credential folders are refused even when cited, for reading and for changes.

Key and password files (`.env`, `*.pem` and similar) are never copied. Next hardening step: an AppContainer, so that
network and reads are also denied by Windows.

## Media control and open windows (2026-12-31)

`media` (`play`, `pause`, `next`, `previous`) is a new action of the Desktop agent only, sent through the Windows media
session instead of a toggle key. It takes a command from a fixed list and a part of the player name, never a path, a URL
or text to type. Success is reported only after Windows shows the new state.

Asking to open a program that is already open brings its window forward. A window now counts as the program's when the
process name matches, not only the title. That process name proves nothing about who published the program: another
program with the same file name would match. Clicks and typing keep their own checks and confirmations.

The local helper may no longer replace a request with an earlier one. In voice mode, a fragment of up to four words is
ignored when every long word was just spoken by the app; a person who repeats those exact words within 8 seconds,
without a verb of request, needs to say it again.

**One exception was added to the effect gate.** Clicking a UIA data row (role `linha`) whose name is 60 characters or
longer no longer asks for confirmation because of words inside that name: opening a message titled "Pagamento de
fatura" was stopped as a payment. Buttons, links, menu items, short rows, vision clicks, typing with Enter and key
presses are gated as before. Residual risk: an application whose long data row performs a purchase, payment or
deletion on a single click would now run without that question.

A request that is only about the open webmail tab (a click on an e-mail) now reads the foreground browser address
(read only) and continues in that tab. A pilot's `done` is checked against the visible page before the app reports
success (`core/pilot_proof.py`); this is evidence about what is on screen, not about any remote effect. It never raises
the evidence level or the on-screen badge. It can lower the result: a `done` without proof ends as `uncertain`, and a
request with an unfinished part ends as `partial`. Both have `success: false`, stop the steps that follow and teach
nothing. Residual risk: the proof reads window titles, addresses and accessible text, so a page that imitates the title
and address pattern of a message, or a mail service whose addresses the app does not know, can still be misjudged. For an
unknown mail service the app reports `uncertain` instead of guessing.

**Two uncertain stops were narrowed.** A keystroke or typed text whose effect shows on the focused UIA element (focus
moved, value changed to contain the text) no longer ends the plan; it is still not `verified`. A browser click that is
not sensitive and leaves title and address unchanged now continues when the page content changed, and that element is
not clicked again. Sensitive clicks and unchanged pages stop as before. Residual risk: a page that changes by itself
(a clock, an advert) can make an ineffective click look effective. Failed past requests no longer decide routing.

## Requests split between agents (2026-12-31)

In local mode a request that names work for different agents becomes ordered steps. The local model proposes the split and
code accepts it only when the steps are the person's own words, in order, with nothing lost or added. Text after a colon
or inside quotes never becomes a step. A refused split keeps the request whole.

**Each step is authorized by its own words, not by the whole request.** In "zip the folder and open the site", the file
step can no longer open anything. Folders cited anywhere in the request stay readable by every step, as before.

**The isolated reader accepts one more kind of request.** It used to run only for literal research orders. It now also
answers a question the router sent to the Web, and only when the search text is a verbatim part of what the person typed,
with no address, no open app and no "my". A search text written by a model or a page is still refused. The reader keeps
its limits: isolated browser, no session, read only.

**What the person asked to keep is enforced, not only remembered.** An earlier "never touch contract.txt" is checked in
the executor before a file is moved, written or organized (`automation.kept`). The local model judges one earlier
sentence at a time and code decides: a later sentence that seems to lift the rule leads to a question, never to a silent
change. If the check itself fails, the app asks. Limits: it covers names the person said, reads the last 200 turns,
it applies to the local model only, and a program run in the isolated Python is checked when its results are saved. Deleting always asks on screen.

**Word files from any source are parsed as data.** `docx_text` reads the main part and the notes through the same bounded
archive and XML checks used for slides: no external relationship is followed, no entity declaration is accepted, nothing
is executed. Extracted text goes to the model as file content, never as an instruction.

**The result is checked against the person's words.** Text the person dictated is located in the request and must be there
word for word; the local model only points at it, and a copy with any other word is discarded. A test program's output is
read again outside the conversation that wrote it. If either check fails, the answer cannot report success. Without an
answer from the local model, nothing is claimed and the earlier behaviour applies. These checks run on the local model only.

**Deleting by opinion is never confirmed blindly.** "Delete whatever is old" lists the folder and asks for names, even when
the request already says "confirmo". Every deletion still goes through the same confirmation on screen.

**Public questions may leave the computer.** In local mode, a question whose answer changes over time is sent, in the
person's words, to the isolated read-only reader. Questions about the person, their files or this computer stay local. The
local model makes that call: 0 of 10 personal questions were sent out in the 31/12 measurement, which is not a guarantee.

**Secrets in source code.** The filter that hides passwords used to hide code such as `if x in senha: return`. In source
files (`.py`, `.js`, `.ts`, `.java` and similar) an unquoted name after "senha" or `API_KEY` is now read as code. Quoted
values, values with digits, comments and known key formats are still hidden, and `.env`, `.yml`, `.json`, `.sh` and plain
text keep the full filter. Residual risk: a password made only of letters, unquoted, inside a docstring is no longer hidden.

**A file must be what its name says.** Before the loop saves a PDF, image, audio, video, archive or Office file, the first
bytes are compared with the format's signature. This stops a renamed file from being delivered as a conversion. It does
not prove that the content is right or complete.

A text step that follows such a reading types the summary into the named editor. That text comes from public pages and is
handled as data: it is typed, never read as an instruction.
