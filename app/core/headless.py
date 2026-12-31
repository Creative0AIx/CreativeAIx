"""Entrada declarativa sem Qt; reutiliza políticas, orçamento e grafo durável."""
from copy import deepcopy
import json
import re
import stat

from core.action_policy import authorize
from core.composed_runtime import RefusedBeforeEffect, Stage, UnavailableBeforeEffect, execute_graph, open_graph
from core.headless_plan import STRUCTURED_OUTPUT, output_references
from core.plan_validator import validate_plan, validate_steps
from core.run_context import RunContext
from core.task_ledger import LedgerUnavailable
from core.verification import bounded_content, file_identity, independent_check
from core.lab_budget import RequestLimit


class PlannerUnavailable(RequestLimit):
    """O modelo planejador não respondeu (provedor, orçamento, gateway): não é recusa por política."""


# Não inicia interface, modelos, subprocessos arbitrários nem gateways externos.
HEADLESS_ACTIONS = frozenset({
    'read_file', 'create_folder', 'copy_file', 'move_file',
    'create_project', 'edit_project', 'create_workbook', 'create_document', 'create_source_report',
})


def _planner(agent):
    """Aqui o plano é mostrado e gravado antes: arquivo e código usam a lista fechada, não o laço passo a passo."""
    return agent.plan_ahead if hasattr(type(agent), 'plan_ahead') else agent.plan


def produced_outputs(action, params, result):
    """Caminho, pasta e arquivo que o passo verificado produziu; ambíguo vira None."""
    artifacts = result.get('artifacts') or {}
    files = [path for path in artifacts.get('files') or [] if isinstance(path, str) and path]
    folder = artifacts.get('folder') if isinstance(artifacts.get('folder'), str) and artifacts.get('folder') else None
    if folder is None and action == 'create_folder':
        folder = params.get('path')
    declared = params.get('destination') or params.get('path')
    path = files[0] if len(files) == 1 else (folder if not files else None)
    if path is None and not files and isinstance(declared, str):
        path = declared
    text = None
    if action == 'read_file' and isinstance(result.get('result'), str) and len(result['result']) <= TEXT_LIMIT:
        text = result['result']      # dado lido e conferido; só entra em parágrafo de documento, nunca em caminho
    return {'path': path, 'folder': folder, 'files': files[0] if len(files) == 1 else None, 'text': text}


TEXT_LIMIT = 20_000
SOURCE_CONTENT = re.compile(r'\b(?:conte[uú]do|texto)\s+(?:integral\s+)?(?:do\s+arquivo|lido)\b', re.I)


def _same_path(a, b):
    import os
    return os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))


def _consumes_sources(params, nodes, tails, sources, inputs):
    """Cada origem do pedido chega ao manifesto por `{output_text_N}` de uma leitura verificada dela."""
    from core.headless_plan import TEXT_OUTPUT
    if not sources or not isinstance(params, dict):
        return False
    covered = set()
    for number in TEXT_OUTPUT.findall(json.dumps(params.get('manifest'), ensure_ascii=False, default=str)):
        tail = tails.get(int(number))
        node = nodes[tail - 1] if tail and 1 <= tail <= len(nodes) else None
        steps = (node or {}).get('steps') or ()
        if (len(steps) == 1 and steps[0].get('action') == 'read_file'
                and _produced('text', inputs.get(tail)) is not None):
            covered |= {source for source in sources if _same_path(steps[0]['params'].get('path', ''), source)}
    return covered == set(sources)


def _text_reference_error(nodes):
    """`{output_text_N}` só no manifesto de create_document e só citando um nó read_file."""
    from core.headless_plan import TEXT_OUTPUT
    for node in nodes:
        for step in node.get('steps') or ():
            if not isinstance(step, dict):
                continue
            params = step.get('params') if isinstance(step.get('params'), dict) else {}
            outside = {key: value for key, value in params.items() if key != 'manifest'}
            inside = json.dumps(params.get('manifest'), ensure_ascii=False, default=str)
            if TEXT_OUTPUT.search(json.dumps(outside, ensure_ascii=False, default=str)) or (
                    TEXT_OUTPUT.search(inside) and step.get('action') != 'create_document'):
                return 'Texto lido só pode entrar no conteúdo de um documento.'
            for number in TEXT_OUTPUT.findall(inside):
                index = int(number)
                source = nodes[index - 1] if 1 <= index <= len(nodes) else None
                if not source or [s.get('action') for s in source.get('steps') or ()] != ['read_file']:
                    return 'Texto lido precisa vir de uma leitura verificada.'
    return ''


def _produced(kind, value):
    if not isinstance(value, dict) or value.get('success') is False:
        return None
    produced = value.get('produced')
    return produced.get(kind) if isinstance(produced, dict) else None


def materialize(params, inputs, tails):
    """Troca marcadores pelo artefato real do recibo do nó lógico citado; None se faltar evidência."""
    missing = []

    def value_for(match):
        kind, logical = match.group(1), int(match.group(2))
        tail = tails.get(logical)
        produced = _produced(kind, inputs.get(tail)) if tail in inputs else None
        if produced is None:
            missing.append(match.group(0))
            return match.group(0)
        return produced

    def walk(value):
        if isinstance(value, str):
            return STRUCTURED_OUTPUT.sub(value_for, value)
        if isinstance(value, list):
            return [walk(item) for item in value]
        if isinstance(value, dict):
            return {key: walk(item) for key, item in value.items()}
        return value

    concrete = walk(deepcopy(params))
    return None if missing or '{output_' in json.dumps(concrete, ensure_ascii=True) else concrete


def prepare(request):
    """Valida o pedido inteiro antes de construir qualquer executor."""
    if not isinstance(request, dict) or set(request) - {'goal', 'session', 'plan'}:
        raise ValueError('Envelope inválido: use goal, session e plan.')
    goal, session, plan = request.get('goal'), request.get('session'), request.get('plan')
    if not isinstance(goal, str) or not 1 <= len(goal) <= 2000:
        raise ValueError('Objetivo ausente ou longo demais.')
    if not isinstance(session, str) or not 1 <= len(session) <= 160:
        raise ValueError('Sessão explícita obrigatória.')
    from core import document_workbook
    if document_workbook.request(goal):
        expected = document_workbook.plan()
        if plan != expected:
            raise ValueError("Plano da planilha de contagens diverge do contrato FILE e DATA.")
        return goal, session, deepcopy(expected["subtasks"])
    from core.resumable_reads import parse as parse_reads, plan as read_plan
    batch = parse_reads(goal)
    if batch and isinstance(plan, dict) and plan.get("fast_path") == "leitura_retomavel":
        expected = read_plan(batch[1])
        if plan != expected:
            raise ValueError("Plano de leitura diverge dos caminhos pedidos.")
        return goal, session, deepcopy(expected["subtasks"])
    validation = validate_plan(goal, plan)
    if not validation.approved:
        raise ValueError(validation.feedback())
    nodes = deepcopy(plan['subtasks'])
    from core.inventory_plan import parse as inventory_request
    inventory = inventory_request(goal)
    if inventory:
        inventory.check_plan(nodes)
    misuse = _text_reference_error(nodes)
    if misuse:
        raise ValueError(misuse)
    from core.handoff import check as check_handoff
    for node in nodes:
        mismatch = check_handoff(goal, node)
        if mismatch:
            raise ValueError(mismatch)
        steps = node.get('steps')
        if not isinstance(steps, list) or not 1 <= len(steps) <= 40:
            raise ValueError('Cada nó deve declarar de 1 a 40 passos.')
        # Passo com marcador só tem caminho concreto na execução; lá é validado e autorizado de novo.
        concrete_steps = [step for step in steps if not (isinstance(step, dict) and output_references(step))]
        checked = validate_steps(node['agent'], node, concrete_steps or steps, goal)
        if concrete_steps and not checked.approved:
            raise ValueError(checked.feedback())
        for step in steps:
            if not isinstance(step, dict) or step.get('action') not in HEADLESS_ACTIONS:
                # O nome da ação vai no erro (truncado) para diagnosticar planos de modelos menores
                name = str(step.get('action'))[:40] if isinstance(step, dict) else type(step).__name__
                raise ValueError(f'Ação sem contrato headless offline: {name}.')
            params = step.get('params')
            if not isinstance(params, dict) or any(str(key).startswith('_') for key in params):
                raise ValueError('Parâmetros internos não podem vir do plano.')
            references = output_references(params)
            declared = ({node['depends_on']} if node.get('depends_on') is not None else set()) | set(node.get('requires') or ())
            if not set(references) <= declared:
                raise ValueError('Marcador cita nó que não é dependência declarada.')
            if references:
                continue  # política reavaliada com o valor concreto, antes do efeito
            denied = authorize(node['agent'], goal, step['action'], params)
            if denied:
                raise ValueError(denied)
    from core.headless_plan import expand_effects
    nodes = expand_effects(nodes)
    return goal, session, nodes


def _checkpoint_id(prefix, task_id):
    from hashlib import sha256
    if re.fullmatch(prefix + r"-[a-f0-9]{32}", task_id):
        return task_id
    return prefix + "-" + sha256(task_id.encode("utf-8")).hexdigest()[:32]


def execute(request, ledger, task_id, *, resume=False, max_actions=100, cancelled=lambda: False,
            deadline=None, executor=None, budget=None, patcher=None):
    goal, session, nodes = prepare(request)
    from core.inventory_plan import parse as inventory_request
    inventory = inventory_request(goal)
    if inventory:
        inventory.check_destination()
        patcher = None
    if type(max_actions) is not int or not 1 <= max_actions <= 1000:
        raise ValueError('Limite de ações inválido.')
    run = RunContext(goal, cancelled, deadline, budget=budget, max_actions=max_actions)
    run.task_id = task_id
    from core import document_workbook, resumable_reads
    if request["plan"].get("fast_path") == "leitura_retomavel":
        read = resumable_reads.parse(goal)
        if not read:
            raise ValueError("Pedido de leitura incompatível.")
        initial = _checkpoint_id("read", task_id)
        if resume and not read[2]:
            goal = f'/retomar-leitura {initial} {read[0]}'
            read = resumable_reads.parse(goal)
            run = RunContext(goal, cancelled, deadline, budget=budget, max_actions=max_actions)
        token, texts, actions = resumable_reads.execute(
            run, ledger, read, session=session, initial_checkpoint=initial, structured=True, result_alias=task_id)
        from core.memory_retrieval import prompt_text
        return {"task_id": token, "session": session, "status": "verified", "goal_verified": True,
                "outputs": [{"node": index, "text": prompt_text(value), "trust": "data", "session": session}
                            for index, value in enumerate(texts, 1)],
                "nodes": list(range(1, len(texts) + 1)), "actions": actions, "artifacts": [],
                "exported": [], "model_usage": {"admitted_calls": 0, "tokens": 0, "cost_usd": 0.0},
                "paid_calls": 0, "verification_scope": "leitura integral dos caminhos solicitados"}

    document = document_workbook.request(goal)
    if document:
        source, token = document
        if resume and not token:
            token = _checkpoint_id("doc", task_id)
            if document_workbook.request(f'/planilha-documento "{source}" --retomar {token}') != (source, token):
                raise ValueError("Identificador de retomada de planilha inválido.")
            run = RunContext(f'/planilha-documento "{source}" --retomar {token}', cancelled,
                             deadline, budget=budget, max_actions=max_actions)
            run.task_id = token
        report = document_workbook.execute(run, ledger, source, session=session, resume=token,
                                           initial_checkpoint=_checkpoint_id("doc", task_id))
        return {**report, "artifacts": [report["artifacts"]], "session": session,
                "status": "verified", "goal_verified": True,
                "outputs": [], "nodes": [1, 2], "actions": run.runtime.actions, "exported": [],
                "model_usage": {"admitted_calls": 0, "tokens": 0, "cost_usd": 0.0}, "paid_calls": 0,
                "verification_scope": "origem, contagens e planilha reaberta"}
    from core.effect_observation import EffectObserver
    run.allowed_agents = tuple(sorted({node['agent'] for node in nodes}))
    if executor is None:
        from core.automation import AutomationEngine
        executor = AutomationEngine(headless=True)
    executor.authorized_task = goal
    executor.effect_scope, executor.effect_session = task_id, session
    executor.confirm_effect = lambda _question: False
    executor.should_stop = run.interrupted
    run.effect_observer = EffectObserver(executor)
    tails = {}
    for position, node in enumerate(nodes, 1):
        tails[node.get('logical_node', position)] = position

    def stage_for(index):
        node = nodes[index]
        agent = node['agent']
        steps = node.get('steps') or (node.get('params') or {}).get('steps')
        if not isinstance(steps, list) or len(steps) != 1:
            raise ValueError('Nova estratégia precisa de um passo declarativo validável.')
        step = steps[0]
        action, params = step['action'], step['params']
        templated = isinstance(params, dict) and bool(output_references(params))
        checked = validate_steps(agent, node, steps, goal)
        if ((not templated and not checked.approved) or not isinstance(params, dict) or action not in HEADLESS_ACTIONS
                or any(str(key).startswith('_') for key in params)
                or (not templated and authorize(agent, goal, action, params))):
            raise ValueError('Nova estratégia ultrapassa a política ou o contrato headless.')

        def concrete(inputs, agent=agent, action=action, params=params, node=node):
            if not templated:
                return params
            value = materialize(params, inputs, tails)
            if value is None:
                raise UnavailableBeforeEffect('output_unavailable')
            again = validate_steps(agent, node, [{'action': action, 'params': value}], goal)
            denied = authorize(agent, goal, action, value)
            if not again.approved or denied:
                raise RefusedBeforeEffect('Valor materializado recusado pela política: ' + (denied or again.feedback()))
            return value

        used = {}  # parâmetros concretos da última tentativa, para o recibo desta etapa

        def attempt(inputs, agent=agent, action=action):
            params = used['params'] = concrete(inputs)
            error = run.artifact_source_error(agent, [{'action': action, 'params': params}])
            if error and _consumes_sources(step['params'], nodes, tails, run.contract.sources, inputs):
                error = ''   # o artefato recebe o texto realmente lido da origem, não um conteúdo presumido
            if error:
                raise RefusedBeforeEffect(error)      # nada foi executado: é recusa, não falha de registro
            from core.panorama import activity
            executor.current_agent = agent
            activity("execution", agent=agent, action=action, status="started")
            result = run.execute_step(agent, action, params,
                lambda effective: executor.execute(action, effective),
                authorize_patch=lambda _patch: False, allow_directory=lambda _path: False, adaptive=False)
            verified = result.get("verified") and result.get("success")
            from core.panorama import verification_activity
            verification_activity(agent, action, result, "verified" if verified else "failed")
            if not verified:
                if result.get('effect_started') is False and result.get('outcome') == 'pre_effect_failure':
                    raise UnavailableBeforeEffect(result.get('failure_reason') or 'pre_effect_failure')
                raise LedgerUnavailable('Etapa sem resultado independente completo: ' + str(result.get('status', 'unverified')))
            return {**result, 'produced': produced_outputs(action, params, result)}

        def receipt(result, action=action):
            params = used.get('params', step['params'])
            # Não persiste textos de arquivos nem respostas completas.
            produced = dict(result.get('produced') or produced_outputs(action, params, result))
            produced.pop('text', None)   # o recibo persistente nunca guarda o texto lido; a retomada relê
            value = {'artifacts': result.get('artifacts', {}), 'source_evidence': result.get('source_evidence', {}),
                     'produced': produced}
            paths = list(value['artifacts'].get('files') or [])
            if value['artifacts'].get('folder'):
                paths.append(value['artifacts']['folder'])
            paths.extend(params[key] for key in ('path', 'destination') if key in params)
            bindings = []
            from core.automation_files import expand
            for path in sorted({expand(path) for path in paths}):
                identity = file_identity(path)
                if identity is None:
                    raise LedgerUnavailable('Resultado sem identidade persistente.')
                if action == 'read_file' and tuple(result.get('independent_check', {}).get('identity') or ()) != identity:
                    raise LedgerUnavailable('A fonte mudou antes da persistência do recibo.')
                directory = stat.S_ISDIR(identity[3])
                content = None if directory else bounded_content(path)
                if not directory and content is None:
                    raise LedgerUnavailable('Conteúdo sem hash estável.')
                bindings.append({'path': path, 'identity': list(identity[:4] if directory else identity), 'content': content})
            value['bindings'] = bindings
            if len(json.dumps(value, ensure_ascii=True).encode()) > 65536:
                raise LedgerUnavailable('Recibo excedeu o limite persistente.')
            return value

        def reconcile(saved, inputs, action=action, attempt=attempt):
            try:
                params = concrete(inputs)
            except (UnavailableBeforeEffect, RefusedBeforeEffect, LedgerUnavailable):
                return None  # sem a saída verificada do nó anterior não há como provar este passo
            from core.node_progress import binding_matches
            if not all(binding_matches(binding) for binding in saved.get('bindings', ())):
                return None
            if action == 'read_file':
                return attempt(inputs)  # leitura pode ser repetida; também consome orçamento
            check = independent_check(action, {**params, '_source_request': goal}, saved)
            if check and check.get('ok') and check.get('complete') is not False:
                return {**saved, 'success': True, 'verified': True, 'independent_check': check}
            return None

        return Stage((attempt,), read_only=action == 'read_file', receipt=receipt, reconcile=reconcile)
    stages = [stage_for(i) for i in range(len(nodes))]
    scope = ["headless-inventory-v1" if inventory else "headless-v1", session]
    with open_graph(run, ledger, task_id, nodes, stages,
                    scope=scope, resume=resume, persist_deadline=True,
                    stage_for=stage_for if patcher else None) as checkpoint:
        values = execute_graph(run, nodes, stages, checkpoint=checkpoint,
                               patcher=patcher, stage_for=stage_for if patcher else None)
        if inventory:
            exported = _deliver_requested(run, values, ledger, task_id, run.interrupted)
            if not exported:
                raise LedgerUnavailable("Entrega do inventário não comprovada.")
        from core.cli_context import record_completion
        record_completion(checkpoint, values, session)
    if not inventory:
        exported = _deliver_requested(run, values, ledger, task_id, cancelled)
    from core.memory_retrieval import prompt_text
    outputs = [{'node': node, 'text': prompt_text(value['result']), 'trust': 'data', 'session': session}
               for node, value in sorted(values.items()) if isinstance(value.get('result'), str)
               and value.get('independent_check', {}).get('method') == 'stable_text_excerpt']
    return {'task_id': task_id, 'session': session, 'status': 'verified',
            'outputs': outputs,
            'effect_nodes': [{'node': index, 'logical_node': node.get('logical_node', index),
                              'logical_step': node.get('logical_step', 1)} for index, node in enumerate(nodes, 1)],
            'nodes': sorted(values), 'actions': run.runtime.actions,
            'artifacts': [value.get('artifacts', {}) for value in values.values()],
            'exported': exported,
            'handoffs': _handoffs(nodes, values),
            'paid_calls': 0 if budget is None or budget.calls == 0 else None,
            'model_usage': {'admitted_calls': budget.calls if budget else 0,
                            'scope': 'current_process; persistent admission remains task-wide',
                            'tokens': budget.tokens if budget else 0,
                            'cost_usd': None if budget and budget._pending else budget.spent if budget else 0.0},
            'verification_scope': 'inventário e destino' if inventory else 'pós-condições dos passos declarados',
            'goal_verified': bool(inventory and exported)}


def _deliver_requested(run, values, ledger, task_id, cancelled):
    """Pasta de entrega pedida ("crie X na pasta Y"): mesma entrega do app (core/artifact_export.deliver).

    O artefato nasce no armazenamento gerenciado; sem esta cópia o headless respondia "verified" e a pasta
    pedida continuava vazia. Falha fecha: sem prova de entrega (SHA-256, criação exclusiva) não há sucesso.
    """
    contract = run.contract
    if contract.intent != 'deliver_artifact' or not contract.destination:
        return []
    documents = [record for value in values.values()
                 for record in ((value.get('artifacts') or {}).get('documents') or [])]
    if not documents:
        return []
    from core.artifact_export import deliver
    try:
        proofs = deliver(run, {'documents': documents}, ledger=ledger, task_id=task_id, should_stop=cancelled)
    except Exception as error:
        raise LedgerUnavailable('Entrega na pasta pedida não comprovada: ' + str(error)[:200]) from error
    if not proofs:
        raise LedgerUnavailable('Nenhum documento do formato pedido foi entregue na pasta pedida.')
    return [{key: proof[key] for key in ('path', 'size', 'sha256', 'method') if key in proof} for proof in proofs]


def _handoffs(nodes, values):
    from core.handoff import summary
    return summary(nodes, values)


def _source_copy_route(goal, contract):
    """"Leia X e crie um <formato> com o texto lido": o agente que produz o arquivo recebe a tarefa e
    _compose_source_content põe a leitura antes. O Maestro mandava a tarefa inteira ao agente de Arquivos, que só lê
    (POL-000). Resumo ou análise do conteúdo continuam com o Maestro."""
    from core.document_artifact import requested_format
    if contract.intent != 'deliver_artifact' or len(contract.sources) != 1 or not SOURCE_CONTENT.search(goal):
        return None
    fmt = requested_format(goal)
    if not fmt or fmt == 'xlsx':
        return None
    return {'analysis': 'Copiar o texto lido para um ' + fmt.upper(),
            'subtasks': [{'agent': 'CODE', 'task': goal, 'params': {}, 'original_task': goal}]}


def _compose_source_content(contract, nodes):
    """"Leia X e crie um documento com o conteúdo do arquivo": o host lê antes e passa o texto como dado.

    Sem isso o planejador compunha sem ter lido e o runtime recusava (artifact_source_error). Resumo ou análise
    não entram aqui: exigem o modelo depois da leitura.
    """
    from pathlib import Path
    if (contract.intent != 'deliver_artifact' or len(contract.sources) != 1
            or not SOURCE_CONTENT.search(contract.original)):
        return
    source = contract.sources[0]
    documents = [n for n in nodes if n['agent'] == 'CODE' and len(n['steps']) == 1
                 and n['steps'][0]['action'] == 'create_document']
    reads = [i for i, n in enumerate(nodes, 1) if [s.get('action') for s in n['steps']] == ['read_file']
             and _same_path(n['steps'][0]['params'].get('path', ''), source)]
    if len(documents) != 1 or not Path(source).is_file() or len(nodes) - len(reads) != 1:
        return
    node = documents[0]
    manifest = node['steps'][0].get('params', {}).get('manifest')
    if not isinstance(manifest, dict):
        return
    if isinstance(manifest.get('blocks'), list):
        manifest['blocks'].append({'type': 'paragraph', 'text': ''})
    else:
        paragraphs = manifest.get('paragraphs') if isinstance(manifest.get('paragraphs'), list) else []
        manifest['paragraphs'] = paragraphs + ['']
    if reads:                         # o modelo já propôs a leitura: o documento passa a depender dela
        nodes.remove(node)
        nodes.append(node)
        reads = [i for i, n in enumerate(nodes, 1) if n is not node]
        marker = '{output_text_%d}' % reads[0]
        node.pop('requires', None)
        node['depends_on'] = reads[0]
    else:
        nodes.insert(0, {'agent': 'FILE', 'task': f'Leia o arquivo "{source}"',
                         'steps': [{'action': 'read_file', 'params': {'path': source}}]})
        marker = '{output_text_1}'
        node['depends_on'] = 1
    if isinstance(manifest.get('blocks'), list):
        manifest['blocks'][-1]['text'] = marker
    else:
        manifest['paragraphs'][-1] = marker


def _compose_document_folder(contract, nodes):
    """Completa apenas uma entrega simples com criação explícita de pasta no pedido."""
    import re
    from pathlib import Path
    from core.artifact_export import check_destination
    from core.file_contracts import direct_steps

    if contract.intent != 'deliver_artifact' or not contract.destination or len(nodes) != 1:
        return
    node = nodes[0]
    if len(node['steps']) != 1 or node['steps'][0]['action'] not in ('create_document', 'create_workbook'):
        return
    match = re.match(r'^\s*((?:crie|cria)\s+a\s+pasta\s+"([^"\r\n]+)")\s+e,?\s+dentro\s+dela,?\s+',
                     contract.original, re.I)
    if not match or match[2] != contract.destination or contract.sources:
        return
    steps = direct_steps(match[1])
    if not steps:
        return
    destination = Path(contract.destination)
    check_destination(str(destination.parent))
    if destination.exists():
        check_destination(str(destination))
        return
    nodes.insert(0, {'agent': 'FILE', 'task': match[1], 'steps': steps})
    node['depends_on'] = 1


def _literal_document_plan(contract):
    """A literal TXT transfer is compiled without generating or guessing source text."""
    if (contract.intent != "deliver_artifact" or contract.expected != "md"
            or len(contract.sources) != 1 or not contract.destination):
        return None
    match = re.fullmatch(
        r'Leia (?:o arquivo )?"([^"\r\n]+)" e crie um documento Markdown na pasta '
        r'"([^"\r\n]+)" com o t[ií]tulo "([^"\r\n{}]{1,120})" contendo o texto lido[.]?',
        contract.original.strip(), re.I)
    if not match or match[1] != contract.sources[0] or match[2] != contract.destination:
        return None
    from pathlib import Path
    if Path(match[1]).suffix.casefold() != ".txt":
        return None
    return {"subtasks": [
        {"agent": "FILE", "task": "Ler a origem TXT indicada", "steps": [
            {"action": "read_file", "params": {"path": match[1]}}]},
        {"agent": "CODE", "task": "Entregar o texto lido em Markdown", "depends_on": 1, "steps": [
            {"action": "create_document", "params": {"format": "md", "manifest": {
                "name": "Documento", "title": match[3], "paragraphs": ["{output_text_1}"]}}}]}]}


def compile_goal(goal, session, *, budget, allow_models=False, conversation='', maestro=None, agents=None):
    """O mesmo Maestro/agentes propõe passos; a admissão continua nas políticas do executor."""
    from core.goal import Goal
    from core.lab_budget import RequestLimit, budget_scope
    from core.memory_types import access_scope
    contract = Goal.parse(goal)
    literal_plan = _literal_document_plan(contract)
    if literal_plan:
        result = {"goal": goal, "session": session, "plan": literal_plan}
        prepare(result)
        return result
    if contract.intent == "document_workbook":
        from core.document_workbook import plan
        result = {"goal": goal, "session": session, "plan": plan()}
        prepare(result)
        return result
    from core.inventory_plan import parse as inventory_request
    inventory = inventory_request(goal)
    if inventory:
        result = {"goal": goal, "session": session, "plan": inventory.plan(goal, include_steps=True)}
        prepare(result)
        return result
    from core.resumable_reads import parse as parse_reads, plan as read_plan
    batch = parse_reads(goal)
    if batch:
        result = {"goal": goal, "session": session, "plan": read_plan(batch[1])}
        prepare(result)
        return result
    if contract.intent == 'read_file':
        result = {'goal': goal, 'session': session, 'plan': {'subtasks': [
            {'agent': 'FILE', 'task': goal, 'steps': [{'action': 'read_file', 'params': {'path': contract.resource}}]}]}}
        prepare(result)
        return result

    from core.file_contracts import explicit_steps
    direct = explicit_steps(goal)
    if not direct:
        from core.native_workflows import compile_request
        native = compile_request(goal)
        direct = native['steps'] if native else None
    if direct:
        result = {'goal': goal, 'session': session, 'plan': {'subtasks': [
            {'agent': 'FILE', 'task': goal, 'steps': [{'action': step['action'], 'params': step['params']}
                                                      for step in direct]}]}}
        prepare(result)
        return result

    if not allow_models or budget.usd <= 0 or budget.calls_limit < 1:
        raise RequestLimit('Pedido exige planejamento: autorize modelos e forneça orçamento explícito; nada foi executado.')
    with budget_scope(budget), access_scope(session):
        if maestro is None:
            from agents.maestro import Maestro
            maestro = Maestro()
        from core.document_artifact import artifact_route
        # Mesma regra do app de desktop: formato explícito vai direto ao agente que o produz
        proposed = (artifact_route(goal, contract.sources) or _source_copy_route(goal, contract)
                    or maestro.analyze(goal, conversation=conversation))
        if proposed.get('empty_plan'):
            raise ValueError('O modelo não propôs nenhuma etapa; nada foi executado.')
        if proposed.get('error'):
            # O Maestro devolve falha de provedor/orçamento como dado; sem isto ela virava "recusa por política"
            raise PlannerUnavailable('Planejamento por modelo indisponível; nada foi executado. '
                                     + str(proposed.get('message') or '')[:200])
        if proposed.get('needs_clarification'):
            raise ValueError(proposed.get('question') or 'Pedido precisa de esclarecimento.')
        if not validate_plan(goal, proposed).approved:
            raise ValueError('Plano do Maestro recusado pelas políticas.')
        if agents is None:
            from agents.file_agent import FileAgent
            from agents.code_agent import CodeAgent
            from agents.data_agent import DataAgent
            agents = {'FILE': FileAgent(), 'CODE': CodeAgent(), 'DATA': DataAgent()}
        nodes = []
        for index, sub in enumerate(proposed['subtasks'], 1):
            if sub['agent'] not in agents:
                raise ValueError('O pedido exige agente fora das capacidades headless offline.')
            # Só caminho/pasta/arquivo de nó anterior é materializável sem inventar saída; texto lido recusa aqui.
            output_references(sub)
            plan = _planner(agents[sub['agent']])({**sub, 'original_task': goal}, context=conversation)
            steps = plan.get('steps')
            checked = validate_steps(sub['agent'], sub, steps, goal)
            if not checked.approved:
                raise ValueError(checked.feedback())
            node = {'agent': sub['agent'], 'task': sub['task'], 'steps': steps}
            for key in ('depends_on', 'requires'):
                if key in sub:
                    node[key] = deepcopy(sub[key])
            nodes.append(node)
        _compose_document_folder(contract, nodes)
        _compose_source_content(contract, nodes)
        from core.handoff import build as build_handoff
        for node in nodes:
            node['handoff'] = build_handoff(goal, contract, node, budget)
        result = {'goal': goal, 'session': session, 'plan': {'subtasks': nodes}}
        prepare(result)
        _refuse_read_only_for_effect(goal, nodes)
        return result


# Verbos de leitura: só com eles um plano que apenas lê responde ao pedido.
_READ_REQUEST = re.compile(r"\b(?:leia|ler|lê|leitura|mostr\w*|veja|ver|confir\w*|verifi\w*|resum\w*|consult\w*|"
                           r"conteúdo|conteudo|o que (?:tem|está|esta|diz)|extra[ií]\w*)\b", re.I)
_READ_ONLY = frozenset({'read_file'})
_ARTIFACT_ACTIONS = frozenset({'create_document', 'create_workbook', 'create_source_report', 'create_project',
                               'edit_project'})


def _refuse_read_only_for_effect(goal, nodes):
    """Plano do modelo que só lê, para pedido que não pede leitura, é recusado em vez de "verified".

    Achado da execução paga: "Execute o arquivo X.bat" virou só read_file e o headless respondia "verified".
    Nada rodou, mas o status afirmava o pedido. Pedidos de leitura (ler, mostrar, conferir, resumir...) seguem.
    """
    steps = [step for node in nodes for step in node.get('steps') or () if isinstance(step, dict)]
    actions = [step.get('action') for step in steps]
    # O caminho lido sai do texto: uma pasta chamada "verificacao" não transforma "execute" em pedido de leitura
    words = goal.replace('\\', '/')
    for path in filter(None, ((step.get('params') or {}).get('path') for step in steps)):
        words = words.replace(str(path).replace('\\', '/'), ' ')
    if actions and all(action in _READ_ONLY for action in actions) and not _READ_REQUEST.search(words):
        raise ValueError('O plano só lê arquivos; a ação pedida não tem etapa executável aqui. Nada foi alterado.')
    # "Leia X e resuma em um documento Markdown": ler não entrega o documento (eval v2, V09)
    from core.goal import Goal
    if Goal.parse(goal).intent == 'deliver_artifact' and not set(actions) & _ARTIFACT_ACTIONS:
        raise ValueError('O plano não produz o artefato pedido; nada foi entregue.')


def model_patch(goal, state, *, budget, session):
    """Proposta por objetivo, compilada por agentes existentes antes de persistir o patch."""
    from core.ai_client import get_client
    from core.config import get_config
    from core.lab_budget import budget_scope
    from core.memory_types import access_scope
    from core.objective_replanner import propose_graph_patch
    from agents.file_agent import FileAgent
    from agents.code_agent import CodeAgent
    from agents.data_agent import DataAgent
    agents = {'FILE': FileAgent(), 'CODE': CodeAgent(), 'DATA': DataAgent()}
    allowed = {node['agent'] for node in state['plan']}
    with budget_scope(budget), access_scope(session):
        patch = propose_graph_patch(get_client(), get_config().get_model('maestro'), goal, state, allowed)
        if patch is None:
            return None
        for raw in list(patch.get('add') or []) + [row['with'] for row in patch.get('replace') or []]:
            agent = raw.get('agent')
            if agent not in agents or agent not in allowed:
                raise ValueError('Replanejamento propôs domínio fora do escopo inicial.')
            planned = _planner(agents[agent])({**raw, 'original_task': goal}, context='')
            steps = planned.get('steps')
            checked = validate_steps(agent, raw, steps, goal)
            if not checked.approved or len(steps) != 1:
                raise ValueError('Estratégia alternativa sem passo headless admissível.')
            raw['params'] = {'steps': steps}
        return patch
