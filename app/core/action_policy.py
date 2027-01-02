"""Execution-time domain authorization. Model-generated steps cannot choose their owner."""
import re

from core import tool_registry
from core.file_contracts import FIELDS, request_roots, validate

TOOLS = {
    'CODE': {'work_task', 'create_project', 'create_document', 'create_source_report', 'edit_project', 'revert_project', 'wait'},
    'DATA': {'create_workbook', 'create_document', 'wait'},
    'FILE': set(FIELDS) | {'work_task', 'wait'},
    'WEB': {'open_url', 'browser_task', 'browser_click', 'browser_read', 'web_goto', 'web_new_tab',
            'web_click', 'web_type', 'web_key', 'web_read', 'wait', 'wait_for_window', 'focus_window'},
    'DESKTOP': {'app_search', 'open_app', 'app_type', 'replace_document_literal', 'blank_document', 'app_task', 'open_path', 'open_in_editor',
                'close_app', 'focus_window', 'type_text', 'hotkey', 'media', 'click', 'vision_click',
                'vision_type', 'vision_analyze', 'vision_verify', 'uia_click',
                'uia_type', 'wait', 'wait_for_window', 'wait_for_element', 'screenshot'},
    # Claude Code / Codex numa pasta escolhida pela pessoa (core/coding_agents.py)
    'EXTCODE': {'ext_code_task', 'wait'},
}


# Atalhos que abrem uma superficie onde texto digitado + Enter EXECUTA (Executar, Iniciar/busca,
# menu Win+X com terminal, Gerenciador de Tarefas > Executar nova tarefa). Nenhuma rotina precisa deles.
BLOCKED_HOTKEYS = ({"win"}, {"win", "r"}, {"win", "x"}, {"win", "s"}, {"win", "q"},
                   {"ctrl", "esc"}, {"ctrl", "shift", "esc"})


def blocked_hotkey(keys) -> bool:
    from core.action_risk import norm_keys
    return set(norm_keys(keys)) in BLOCKED_HOTKEYS


# Atalhos que tiram a pessoa do que faz ou fecham a janela: só quando o pedido dela fala disso. "em Este Computador"
# virou Win+L no plano do modelo pequeno.
_ONLY_ASKED = (({"win", "l"}, r"bloque|\btrav|\block"), ({"alt", "f4"}, r"\bfech|\bencerr|\bsai|\bclose|\bquit"))


def unasked_hotkey(keys, task: str) -> bool:
    from core.action_risk import norm_keys
    from core.lexicon import norm
    pressed = set(norm_keys(keys))
    return any(pressed == combo and not re.search(words, norm(task or "")) for combo, words in _ONLY_ASKED)


# Só o laço de Arquivos e Código faz (core/work_loop). Fora dele nenhum plano pode pedir.
IN_LOOP = tool_registry.in_loop()


def authorize(agent, task, action, params, *, file_scope=None, in_loop=False):
    """in_loop: quem chama é o laço, que informa em file_scope o que já é do pedido."""
    if action not in TOOLS.get(agent, set()) and not (in_loop and agent == 'FILE' and action in IN_LOOP):
        return f'Ferramenta {action} nao autorizada para {agent or "contexto ausente"}.'
    if action == "work_task":
        return ''                          # cada ação de dentro passa por aqui de novo, com o próprio caminho
    if action == "replace_document_literal":
        from core.chat_targets import replace_notepad
        text = replace_notepad(task)
        if text is None or params.get("text") != text:
            return "A substituição exige o texto literal do pedido e uma aba da conversa."
    if action == 'create_source_report':
        from core.source_report import request
        source = request(task)
        if source is None or (params or {}).get('source') != source:
            return 'A origem do relatório deve corresponder ao caminho explícito do pedido.'
    if action == 'create_source_report' and (params or {}).get('format', 'pdf') not in ('pdf', 'docx'):
        return 'Formato de documento não suportado pelo renderizador local.'
    if action == 'create_document':
        from core.document_artifact import DOCUMENT_FORMATS
        if (params or {}).get('format', 'pdf') not in DOCUMENT_FORMATS:
            return 'Formato de documento não suportado pelo renderizador local.'
    from core.egress import offline
    if offline() and (agent == "EXTCODE" or (agent == "WEB" and action not in {"browser_read", "wait"})
                      or (agent == "DESKTOP" and action not in {"wait", "wait_for_window", "wait_for_element"})
                      or action in tool_registry.needs_network()):
        return "Modo offline: a ferramenta depende de aplicação externa sem isolamento de rede."
    if action == 'hotkey' and blocked_hotkey((params or {}).get('keys')):
        return 'Atalho bloqueado: abre Executar/Iniciar/terminal, onde digitar executa comandos.'
    if action == 'hotkey' and unasked_hotkey((params or {}).get('keys'), task):
        return 'Atalho recusado: bloquear a tela ou fechar a janela só quando o pedido diz isso.'
    if action == "create_empty_file":
        from core.file_objective import parse_empty
        selection = parse_empty(task)
        if not selection or params not in [step["params"] for step in selection.steps()]:
            return "Criação vazia exige nome e destino literais do pedido."
    if agent == 'FILE' and action != 'wait':
        from core.paths import is_network_path
        import os
        paths = [value for key, value in params.items() if key in ("path", "source", "destination") and isinstance(value, str)]
        if any(is_network_path(os.path.expandvars(os.path.expanduser(value))) for value in paths):
            return "Caminho de rede recusado antes do acesso."
        if in_loop:
            from core.file_contracts import protected, validate_work
            denied = next(filter(None, map(protected, paths)), '')
            if denied or action in IN_LOOP:
                return denied or ('' if 'path' not in params else validate_work(action, params['path'], file_scope, task))
        from agents.file_agent import _has_explicit_confirmation
        roots = request_roots(task) if file_scope is None else file_scope
        allow_delete = file_scope is None and _has_explicit_confirmation(task)
        return validate([{'action': action, 'params': params}], roots, allow_delete)
    if action == 'ext_code_task':
        from core.coding_agents import folder_error
        return folder_error((params or {}).get('folder'))
    return ''
