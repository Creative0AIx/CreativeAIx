"""Incidente 2026-11-17: o Codex criou o site em "Nova pasta (2)", mas "abra novamente" abriu o site de "Nova pasta".

Causa: o caminho citado era limpo com rstrip(".,;)"), que arrancava o ")" de "(2)"; "Nova pasta (2" nao existia, a
ultima palavra era cortada e sobrava "Nova pasta", uma pasta vizinha que existia (outro projeto). Correcao: um so
resolvedor (core.paths.existing_prefix) que so corta palavras de continuacao da frase; caminho citado que nao
existe vira pergunta, nunca outra pasta.
"""

import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace

from core.paths import existing_prefix


class FolderSuffixIncident(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.old = os.path.join(self.root, "Nova pasta")          # projeto anterior (Hogwarts)
        self.new = os.path.join(self.root, "Nova pasta (2)")      # projeto pedido (F1)
        for folder in (self.old, self.new):
            os.makedirs(folder)
            with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
                f.write("<html></html>")
        self.new_slash = self.new.replace(os.sep, "/")

    def test_resolver_keeps_the_parenthesized_suffix(self):
        for tail in ("", " no navegador", ".", " e depois abre o site", ") ", " com o Codex"):
            self.assertEqual(existing_prefix(self.new_slash + tail), os.path.normpath(self.new), repr(tail))

    def test_missing_cited_folder_never_falls_back_to_a_sibling(self):
        missing = os.path.join(self.root, "Nova pasta (3)").replace(os.sep, "/")
        self.assertIsNone(existing_prefix(missing))
        self.assertIsNone(existing_prefix(missing + " no navegador"))
        self.assertIsNone(existing_prefix(os.path.join(self.root, "Nova pasta Final").replace(os.sep, "/")))

    def test_reading_understands_the_sentence_after_the_path(self):
        """"em quais arquivos da pasta C:\\x aparece a palavra y?" não achava a pasta citada."""
        work = os.path.join(self.root, "obra")
        os.makedirs(work)
        said = work + " aparece a palavra cimento"
        self.assertEqual(existing_prefix(said, reading=True), os.path.normpath(work))
        self.assertIsNone(existing_prefix(said))                       # agir sobre o caminho segue estrito
        for tail in ("Nova pasta (3) tem algo", "Nova pasta Final", "Nova pasta antiga", "Nova pasta (3)"):
            self.assertIsNone(existing_prefix(os.path.join(self.root, tail), reading=True), tail)

    def test_unquoted_move_is_scoped_to_the_cited_file_folder(self):
        """A frase inteira virava o caminho liberado e todo plano caía "fora do escopo"."""
        from core.file_contracts import request_roots, validate
        source = os.path.join(self.new, "index.html")
        inside = os.path.join(self.new, "antigos")
        roots = request_roots(f"mova o arquivo {source} para uma subpasta chamada antigos")
        plan = [{"action": "create_folder", "params": {"path": inside}},
                {"action": "move_file", "params": {"source": source,
                                                   "destination": os.path.join(inside, "index.html")}}]
        self.assertEqual(validate(plan, roots), "")
        outside = [{"action": "move_file", "params": {"source": source,
                                                      "destination": os.path.join(self.old, "index.html")}}]
        self.assertIn("fora do escopo", validate(outside, roots))
        # ler um arquivo citado continua liberando só ele
        self.assertIn("fora do escopo", validate(
            [{"action": "read_file", "params": {"path": os.path.join(self.new, "outro.txt")}}],
            request_roots(f"leia o arquivo {source} e resuma")))

    def test_reopen_request_opens_the_cited_project(self):
        """O pedido real, como o resolvedor da conversa o reescreveu."""
        from core.existing_targets import existing_plan
        for task in (f"abrir novamente no navegador o arquivo index.html do projeto em {self.new_slash}",
                     f"abrir o index.html do projeto em {self.new_slash} no navegador"):
            plan = existing_plan(task, SimpleNamespace(code={"folder": self.old}, folder=None, turns=[]))
            path = plan["subtasks"][0]["params"]["existing"]["path"]
            self.assertEqual(os.path.dirname(os.path.normpath(path)), os.path.normpath(self.new), task)

    def test_plain_open_keeps_the_exact_folder_without_a_project(self):
        from core.existing_targets import existing_plan
        plan = existing_plan(f'Abra a pasta "{self.new_slash}"')
        target = plan["subtasks"][0]["params"]["existing"]["path"]
        self.assertEqual(os.path.normpath(target), os.path.normpath(self.new))
        missing = self.new_slash.replace("(2)", "(3)")
        self.assertTrue(existing_plan(f"Abra a pasta {missing}")["needs_clarification"])
        self.assertIsNone(existing_plan(f"Abra a pasta {self.new_slash} e depois mova um arquivo"))

    def test_reopen_with_missing_cited_folder_asks_instead_of_using_the_old_project(self):
        from core.existing_targets import existing_plan
        missing = os.path.join(self.root, "Nova pasta (3)").replace(os.sep, "/")
        plan = existing_plan(f"abra o site do projeto em {missing} no navegador",
                             SimpleNamespace(code={"folder": self.old}, folder=None, turns=[]))
        self.assertTrue(plan.get("needs_clarification"))
        self.assertIn("Nova pasta (3)", plan["question"])

    def test_codex_never_writes_in_a_sibling_folder(self):
        from unittest.mock import patch
        from agents.extcode_agent import extcode_plan
        session = SimpleNamespace(code={"folder": self.old}, folder=None, turns=[])
        # No gate a pasta temporaria fica dentro do app, que a politica (folder_error) recusa de proposito; aqui
        # o que se testa e a escolha da pasta, nao essa regra.
        self.enterContext(patch("agents.extcode_agent.folder_error", return_value=""))
        plan = extcode_plan(f"Faça um site sobre Fórmula 1 com o Codex na pasta {self.new_slash}", session)
        self.assertEqual(os.path.normpath(plan["subtasks"][0]["params"]["folder"]), os.path.normpath(self.new))
        missing = os.path.join(self.root, "Nova pasta (3)").replace(os.sep, "/")
        asked = extcode_plan(f"Faça um site sobre Fórmula 1 com o Codex na pasta {missing}", session)
        self.assertTrue(asked.get("needs_clarification"))
        self.assertFalse(asked.get("subtasks"))

class CreateIsNotOpenTests(unittest.TestCase):
    """Chat real (15/12/2026): "crie um site ... em C:\\...\\Desktop\\site-novo (index.html...; abre direto no
    navegador)" caía em "abrir o que existe" e respondia "Não encontrei a pasta" em loop, repetindo a pergunta."""

    def test_creation_request_that_mentions_opening_is_not_an_open_request(self):
        from core.existing_targets import existing_plan
        task = (r"Criar um site profissional sobre a Mochi em C:\Users\x\Desktop\site-gata-siamesa-inexistente "
                r"(index.html, styles.css, script.js; abre direto no navegador, sem build)")
        self.assertIsNone(existing_plan(task))

    def test_opening_what_was_created_is_still_an_open_request(self):
        from core.existing_targets import existing_plan
        plan = existing_plan(r"abra no navegador o site que voce criou em C:\Users\x\Desktop\site-inexistente-xyz")
        self.assertTrue(plan and plan.get("needs_clarification"))

    def test_question_shows_only_the_path_once(self):
        from core.existing_targets import _shown
        raw = r"C:\Users\x\Desktop\site-charlotte (index.html, styles.css), sem build. Confere o caminho"
        self.assertEqual(_shown(raw), r"C:\Users\x\Desktop\site-charlotte")
        self.assertEqual(_shown(r"C:\Users\x\Nova pasta (2)"), r"C:\Users\x\Nova pasta (2)")



class ContinueIsACodeChangeTests(unittest.TestCase):
    """Chat real (15/12/2026): "continuar criando o site" virou "Continuar e aprimorar o site..." e o agente de código
    respondia "Não criei nem alterei nada" porque só aceitava uma lista curta de verbos."""

    def test_continuation_and_polish_verbs_change_the_project(self):
        from agents.code_agent import _CHANGE, _asks_to
        for text in ("Continuar e aprimorar o site estático já existente", "finalize o site", "refine o layout",
                     "complete a página de contato", "deixe o design mais avançado"):
            with self.subTest(text):
                self.assertTrue(_asks_to(_CHANGE, text))

    def test_viewing_is_still_not_a_change(self):
        from agents.code_agent import _CHANGE, _asks_to
        for text in ("abra o site no navegador", "verifique o site", "mostre a pasta do projeto"):
            with self.subTest(text):
                self.assertFalse(_asks_to(_CHANGE, text))



class AnsweredFolderReplacesAskedFolderTests(unittest.TestCase):
    """Chat real (15/12/2026, C3): "C:\\...\\Creative AIx crie nessa pasta" era anexado ao pedido e o caminho antigo
    continuava valendo, então a mesma pergunta voltava."""

    def test_answer_with_existing_folder_replaces_the_missing_one(self):
        from core.followup import with_answer
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "Creative AIx")
            os.mkdir(target)
            task = r"abra no navegador o site em C:\Users\x\Desktop\site-charlotte-xyz (index.html)"
            question = r"Não encontrei a pasta C:\Users\x\Desktop\site-charlotte-xyz. Confere o caminho para eu abrir a certa?"
            merged = with_answer(task, question, target + " quero que voce mude de pasta, crie nessa pasta")
            self.assertIn(target + " (index.html)", merged)
            self.assertNotIn(r"Desktop\site-charlotte-xyz (index", merged.split(" — ")[0])

    def test_answer_without_a_real_folder_keeps_the_request(self):
        from core.followup import with_answer
        task = r"abra a pasta C:\Users\x\Desktop\nao-existe-abc"
        question = r"Não encontrei a pasta C:\Users\x\Desktop\nao-existe-abc. Confere o caminho para eu abrir a certa?"
        merged = with_answer(task, question, r"C:\Users\x\tambem-nao-existe-abc")
        self.assertTrue(merged.startswith(task))



class UnrequestedOpenTests(unittest.TestCase):
    """Chat real (15/12/2026, C7): o plano do site do interclasse terminava em "e abrir no VS Code" sem a pessoa
    pedir. O prompt do Maestro afirmava que o CODE "abre o VS Code", o que não é mais verdade."""

    def test_maestro_no_longer_says_code_opens_the_editor_and_forbids_unrequested_opens(self):
        from agents.maestro import PROMPT
        self.assertNotIn("abre o\n   VS Code", PROMPT)
        self.assertNotIn("ja cria os arquivos e abre", PROMPT)
        self.assertIn("So acrescente abrir (VS Code, navegador, pasta) quando a pessoa PEDIU abrir", PROMPT)



class ResolverDoesNotInventPlacesTests(unittest.TestCase):
    """Chat real (15/12/2026, C9): o "Entendi:" acrescentava pasta e detalhes que a pessoa não disse, e o
    executor tratava como restrição."""

    def resolve(self, said, rewritten):
        import json
        from core.followup import resolve
        from core.session import Session
        session = Session()
        session.add_turn("crie um site sobre a Charlotte", "crie um site sobre a Charlotte", "new", ["CODE"], True, "feito")
        llm = lambda system, user: json.dumps({"kind": "new", "task": rewritten, "target": "none"})
        return resolve(said, session, llm=llm)

    def test_invented_folder_is_dropped(self):
        out = self.resolve("agora faz outro sobre o interclasse",
                           r"criar um site sobre o interclasse em C:\Users\x\Projetos\interclasse com React")
        self.assertEqual(out["task"], "agora faz outro sobre o interclasse")

    def test_folder_the_person_said_is_kept(self):
        said = r"agora faz outro sobre o interclasse em C:\Users\x\Projetos"
        out = self.resolve(said, r"criar um site sobre o interclasse em C:\Users\x\Projetos")
        self.assertIn("criar um site sobre o interclasse", out["task"])


if __name__ == "__main__":
    unittest.main()
