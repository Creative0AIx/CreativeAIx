"""O "done" do piloto contra a tela: os casos medidos na linha de base de 31/12."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core import pilot_proof as P
from core.action_risk import ui_risk

INBOX = "https://mail.google.com/mail/u/0/#inbox"
OPENED = INBOX + "/FMfcgzQcqRkBvWnLpTzXhYdM"
OTHER = INBOX + "/FMfcgzQcqRkBvWnLpTzXhAAA"
BANK_ROW = "unread, Banco Exemplo , Pagamento de fatura realizado , Wed, Dec 30, 2026, 9:12 AM"
BANK_OLD_ROW = "unread, Banco Exemplo , Sua fatura fechou , Tue, Dec 29, 2026, 9:12 AM"
ASKED = "clique no email do banco exemplo do dia 30 de dezembro"
SCHOOL = "clica pra mim email da faculdade"
IN = P.Page("Caixa de entrada - aluno@faculdade.exemplo - Gmail", INBOX, ("Banco Exemplo", "Dec 30"))


def click(name, role="linha", page=0, moved=True):
    return P.Act("click", role, name, page, moved)


class JudgeTests(unittest.TestCase):
    def state(self, request, pages, acts=(), goal="", **options):
        return P.judge(request, pages, acts, goal, **options)["state"]

    def test_name_in_the_inbox_list_is_not_the_opened_message(self):
        seen = P.judge(ASKED, [IN])
        self.assertEqual((seen["state"], seen["wanted"]), (P.MISSING, "banco exemplo de 30/12"))

    def test_clicking_the_row_that_names_sender_and_date_proves_it(self):
        page = P.Page("Pagamento de fatura realizado - Gmail", OPENED, ("Banco Exemplo", "Wed, Dec 30, 9:12 AM"))
        self.assertEqual(self.state(ASKED, [IN, page], [click(BANK_ROW)]), P.PROVEN)
        # clicou na linha certa e depois voltou para a lista: a mensagem não está mais aberta
        back = P.Act("back", page=1, moved=True)
        self.assertEqual(self.state(ASKED, [IN, page, IN], [click(BANK_ROW), back]), P.MISSING)

    def test_the_message_of_another_day_does_not_count(self):
        page = P.Page("Sua fatura fechou - Gmail", OPENED, ("Banco Exemplo", "Tue, Dec 29, 9:12 AM"))
        self.assertEqual(self.state(ASKED, [IN, page], [click(BANK_OLD_ROW)]), P.MISSING)

    def test_a_day_without_the_month_is_a_date_not_a_word(self):
        """"dia 30" virava o termo "30", e "30 reais" ou "(30)" no título o provavam."""
        asked = "clique no e-mail do banco do dia 30"
        full = P.Page("Banco (30) - Gmail", INBOX, ("Banco",))
        self.assertEqual(self.state(asked, [full]), P.MISSING)
        page = P.Page("Oferta de 30 reais - Gmail", OPENED, ("Banco", "Tue, Dec 29, 2026, 9:12 AM"))
        row = "Banco , Oferta de 30 reais , Tue, Dec 29, 2026, 9:12 AM"
        self.assertEqual(self.state(asked, [IN, page], [click(row)]), P.MISSING)

    def test_a_date_quoted_in_the_subject_is_not_the_date_of_the_message(self):
        row = "Banco Exemplo , Sua fatura vence em 30/12 , Tue, Dec 29, 2026, 9:12 AM"
        page = P.Page("Sua fatura vence em 30/12 - Gmail", OPENED, ("Banco Exemplo", "Tue, Dec 29, 2026, 9:12 AM"))
        self.assertEqual(self.state(ASKED, [IN, page], [click(row)]), P.MISSING)

    def test_the_account_address_in_the_title_is_not_the_sender(self):
        """K1: o Gmail põe a conta no título da caixa de entrada."""
        self.assertEqual(self.state(SCHOOL, [IN]), P.MISSING)
        page = P.Page("Sua fatura fechou - aluno@faculdade.exemplo - Gmail", OPENED, ("Banco Exemplo",))
        self.assertEqual(self.state(SCHOOL, [page]), P.MISSING)

    def test_label_filter_or_search_with_the_name_is_not_the_message(self):
        """K2: marcador, filtro e busca têm o nome do remetente e não abrem mensagem nenhuma."""
        for url in ("#label/faculdade", "#search/faculdade", "#label/faculdade/p2", "#category/faculdade"):
            for role in ("link", "botao", "item", "linha"):
                with self.subTest(url=url, role=role):
                    page = P.Page("faculdade - Gmail", INBOX.split("#")[0] + url, ("Faculdade",))
                    self.assertEqual(self.state(SCHOOL, [IN, page], [click("Faculdade", role)]), P.MISSING)

    def test_sender_panel_inside_another_open_message_is_not_the_message(self):
        """K2: com a mensagem anterior aberta, o piloto abria só o painel do remetente."""
        page = P.Page("Pagamento de fatura - Gmail", OPENED, ("Banco Exemplo", "Faculdade"))
        for moved in (True, False):
            with self.subTest(moved=moved):
                self.assertEqual(self.state(SCHOOL, [page, page], [click("Faculdade", "botao", moved=moved)]), P.MISSING)

    def test_another_message_opened_from_an_open_one(self):
        before, after = P.Page("Fatura - Gmail", OPENED), P.Page("Sua rematrícula - Gmail", OTHER, ("Faculdade",))
        self.assertEqual(self.state(SCHOOL, [before, after], [click("Faculdade , Sua rematrícula")]), P.PROVEN)
        # o elemento clicado não trazia o remetente, mas a mensagem que ele abriu traz
        self.assertEqual(self.state(SCHOOL, [before, after], [click("Sua rematrícula", "link")]), P.PROVEN)

    def test_already_open_message_counts_by_its_title(self):
        self.assertEqual(self.state(SCHOOL, [P.Page("Faculdade: Sua rematrícula - Gmail", OPENED)]), P.PROVEN)

    def test_how_the_person_points_at_the_message_is_not_part_of_its_name(self):
        """31/12: a mensagem certa abriu e o app disse que não conferiu, porque cobrava a palavra "enviado"."""
        row = "unread, Café em Código , Nova mensagem , Mon, Dec 28, 2026, 7:47 PM"
        self.assertEqual(self.state("clique no email enviado por cafe em codigo no dia 28",
                                    [IN, P.Page("Nova mensagem - Gmail", OPENED)], [click(row)]), P.PROVEN)

    def test_sender_that_is_also_a_known_site_is_still_the_sender(self):
        row = "GitHub , Security alert , Wed, Dec 30, 2026, 9:12 AM"
        page = P.Page("Security alert - Gmail", OPENED)
        self.assertEqual(self.state("clica no email do github", [IN, page], [click(row)]), P.PROVEN)
        self.assertEqual(self.state("clica no email do github", [IN]), P.MISSING)

    def test_opening_a_site_is_proven_by_its_address(self):
        asked = "abre meu gmail no navegador"
        self.assertEqual(self.state(asked, [IN]), P.PROVEN)
        self.assertEqual(self.state(asked, [P.Page("Nova aba", "https://www.google.com")]), P.MISSING)
        self.assertEqual(self.state("abra o site exemplo.org", [P.Page("Início", "https://www.exemplo.org/a")]), P.PROVEN)
        self.assertEqual(self.state("abra o site exemplo.org", [P.Page("exemplo.org", "https://outro.org")]), P.MISSING)

    def test_a_search_page_repeats_the_request_in_its_title(self):
        asked = "abre o edital de matricula"
        found = P.Page("edital de matricula - Pesquisa Google", "https://www.google.com/search?q=edital+de+matricula")
        inside = P.Page("Busca: edital de matricula", "https://faculdade.exemplo/busca?q=edital+de+matricula")
        opened = P.Page("Edital de Matrícula 2027", "https://faculdade.exemplo/edital")
        self.assertEqual(self.state(asked, [found]), P.MISSING)
        self.assertEqual(self.state(asked, [inside]), P.MISSING)
        self.assertEqual(self.state(asked, [found, opened], [P.Act("goto", moved=True)]), P.PROVEN)

    def test_conversation_row_opens_without_changing_the_address(self):
        page = P.Page("WhatsApp", "https://web.whatsapp.com/", ("Maria",))
        asked = "abre maria"
        self.assertEqual(self.state(asked, [page, page], [click("Maria oi, tudo bem? 10:02", moved=False)]), P.PROVEN)
        self.assertEqual(self.state(asked, [page, page], [click("Maria", "botao", moved=False)]), P.MISSING)

    def test_requests_that_opening_cannot_prove_are_left_unknown(self):
        acts = [click("qualquer", "link")]
        for asked in ("clica no segundo vídeo", "pesquise receita de bolo", "me diga o preço do dólar",
                      "abre o vídeo da Anitta", "abre o g1 e a calculadora", "qual a diferença entre X e Y?"):
            with self.subTest(asked=asked):
                self.assertEqual(self.state(asked, [P.Page("x", INBOX)] * 2, acts), P.UNKNOWN)

    def test_courtesy_and_hyphen_do_not_hide_the_request(self):
        for asked in ("por favor, clica no e-mail da faculdade", "clica no e-mail da faculdade, por favor"):
            with self.subTest(asked=asked):
                self.assertEqual(self.state(asked, [IN]), P.MISSING)


class CompoundTests(unittest.TestCase):
    """K4: o "done" do primeiro passo encerrava o pedido inteiro."""
    ROW = "Faculdade , Sua rematrícula , Wed, Dec 30, 2026, 9:12 AM"
    MAIL = P.Page("Sua rematrícula - Gmail", OPENED)

    def test_each_part_is_charged(self):
        asked = "abre o gmail e clica no email da faculdade"
        first = P.judge(asked, [IN])
        self.assertEqual((first["state"], first["done"], first["wanted"]), (P.MISSING, ["Abri o Gmail"], "faculdade"))
        both = P.judge(asked, [IN, self.MAIL], [click(self.ROW)])
        self.assertEqual((both["state"], both["done"]), (P.PROVEN, ["Abri o Gmail", "Abri “Sua rematrícula”"]))

    def test_a_part_that_asks_for_an_effect_needs_an_act(self):
        for asked in ("abre o gmail e escreve um email", "abre o gmail, depois responde a faculdade",
                      "entra no gmail; escreva para a faculdade"):
            with self.subTest(asked=asked):
                seen = P.judge(asked, [IN])
                self.assertEqual((seen["state"], seen["undone"]), (P.MISSING, True))
                # abrir a janela de escrever não é escrever
                self.assertEqual(P.judge(asked, [IN, IN], [click("Escrever", "botao", moved=False)])["state"], P.MISSING)
                typed = P.judge(asked, [IN, IN], [P.Act("type", "campo", "Corpo da mensagem")])
                self.assertEqual(typed["state"], P.UNKNOWN)

    def test_the_middle_item_counts_after_moving_on_and_the_last_must_be_on_screen(self):
        asked = "abre o email da faculdade, depois o do banco"
        bank = P.Page("Pagamento de fatura - Gmail", OTHER)
        acts = [click(self.ROW), P.Act("back", page=1, moved=True), click(BANK_ROW, page=2)]
        self.assertEqual(P.judge(asked, [IN, self.MAIL], acts[:1])["state"], P.MISSING)
        self.assertEqual(P.judge(asked, [IN, self.MAIL, IN, bank], acts)["state"], P.PROVEN)

    def test_names_and_lists_are_not_split(self):
        self.assertEqual([p.text for p in P.parts("escreve leite, ovos e farinha")], ["escreve leite, ovos e farinha"])
        self.assertEqual([p.text for p in P.parts('digita "abre e fecha, clica" no campo')],
                         ['digita "abre e fecha, clica" no campo'])

    def test_a_step_of_a_larger_plan_answers_only_for_its_part(self):
        asked = "abre o gmail e fecha o bloco de notas"
        self.assertEqual(P.judge(asked, [IN], (), "abrir o gmail")["state"], P.PROVEN)
        self.assertEqual(P.judge(asked, [IN])["state"], P.MISSING)

    def test_a_goal_that_lost_the_detail_does_not_forgive_the_request(self):
        self.assertEqual(P.judge(SCHOOL, [IN], (), "clicar na mensagem")["state"], P.MISSING)

    def test_who_he_is_comes_from_the_conversation(self):
        seen = P.judge("clica nele", [IN], (), "clica no email da faculdade")
        self.assertEqual((seen["state"], seen["wanted"]), (P.MISSING, "faculdade"))

    def test_window_that_closed_does_not_finish_the_rest(self):
        from core.app_pilot import _gone_result
        done = _gone_result("feche o Word", 3, ["click"], "feche o Word")
        self.assertEqual(done["status"], "done")
        asked = "feche o Word e abra a calculadora"
        half = _gone_result(asked, 3, ["click"], asked)
        self.assertEqual((half["ok"], half["status"]), (False, "partial"))
        self.assertEqual(half["say"], "Fechei a janela, mas não fiz esta parte: “abra a calculadora”.")


class OutcomeTests(unittest.TestCase):
    def end(self, request, pages, acts=(), say="Tudo certo."):
        return P.conclude(P.judge(request, pages, acts), acts, say, "dado lido")

    def test_success_claim_from_the_model_never_passes_alone(self):
        got = self.end("abre meu navegador", [P.Page()] * 2, [P.Act("goto", moved=True)], "Pronto, aberto com sucesso.")
        self.assertEqual((got["status"], got["say"]), ("done", "Aberto. Não conferi na tela se é o que você pediu."))
        self.assertEqual(self.end("me diga a hora", [IN], say="Pronto, são 14h.")["say"], "São 14h.")
        # sem frase do modelo, a resposta continua saindo do resultado lido, não de uma frase genérica
        self.assertEqual(self.end("me diga a hora", [IN], say="")["say"], "")

    def test_effect_without_proof_is_uncertain_and_says_what_was_done(self):
        """K3: com algum clique, o "done" sem prova seguia como sucesso."""
        got = self.end(ASKED, [IN, IN], [click("unread, Promoções", "aba")])
        self.assertEqual((got["ok"], got["status"]), (False, "uncertain"))
        self.assertEqual(got["say"], "Cliquei em “Promoções”, mas não conferi que é o que você pediu "
                                     "(banco exemplo de 30/12).")
        self.assertEqual(got["user_message"], got["say"])

    def test_nothing_done_is_a_failure(self):
        got = self.end(ASKED, [IN])
        self.assertEqual((got["status"], got["say"]), ("fail", "Não abri o que você pediu (banco exemplo de 30/12)."))

    def test_half_done_is_partial(self):
        got = self.end("abre o gmail e escreve um email", [IN])
        self.assertEqual((got["status"], got["say"]),
                         ("partial", "Abri o Gmail, mas não fiz esta parte: “escreve um email”."))

    def test_proven_reply_names_what_was_seen(self):
        page = P.Page("Faculdade: Sua rematrícula - a@b.exemplo - Gmail", OPENED)
        self.assertEqual(self.end(SCHOOL, [page])["say"], "Abri “Faculdade: Sua rematrícula”.")
        self.assertEqual(self.end("abre meu gmail no navegador", [IN])["say"], "Abri o Gmail.")

    def test_only_success_gets_the_success_mark(self):
        from core.automation import AutomationEngine
        from core.browser_pilot import format_result
        for request, acts, status in ((ASKED, [click("Promoções")], "uncertain"), (ASKED, [], "failed"),
                                      ("abre o gmail e escreve um email", [], "partial")):
            with self.subTest(status=status):
                got = self.end(request, [IN, IN], acts)
                self.assertNotIn("✅", format_result(got))
                step = AutomationEngine._pilot_step(got)
                self.assertEqual((step["success"], step["status"]), (False, status))
                self.assertEqual(step["user_message"], got["say"])


class PilotTests(unittest.TestCase):
    def run_pilot(self, answers, request=ASKED, **page):
        from core import browser_pilot as module
        from core.persistence import Persistence
        snap = SimpleNamespace(**{**dict(blocked="", title="Inbox - Gmail", url=INBOX, elements=[], text="",
                                         main_texts=[(0, 0, "Banco Exemplo")], win=object(),
                                         render=lambda: "caixa de entrada"), **page})
        llm = Mock(side_effect=[json.dumps(a) for a in answers])
        pilot = module.BrowserPilot(llm=llm, request=request, persist=Persistence(8, 60))
        with patch.object(module.B, "browser_window", return_value=object()), \
                patch.object(module.B, "snapshot", return_value=snap):
            return pilot.run("clicar no e-mail" if request == ASKED else request), llm

    def test_done_right_after_opening_gmail_is_refused_and_then_reported(self):
        done = {"action": "done", "say": "Gmail aberto com sucesso."}
        result, llm = self.run_pilot([done, done, done])
        self.assertEqual(llm.call_count, 3)
        self.assertEqual((result["ok"], result["status"]), (False, "fail"))
        self.assertEqual(result["say"], "Não abri o que você pediu (banco exemplo de 30/12).")
        self.assertIn("done RECUSADO", llm.call_args_list[1].args[1])

    def test_first_step_of_two_does_not_close_the_request(self):
        done = {"action": "done", "say": "Pronto."}
        result, llm = self.run_pilot([done] * 3, "abre o gmail e clica no email da faculdade")
        self.assertEqual((llm.call_count, result["status"]), (3, "partial"))
        self.assertEqual(result["say"], "Abri o Gmail, mas não fiz esta parte: “clica no email da faculdade”.")

    def test_reading_ends_on_the_first_done(self):
        result, llm = self.run_pilot([{"action": "done", "say": "São 14h."}], request="me diga a hora")
        self.assertEqual((llm.call_count, result["ok"]), (1, True))


class ClickTests(unittest.TestCase):
    """31/12: um menu aberto dentro da página contava como "nada aconteceu" e parava o pedido."""

    def click(self, after_names, pilot=None, changes=False, error=None):
        from core import browser_pilot as module
        el = SimpleNamespace(id=1, role="botao", name="Mostrar detalhes", elem=object())
        window = SimpleNamespace(handle=9)
        snap = SimpleNamespace(win=window, url=OPENED, elements=[el], text="")
        after = SimpleNamespace(elements=[SimpleNamespace(name=n) for n in after_names], text="")
        pilot = pilot or module.BrowserPilot(llm=Mock())
        wrapper = Mock()
        wrapper.invoke.side_effect = error
        with patch("core.automation._is_front", return_value=True), \
                patch.object(module, "_title_check", return_value=""), \
                patch.object(module.B, "_signature", return_value=("Mensagem", OPENED)), \
                patch.object(module.B, "element_state", return_value=("s",)), \
                patch.object(module.B, "wrap", return_value=wrapper), \
                patch.object(module.B, "supports_invoke", return_value=True), \
                patch.object(module.B, "wait_change", return_value=changes), \
                patch.object(module.B, "snapshot", return_value=after):
            return pilot, wrapper, pilot._act("click", {"id": 1}, snap)

    def test_content_change_lets_the_pilot_go_on_and_never_repeats_the_click(self):
        pilot, wrapper, (outcome, _) = self.click(["Mostrar detalhes", "de: alguém"])
        self.assertIn("conteúdo mudou", outcome)
        self.assertEqual([(a.name, a.moved) for a in pilot.acts], [("Mostrar detalhes", False)])
        wrapper.invoke.assert_called_once()
        _, again, (outcome, _) = self.click(["Mostrar detalhes"], pilot)
        self.assertIn("já cliquei", outcome)
        again.invoke.assert_not_called()

    def test_a_click_that_raised_but_changed_the_page_goes_on(self):
        from core.step_runtime import UncertainEffect
        pilot, _, (outcome, _) = self.click([], changes=True, error=RuntimeError("COM"))
        self.assertIn("página mudou", outcome)
        self.assertEqual([(a.role, a.name, a.moved) for a in pilot.acts], [("botao", "Mostrar detalhes", True)])
        with self.assertRaises(UncertainEffect):
            self.click(["Mostrar detalhes"], error=RuntimeError("COM"))

    def test_nothing_changed_stops_as_before(self):
        from core.step_runtime import UncertainEffect
        with self.assertRaises(UncertainEffect):
            self.click(["Mostrar detalhes"])


class KeyboardStepTests(unittest.TestCase):
    """31/12: o plano parava logo depois do Ctrl+L, com a busca do Spotify já em foco."""

    def step(self, action, result):
        from core.run_context import RunContext
        run = RunContext("pedido de teste", lambda: False)
        return run.execute_step("DESKTOP", action, {"keys": ["ctrl", "l"]}, lambda _: result,
                                authorize_patch=lambda _: False, allow_directory=lambda _: False)

    def test_seen_keystroke_lets_the_plan_go_on_without_claiming_proof(self):
        row = self.step("hotkey", {"success": True, "seen": True, "result": "ctrl+l"})
        self.assertTrue(row["success"])
        self.assertFalse(row["verified"])
        row = self.step("hotkey", {"success": True, "result": "ctrl+l"})
        self.assertEqual((row["success"], row["status"]), (False, "uncertain"))

    def test_handler_reports_what_the_focused_element_shows(self):
        from core.automation import AutomationEngine
        box = ((1,), "Buscar", 50004, "")
        typed = ((1,), "Buscar", 50004, "kenny g")
        for after, seen in ((typed, True), (box, False)):
            with self.subTest(seen=seen), patch("core.browser_uia.focused_state", side_effect=[box, after]), \
                    patch("core.automation.time.sleep"):
                got = AutomationEngine._seen_step(
                    lambda: None, "Digitado", lambda b, a: a != b and "kenny g" in a[3])
            self.assertEqual(isinstance(got, dict) and got.get("seen"), seen)


class LiteralWriteTests(unittest.TestCase):
    """31/12: "escreva nele Ola Mundo" abriu outra nota, porque o planejador juntou o pedido anterior."""

    def test_given_text_goes_straight_to_the_open_window(self):
        from agents.maestro import continue_plan
        session = Mock()
        plan = continue_plan("no Bloco de Notas, escrever Ola Mundo", "continue", "app:notepad", session)
        self.assertEqual([(s["agent"], s["task"]) for s in plan["subtasks"]],
                         [("DESKTOP", "no Bloco de Notas, escrever Ola Mundo")])

    def test_composing_or_a_second_order_still_needs_the_planner(self):
        from core.chat_targets import simple_write
        self.assertFalse(simple_write("escreva um poema sobre o mar"))
        self.assertFalse(simple_write("escreva nele Ola Mundo e salve"))
        self.assertTrue(simple_write("escreva nele leite, ovos e farinha"))


class GateTests(unittest.TestCase):
    def test_message_row_is_content_and_opens_without_confirmation(self):
        self.assertIsNone(ui_risk("click", BANK_ROW, web=True, role="linha",
                                  window="https://mail.google.com/mail/u/0/#inbox"))
        self.assertIsNone(ui_risk("click", BANK_ROW, app=True, role="linha", window="Caixa de Entrada - Outlook"))

    def test_the_same_long_row_outside_a_mailbox_asks(self):
        """A exceção era pelo tamanho do rótulo: numa loja, uma linha longa com "pagar" era clicada sem perguntar."""
        for window in ("https://loja.exemplo/pedidos", "https://loja.exemplo/gmail", "", "Banco Exemplo"):
            self.assertEqual(ui_risk("click", BANK_ROW, web=True, role="linha", window=window), "pagar", window)

    def test_controls_and_short_rows_keep_the_confirmation(self):
        self.assertEqual(ui_risk("click", BANK_ROW, web=True, role="botao"), "pagar")
        self.assertEqual(ui_risk("click", "Pagar agora", web=True, role="linha"), "pagar")
        self.assertEqual(ui_risk("click", BANK_ROW, web=True), "pagar")


class ReplyTests(unittest.TestCase):
    def test_unchecked_open_does_not_say_ready(self):
        from desktop.controller_reply import step_reply
        row = {"action": "app_search", "success": True, "params": {"name": "Spotify"}, "result": "✅ Spotify"}
        turn = {}
        step_reply(turn, row, "")
        self.assertEqual(turn["say"], "Pedi para abrir Spotify, mas não consegui confirmar a janela.")
        step_reply(turn, {**row, "verified": True}, "")
        self.assertEqual(turn["say"], "Pronto, Spotify está aberto.")

    def test_media_reply_is_the_sentence_not_the_player_state(self):
        from desktop.controller_reply import step_reply
        turn = {}
        step_reply(turn, {"action": "media", "success": True, "verified": True, "result": "Pausei.",
                          "independent_check": {"method": "media_playback_status", "observed": "parado"}}, "")
        self.assertEqual(turn["say"], "Pausei.")


class MailTargetTests(unittest.TestCase):
    def target(self, text, url):
        from core.chat_targets import open_mail_target
        session = Mock()
        with patch("core.browser_uia.browser_window", return_value=SimpleNamespace(handle=7)), \
                patch("core.browser_uia.current_url", return_value=url), \
                patch("core.browser_uia.page_title", return_value="Inbox"):
            return open_mail_target(session, text), session

    def test_click_on_an_email_goes_to_the_open_webmail_tab(self):
        found, session = self.target("clica pra mim e-mail da uniexemplo", INBOX)
        self.assertEqual(found, "web")
        session.remember_web.assert_called_once_with(7, INBOX, "Inbox", [])

    def test_other_pages_and_other_requests_are_left_to_the_planner(self):
        for text, url in (("clica no email da uniexemplo", "https://exemplo.invalid"), ("escreva um email", INBOX),
                          ("abra o email no outlook", INBOX), ("clica em salvar", INBOX)):
            with self.subTest(text=text, url=url):
                found, session = self.target(text, url)
                self.assertEqual(found, "")
                session.remember_web.assert_not_called()


if __name__ == "__main__":
    unittest.main()
