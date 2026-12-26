import { describe, expect, it } from "vitest";
import { doneLabel } from "./agentExecution";
import { initialTaskState, phaseIndex, taskReducer, usageLine, type TaskAction, type TaskState } from "./taskStore";

const ev = (name: string, payload: unknown, now = 1000): TaskAction => ({ type: "event", name, payload, now });
const run = (actions: TaskAction[], from: TaskState = initialTaskState) => actions.reduce(taskReducer, from);

describe("taskReducer", () => {
  it("segue em andamento quando o Maestro volta depois de agir, sem sobrescrever os passos", () => {
    const ev = (name: string, payload: unknown): TaskAction => ({ type: "event", name, payload, now: 2 });
    let s = run([
      { type: "start", text: "organiza isso", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 4, msg: "Entendendo" }),
      ev("stepStart", { run_id: 4, step: 1, desc: "abrir o editor" }),
      ev("stepDone", { run_id: 4, step: 1, ok: false, desc: "abrir o editor", result: "não abriu" }),
      ev("errorRaised", { run_id: 4, msg: "Não deu certo" }),
    ]);
    expect(s.status).toBe("failed");
    s = run([
      ev("phaseChanged", { run_id: 4, phase: "follow_up", msg: "Conferindo o resultado..." }),
      ev("stepStart", { run_id: 4, step: 1, desc: "abrir o bloco de notas" }),
      ev("stepDone", { run_id: 4, step: 1, ok: true, desc: "abrir o bloco de notas" }),
    ], s);
    expect([s.status, s.errorMsg, s.busy]).toEqual(["running", "", true]);
    expect(s.steps.map((x) => [x.n, x.state])).toEqual([[1, "fail"], [2, "ok"]]);
    s = run([ev("answerReady", { run_id: 4, msg: "Abri no bloco de notas." }),
             ev("executionFinished", { run_id: 4, success: true })], s);
    expect([s.status, s.busy, s.reportSummary]).toEqual(["done", false, "Abri no bloco de notas."]);
  });

  it("a pergunta lateral aparece na hora e a resposta entra no lugar do aviso", () => {
    const running = run([{ type: "start", text: "gera o projeto", dryRun: false, now: 1 }]);
    const waiting = run([ev("sideReply", { said: "e o clima?", text: "Já respondo.", pending: true })], running);
    expect(waiting.asides).toEqual([{ said: "e o clima?", text: "Já respondo.", pending: true }]);
    const answered = run([ev("sideReply", { said: "e o clima?", text: "Sol." })], waiting);
    expect(answered.asides).toEqual([{ said: "e o clima?", text: "Sol." }]);
  });

  it("encerra a aprovação expirada sem deixar a tarefa falha esperando aprovação", () => {
    const waiting = run([
      { type: "start", text: "leia o link", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 1 }),
      ev("planReview", { run_id: 1, token: "egress", effect: true, plan: { steps: ["Permitir envio?"] } }),
    ]);
    expect(waiting.phaseMsg).toBe("Aguardando sua aprovação");
    const failed = run([
      ev("planReview", { run_id: 1 }),
      ev("historyChanged", { entry: { run_id: 1, success: false, error: "Envio não autorizado" } }),
      ev("executionFinished", { run_id: 1, success: false }),
    ], waiting);
    expect(failed).toMatchObject({ status: "failed", phaseMsg: "Não deu certo", review: null, busy: false });
    expect(run([ev("planReview", { run_id: 1, token: "tardio", effect: true })], failed)).toBe(failed);
  });

  it("remove a aprovação mesmo se o evento de encerramento da porta não chegar", () => {
    const failed = run([
      { type: "start", text: "leia o link", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 1 }),
      ev("planReview", { run_id: 1, token: "egress", effect: true }),
      ev("errorRaised", { run_id: 1, msg: "Envio não autorizado" }),
    ]);
    expect(failed).toMatchObject({ status: "failed", phaseMsg: "Não deu certo", review: null, busy: true });
    expect(run([ev("planReview", { run_id: 1 })], failed).phaseMsg).toBe("Não deu certo");
    const stopped = run([ev("executionFinished", { run_id: 1, success: false })], failed);
    expect(stopped.busy).toBe(false);
  });

  it("encerra uma tarefa apenas pelo resultado final sem manter a fase de aprovação", () => {
    const result = run([
      { type: "start", text: "pedido", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 1 }),
      ev("planReview", { run_id: 1, token: "t1", effect: true }),
      ev("executionFinished", { run_id: 1, success: false }),
    ]);
    expect(result).toMatchObject({ status: "failed", phaseMsg: "Não deu certo", review: null, busy: false });
  });

  it("libera o compositor ao cancelar antes da primeira fase sem reabrir a execução", () => {
    const waiting = run([
      { type: "start", text: "pedido", dryRun: false, now: 1 },
      ev("cancelled", {}),
    ], { ...initialTaskState, lastRunId: 6 });
    expect(waiting).toMatchObject({ busy: true, status: "cancelled", runId: null });
    expect(run([ev("phaseChanged", { run_id: 6 })], waiting)).toBe(waiting);
    const stopping = run([ev("phaseChanged", { run_id: 7 })], waiting);
    expect(stopping).toMatchObject({ busy: true, status: "cancelled", runId: 7 });
    expect(run([ev("answerDelta", { run_id: 7, text: "tardio" })], stopping).streamText).toBe("");
    const stopped = run([ev("executionFinished", { run_id: 7 })], stopping);
    expect(stopped).toMatchObject({ busy: false, status: "cancelled" });
    expect(run([ev("phaseChanged", { run_id: 7 })], stopped)).toBe(stopped);
    const next = run([{ type: "start", text: "próximo pedido", dryRun: false, now: 2 },
      ev("phaseChanged", { run_id: 8 })], stopped);
    expect(next).toMatchObject({ busy: true, status: "running", runId: 8 });
  });

  it("recusa eventos operacionais de outra execução antes e depois da primeira fase", () => {
    const awaiting = run([
      { type: "start", text: "pedido anterior", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 7 }),
      ev("historyChanged", { entry: { run_id: 7, success: true } }),
      ev("executionFinished", { run_id: 7 }),
      { type: "start", text: "novo pedido", dryRun: false, now: 2 },
    ]);
    const foreign = [
      ev("phaseChanged", { run_id: 7, msg: "fase antiga" }),
      ev("planReady", { run_id: 7, plan: { steps: [{ description: "[FILE] passo antigo" }] } }),
      ev("stepStart", { run_id: 7, step: 1, desc: "passo antigo" }),
      ev("stepDone", { run_id: 7, step: 1, ok: true }),
      ev("contextExtracted", { run_id: 7, files: ["outro.txt"] }),
      ev("planReview", { run_id: 7, token: "aprovação antiga" }),
      ev("errorRaised", { run_id: 7, msg: "erro antigo" }),
      ev("cancelled", { run_id: 7 }),
      ev("taskDone", { run_id: 7 }),
      ev("executionFinished", { run_id: 7 }),
    ];
    for (const event of foreign) expect(taskReducer(awaiting, event)).toBe(awaiting);
    const active = run([ev("phaseChanged", { run_id: 8, msg: "fase nova" })], awaiting);
    expect(active.runId).toBe(8);
    for (const event of foreign) expect(taskReducer(active, event)).toBe(active);
    expect(run([ev("stepStart", { run_id: 8, step: 1, desc: "passo novo" })], active).steps[0]?.desc).toBe("passo novo");
    expect(run([ev("executionFinished", { run_id: 8 })], active).busy).toBe(false);
  });

  it("não reabre tarefa encerrada nem perde o id aposentado ao trocar de conversa", () => {
    const done = run([
      { type: "start", text: "pedido", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 4 }),
      ev("historyChanged", { entry: { run_id: 4, success: true } }),
      ev("executionFinished", { run_id: 4 }),
    ]);
    expect(run([ev("phaseChanged", { run_id: 4 })], done)).toBe(done);
    const fresh = run([{ type: "newConversation" }, { type: "start", text: "novo", dryRun: false, now: 2 }], done);
    expect(fresh.lastRunId).toBe(4);
    expect(run([ev("phaseChanged", { run_id: 4 })], fresh)).toBe(fresh);
    expect(run([ev("phaseChanged", { run_id: 5 })], fresh).runId).toBe(5);
  });

  it("conta só o uso da própria execução, sem herdar o do pedido anterior", () => {
    const first = run([
      { type: "start", text: "pesquisa", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 1 }),
      ev("apiUsage", { run_id: 1, calls: 4, tokens_est: 53000, cost_usd: 0.14 }),
      ev("executionFinished", { run_id: 1, success: true }),
    ]);
    const next = run([
      { type: "start", text: "leia a fonte", dryRun: false, now: 2 },
      ev("phaseChanged", { run_id: 2 }),
      ev("apiUsage", { run_id: 1, calls: 5, tokens_est: 60000, cost_usd: 0.15 }),
    ], first);
    expect(next.usage.calls).toBe(0);
    expect(usageLine(next, 1000)).toBe("1s");
    const own = run([ev("apiUsage", { run_id: 2, calls: 1, tokens_est: 900, cost_usd: 0.01 })], next);
    expect(own.usage.calls).toBe(1);
  });

  it("preserva eventos sem id do núcleo legado", () => {
    const active = run([
      { type: "start", text: "pedido", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 8 }),
      ev("apiUsage", { calls: 3 }),
      ev("stepStart", { step: 1, desc: "legado" }),
    ]);
    expect(active.usage.calls).toBe(3);
    expect(active.steps[0]?.desc).toBe("legado");
    expect(run([ev("executionFinished", {})], active).busy).toBe(false);
  });

  it("restores artifact references with the saved conversation", () => {
    const document = { artifact_id: "a".repeat(32), name: "relatorio.pdf", mime: "application/pdf", size: 2048 };
    const restored = run([{ type: "showConversation", turns: [{
      said: "Gere um PDF", success: false, reply: "Inventário parcial disponível.",
      artifacts: { folder: "", files: ["relatorio.pdf"], url: "", documents: [document] },
    }] }]);
    expect(restored.turns[0]?.artifacts?.documents).toEqual([document]);
    expect(restored.turns[0]?.status).toBe("failed");
    expect(run([{ type: "newConversation" }], restored).turns).toEqual([]);
  });
  it("reconciles a disconnected run without applying another run's terminal state", () => {
    const active = run([
      { type: "start", text: "copiar relatório", dryRun: false, now: 100 },
      ev("phaseChanged", { run_id: 7 }),
    ]);
    const snapshot = {
      ok: true, run_id: 7, answer: "Relatório copiado.", finished: { run_id: 7, success: true },
      entry: { run_id: 7, success: true, duration_ms: 900, artifacts: { files: ["relatório.txt"] } },
    };
    expect(run([ev("answerSnapshot", { ...snapshot, run_id: 6 })], active)).toBe(active);
    const restored = run([ev("answerSnapshot", snapshot)], active);
    expect(restored).toMatchObject({ busy: false, status: "done", finishedMs: 900, reportSummary: "Relatório copiado.",
      artifacts: { files: ["relatório.txt"] } });
    expect(run([ev("answerSnapshot", snapshot)], restored)).toBe(restored);
    const finishedWithoutHistory = run([ev("executionFinished", {})], active);
    expect(run([ev("answerSnapshot", snapshot)], finishedWithoutHistory)).toMatchObject({
      status: "done", finishedMs: 900,
    });
    expect(run([ev("answerSnapshot", {
      ok: true, run_id: 7, finished: { run_id: 7, success: false, status: "cancelled" },
    })], active)).toMatchObject({ busy: false, status: "cancelled" });
  });

  it("shows the reason of a plan patch only for the active run", () => {
    const active = run([
      { type: "start", text: "relatório", dryRun: false, now: 0 },
      ev("phaseChanged", { run_id: 3 }),
    ]);
    expect(run([ev("planPatched", { run_id: 3, reason: "a fonte pedida não existe" })], active).phaseMsg)
      .toBe("Plano ajustado: a fonte pedida não existe");
    expect(run([ev("planPatched", { run_id: 4, reason: "outra" })], active)).toBe(active);
  });

  it("follows a successful task from request to history entry", () => {
    const s = run([
      { type: "start", text: "abre o excel", dryRun: false, now: 0 },
      ev("phaseChanged", { msg: "Planejando" }),
      ev("planReady", { plan: { steps: [{ description: "[DESKTOP] Abrir o Excel", action: "open" }] } }),
      ev("stepStart", { step: 1, desc: "[DESKTOP] Abrir o Excel", total: 1, progress: 50 }),
      ev("stepDone", { step: 1, ok: true, result: "aberto", progress: 100 }),
      ev("taskDone", {}),
      ev("historyChanged", { entry: { task: "abre o excel", success: true, duration_ms: 4200, metrics: { api_calls: 2, tokens_est: 1500, cost_usd: 0.01 } } }),
      ev("executionFinished", {}),
    ]);
    expect(s.status).toBe("done");
    expect(s.busy).toBe(false);
    expect(s.plan).toEqual([{ agent: "DESKTOP", text: "Abrir o Excel" }]);
    expect(s.steps).toEqual([{ kind: "step", n: 1, agent: "DESKTOP", desc: "Abrir o Excel", state: "ok", result: "aberto" }]);
    expect(phaseIndex(s)).toBe(4);
    expect(usageLine(s, s.finishedMs!)).toBe("4s  ·  2 chamadas  ·  1,5k tokens  ·  US$ 0,0100");
  });

  it("archives the previous request when a new one starts", () => {
    const s = run([
      { type: "start", text: "pedido 1", dryRun: false, now: 0 },
      ev("assistantMessage", { said: "pedido 1", text: "Feito." }),
      ev("historyChanged", { entry: { task: "pedido 1", success: true } }),
      ev("executionFinished", {}),
      { type: "start", text: "pedido 2", heard: "Pedido 2.", dryRun: false, now: 5000 },
    ]);
    expect(s.turns).toEqual([{ said: "pedido 1", resolved: "", status: "done", summary: "Feito." }]);
    expect(s.task).toBe("pedido 2");
    expect(s.heardText).toBe("");          // o ouvido igual ao pedido nao repete
    expect(s.steps).toEqual([]);
  });

  it("clarification and limitation keep the question instead of an error", () => {
    const start: TaskAction = { type: "start", text: "faz aquilo", dryRun: false, now: 0 };
    expect(run([start, ev("errorRaised", { kind: "clarification", msg: "Qual arquivo?" })])).toMatchObject({ status: "clarify", question: "Qual arquivo?" });
    expect(run([start, ev("errorRaised", { kind: "limitation" })])).toMatchObject({ status: "limited" });
    expect(run([start, ev("errorRaised", { msg: "quebrou" })])).toMatchObject({ status: "failed", errorMsg: "quebrou" });
  });

  it("plan review waits for approval and clears when decided", () => {
    let s = run([
      { type: "start", text: "apaga a pasta", dryRun: false, now: 0 },
      ev("planReview", { token: "t1", effect: true, voice: true, spoken_code: "42", plan: { summary: "Apagar", steps: ["Mover para a lixeira"] } }),
    ]);
    expect(s.review).toEqual({ token: "t1", effect: true, summary: "Apagar", steps: ["Mover para a lixeira", "Por voz, diga: confirmo 42"] });
    expect(s.phaseMsg).toBe("Aguardando sua aprovação");
    s = taskReducer(s, { type: "reviewDecided" });
    expect(s.review).toBeNull();
  });

  it("only warnings and errors during a run become notes", () => {
    const s = run([
      ev("logEntry", { level: "ERROR", msg: "antes de rodar" }),
      { type: "start", text: "x", dryRun: false, now: 0 },
      ev("logEntry", { level: "INFO", msg: "info" }),
      ev("logEntry", { level: "WARN", msg: "cuidado", agent: "WEB" }),
      ev("logEntry", { level: "ERROR", msg: "Step falhou: duplicado" }),
    ]);
    expect(s.steps).toEqual([{ kind: "note", n: -1, agent: "WEB", desc: "cuidado", state: "warn", result: "" }]);
  });

  it("a typed request shows the buttons without the spoken code", () => {
    const s = run([
      { type: "start", text: "x", dryRun: false, now: 0 },
      ev("planReview", { token: "t2", effect: true, voice: false, spoken_code: "1001", plan: { steps: ["Permitir enviar?"] } }),
    ]);
    expect(s.review?.steps).toEqual(["Permitir enviar?"]);
  });

  it("a failed step is not repeated as a warning note", () => {
    // Chat real (15/12/2026): "Procurando *charlotte* em Desktop" aparecia com X e de novo como aviso
    const s = run([
      { type: "start", text: "x", dryRun: false, now: 0 },
      ev("stepStart", { step: 1, total: 1, desc: "[CHAT] Procurando *charlotte* em Desktop" }),
      ev("stepDone", { step: 1, total: 1, ok: false, result: "Erro: fora das pastas liberadas (nenhuma).", desc: "[CHAT] Procurando *charlotte* em Desktop" }),
      ev("logEntry", { level: "WARN", agent: "CHAT", msg: "Procurando *charlotte* em Desktop: Erro: fora das pastas liberadas (nenhuma)." }),
      ev("logEntry", { level: "WARN", agent: "CHAT", msg: "outro aviso" }),
    ]);
    expect(s.steps.map((x) => [x.kind, x.state])).toEqual([["step", "fail"], ["note", "warn"]]);
  });

  it("does not reset the conversation while running", () => {
    const s = run([{ type: "start", text: "x", dryRun: false, now: 0 }, ev("phaseChanged", {}), { type: "newConversation" }]);
    expect(s.task).toBe("x");
  });

  it("a late reply of the previous run never lands on the same request repeated", () => {
    // Bug: o casamento era pelo texto; "de novo" com o mesmo texto recebia a resposta da execucao anterior
    let s = run([
      { type: "start", text: "resume a pasta", dryRun: false, now: 0 },
      ev("phaseChanged", { msg: "Entendendo", run_id: 1 }),
      ev("historyChanged", { entry: { task: "resume a pasta", run_id: 1, success: true } }),
      ev("executionFinished", {}),
      { type: "start", text: "resume a pasta", dryRun: false, now: 5000 },
    ]);
    s = taskReducer(s, ev("assistantMessage", { said: "resume a pasta", text: "resposta velha", run_id: 1 }));
    expect(s.assistantText).toBe("");                       // ainda sem fase da nova execucao: recusa
    s = run([ev("phaseChanged", { msg: "Entendendo", run_id: 2 }),
      ev("assistantMessage", { said: "resume a pasta", text: "resposta velha", run_id: 1 }),
      ev("historyChanged", { entry: { task: "resume a pasta", run_id: 1, success: false, error: "x" } })], s);
    expect(s.assistantText).toBe("");
    expect(s.status).toBe("running");                       // historico da execucao 1 nao fecha a 2
    s = taskReducer(s, ev("assistantMessage", { said: "resume a pasta", text: "resposta nova", run_id: 2 }));
    expect(s.assistantText).toBe("resposta nova");
    expect(s.turns[0]?.summary).toBe("");                   // o pedido anterior ficou sem a resposta velha
  });

  it("streams the chat answer and keeps it whole in the conversation", () => {
    const long = "## Análise\n" + "- ponto\n".repeat(200);
    let s = run([
      { type: "start", text: "analise a pasta", dryRun: false, now: 0 },
      ev("phaseChanged", { msg: "Entendendo", run_id: 7 }),
      ev("answerDelta", { run_id: 7, text: "## Aná" }),
      ev("answerDelta", { run_id: 6, text: "outra execução" }),
    ]);
    expect(s.streamText).toBe("## Aná");
    s = run([ev("answerReady", { msg: long, run_id: 7 }), ev("executionFinished", {}),
      { type: "start", text: "e o segundo ponto?", dryRun: false, now: 9000 }], s);
    expect(s.streamText).toBe("");
    expect(s.turns.at(-1)?.summary).toBe(long);              // antes: cortado em 400 letras
  });

  it("repairs lost deltas and rejects stale, duplicate and cancelled stream updates", () => {
    const delta = (seq: number, op: string, text: string, offset = 0, run_id = 7) =>
      ev("answerDelta", { v: 1, seq, op, text, offset, run_id });
    let s = run([
      { type: "start", text: "teste", dryRun: false, now: 0 },
      ev("phaseChanged", { run_id: 7 }),
      delta(0, "replace", "🧠"),
      delta(1, "append", " válido", 2),
      delta(1, "append", " duplicado", 2),
      delta(3, "append", " lacuna", 9),
      delta(2, "replace", "outro", 0, 6),
    ]);
    expect(s.streamText).toBe("🧠 válido");
    s = run([delta(4, "replace", "checkpoint"), delta(3, "replace", "atrasado")], s);
    expect(s.streamText).toBe("checkpoint");
    s = run([delta(6, "final", "resposta definitiva"), ev("cancelled", {}), delta(7, "replace", "tardio")], s);
    expect(s.streamText).toBe("resposta definitiva");
  });

  it("reopens a saved conversation", () => {
    const s = taskReducer(initialTaskState, {
      type: "showConversation",
      turns: [{ said: "oi", kind: "chat", reply: "olá" }, { said: "faz", success: false, summary: "não deu" }],
    });
    expect(s.turns.map((t) => t.status)).toEqual(["done", "failed"]);
    expect(s.status).toBe("idle");
  });

  it("não chama de falha o que só não foi confirmado, e encerra o passo que ficou girando", () => {
    const s = run([
      { type: "start", text: "escreva no documento", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 3 }),
      ev("stepStart", { run_id: 3, step: 1, desc: "focar o editor" }),
      ev("stepDone", { run_id: 3, step: 1, ok: true }),
      ev("stepStart", { run_id: 3, step: 2, desc: "escrever" }),
      ev("errorRaised", { run_id: 3, msg: "Não consegui reler o documento." }),
      ev("executionFinished", { run_id: 3, success: false, result_state: "incerto" }),
    ]);
    expect([s.status, s.phaseMsg, s.errorMsg]).toEqual(["uncertain", "Não confirmado", "Não consegui reler o documento."]);
    expect(s.steps.map((x) => x.state)).toEqual(["ok", "warn"]);
  });

  it("o estado do núcleo vale também pelo histórico, sem apagar uma pergunta já feita", () => {
    const start: TaskAction[] = [{ type: "start", text: "faz", dryRun: false, now: 1 }, ev("phaseChanged", { run_id: 5 })];
    const partial = run([...start, ev("historyChanged", { entry: { run_id: 5, success: false, result_state: "parcial", error: "O segundo arquivo não saiu." } })]);
    expect([partial.status, partial.errorMsg]).toEqual(["partial", "O segundo arquivo não saiu."]);
    const asked = run([...start,
      ev("errorRaised", { run_id: 5, kind: "clarification", msg: "Qual pasta?" }),
      ev("executionFinished", { run_id: 5, success: false, result_state: "falhou" })]);
    expect([asked.status, asked.question]).toEqual(["clarify", "Qual pasta?"]);
  });

  it("soma custo e tempo de todas as ações da mensagem, sem repetir o mesmo aviso", () => {
    // Incidente do estacionamento (24/12/2026): três ações, o cartão mostrava só a última e o erro duas vezes
    const leg = (id: string, ms: number, cost: number, state: string) => ev("historyChanged", { entry: {
      id, run_id: 4, success: state === "conferido", result_state: state, duration_ms: ms,
      metrics: { api_calls: 2, tokens_est: 1000, cost_usd: cost, cost_known: true },
    } });
    const fail = ev("logEntry", { run_id: 4, level: "ERROR", agent: "CODE", msg: "Plano falhou: não coube" });
    const s = run([
      { type: "start", text: "crie o sistema", dryRun: false, now: 1_000 },
      ev("phaseChanged", { run_id: 4 }),
      fail, leg("a", 280_000, 0.88, "falhou"),
      ev("phaseChanged", { run_id: 4, phase: "follow_up", msg: "Conferindo" }),
      fail, leg("b", 244_000, 0.70, "falhou"),
      ev("phaseChanged", { run_id: 4, phase: "follow_up", msg: "Conferindo" }),
      leg("c", 73_000, 0.17, "conferido"),
      leg("c", 73_000, 0.17, "conferido"),                 // a resposta regrava o mesmo registro
      leg("c", 73_000, 0.17, "parcial"),
      ev("executionFinished", { run_id: 4, success: true, result_state: "parcial" }, 701_000),
    ]);
    expect(s.finalMetrics).toMatchObject({ api_calls: 6, tokens_est: 3000 });
    expect(s.finalMetrics!.cost_usd).toBeCloseTo(1.75);
    expect(s.finishedMs).toBe(700_000);
    expect(s.status).toBe("partial");
    expect(s.steps.filter((x) => x.kind === "note")).toHaveLength(1);
    expect(s.steps[0]!.result).toBe("Aconteceu 2 vezes.");
  });

  it("diz se o que terminou foi conferido ou só executado", () => {
    expect([doneLabel("conferido"), doneLabel("executado"), doneLabel("objetivo"), doneLabel("")])
      .toEqual(["Feito e conferido", "Executado, sem conferência", "Concluído", "Concluído"]);
  });

  it("tira o símbolo repetido do resultado do passo e reabre conversa com o estado salvo", () => {
    const s = run([
      { type: "start", text: "faz", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 6 }),
      ev("stepDone", { run_id: 6, step: 1, desc: "escrever", ok: false, result: "⛔ A aba ativa mudou." }),
    ]);
    expect(s.steps[0]!.result).toBe("A aba ativa mudou.");
    const reopened = taskReducer(initialTaskState, {
      type: "showConversation", turns: [{ said: "faz", success: false, state: "incerto" }],
    });
    expect(reopened.turns[0]!.status).toBe("uncertain");
  });
});
