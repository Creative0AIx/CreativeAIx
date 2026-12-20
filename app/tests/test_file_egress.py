"""Leitura local, transmissão e revogação são autoridades distintas."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from core import file_egress as egress
from core.egress import EgressDenied
from core.session import Session


class FileEgressTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='egress-fixture-', dir=Path.cwd())
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'dados.txt'
        self.path.write_text('conteúdo privado sintético', encoding='utf-8')
        self.session = Session()
        self.model = 'claude-haiku-5-5'
        self.addCleanup(egress.revoke, self.session)

    def test_read_is_local_and_api_gate_denies_before_transport(self):
        from core.ai_client import _gate
        with egress.scope(self.session):
            egress.track(str(self.path))
            with self.assertRaises(EgressDenied):
                _gate(self.model, 'teste')
        self.assertNotIn('conteúdo', str(self.session.local_file_sources))

    def test_explicit_grant_is_provider_session_and_version_specific(self):
        with egress.scope(self.session):
            egress.track(str(self.path))
            self.assertFalse(egress.grant(self.session, str(self.path), self.model))
            egress.grant(self.session, str(self.path), self.model, approved=True)
            egress.require_permission(self.model)
            with self.assertRaises(EgressDenied):
                egress.require_permission('openai:gpt-5-mini')
            egress.revoke(self.session, str(self.path))
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_personal_reference_requires_scope_and_current_grant(self):
        from core.memory_types import access_scope
        with egress.scope(self.session), access_scope(self.session.id, allow_personal=True):
            egress.track(str(self.path))
            self.assertFalse(egress.granted_for_retrieval(self.path, self.model))
            egress.grant(self.session, str(self.path), self.model, approved=True)
            self.assertTrue(egress.granted_for_retrieval(self.path, self.model))
            with access_scope(self.session.id, allow_personal=False):
                self.assertFalse(egress.granted_for_retrieval(self.path, self.model))
            self.assertFalse(egress.granted_for_retrieval(self.path, "openai:gpt-5-mini"))
            self.path.write_text("revisão", encoding="utf8")
            self.assertFalse(egress.granted_for_retrieval(self.path, self.model))

    def test_confirmation_and_expiry_do_not_reuse_read_permission(self):
        confirm = Mock(return_value=True)
        with egress.scope(self.session, confirm):
            egress.track(str(self.path))
            egress.require_permission(self.model)
            egress.require_permission(self.model)
        self.assertEqual(confirm.call_count, 1)
        with patch.object(egress, 'monotonic', return_value=10**15), egress.scope(self.session):
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_modification_during_approval_and_after_read_are_rejected(self):
        def confirm(_):
            self.path.write_text('versão nova', encoding='utf-8')
            return True
        with egress.scope(self.session, confirm):
            egress.track(str(self.path))
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_saved_session_retains_taint_but_no_grant(self):
        with egress.scope(self.session):
            egress.track(str(self.path))
        restored = Session()
        restored.load(self.session.to_dict())
        self.assertEqual(restored.local_file_sources, self.session.local_file_sources)
        with egress.scope(restored):
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_local_model_can_process_without_external_permission(self):
        with egress.scope(self.session):
            egress.track(str(self.path))
            egress.require_permission('ollama:qwen3:8b')

    def test_network_and_malformed_persisted_sources_fail_closed(self):
        with egress.scope(self.session):
            with patch('pathlib.Path.lstat', side_effect=AssertionError('não sondar rede')):
                with self.assertRaises(EgressDenied):
                    egress.track('\\\\host\\private.txt')
            self.session.local_file_sources = {'bad': 'a' * 64}
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_content_search_is_tracked_before_next_remote_request(self):
        from core.chat_tools import ReadScope, search_files
        # O escopo de leitura é independente da concessão externa.
        with egress.scope(self.session):
            result = search_files(ReadScope([self.path.parent]), str(self.path.parent), text='sintético')
            self.assertIn('sintético', result)
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)

    def test_legacy_file_conversation_is_not_silently_authorized(self):
        old = self.session.to_dict()
        old.pop('local_file_sources')
        old['files'] = [str(self.path)]
        restored = Session()
        restored.load(old)
        with egress.scope(restored, lambda _: True):
            with self.assertRaises(EgressDenied):
                egress.require_permission(self.model)


class SearchIndexIsNotTransmissionTests(TestCase):
    """Ler notas pessoais para montar o índice ou ranquear não é transmitir; só o trecho devolvido conta."""

    def setUp(self):
        from core.brain_store import BrainStore
        self.temp = TemporaryDirectory(prefix='egress-index-', dir=Path.cwd())
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        (root / 'base').mkdir()
        (root / 'pessoal').mkdir()
        self.session = Session()
        self.addCleanup(egress.revoke, self.session)
        self.store = BrainStore(root / 'base', root / 'pessoal')
        self.rel = '40 Execucoes/Planos/2026-12-15 120000 - planilha de estoque.md'
        content = '---\ntipo: plano-de-acao\n---\n# Plano — planilha de estoque\n\nplanilha estoque cafe\n'
        from core.memory_types import access_scope
        # Mesmo escopo do Controller: a nota de execução é desta conversa
        scope = access_scope(self.session.id, allow_personal=False)
        scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        with egress.scope(self.session):
            self.store.write(self.rel, content)
            self.store._grant_retrieval(self.rel, content)

    def test_ranking_and_filtered_reads_do_not_register_sources(self):
        with egress.scope(self.session):
            ranked = self.store.search_memory('planilha estoque', limit=5, ranking_only=True)
            self.assertEqual([self.rel], [row['rel'] for row in ranked])
            self.assertNotIn('snippet', ranked[0])
            # Filtro que descarta a nota: lida para decidir, nunca devolvida
            self.assertEqual([], self.store.search_memory('planilha estoque', limit=5, accept=lambda rel, text: False))
            self.assertFalse(self.session.local_file_sources)
            egress.require_permission('claude-haiku-5-5')

    def test_returned_snippet_still_requires_consent(self):
        with egress.scope(self.session):
            rows = self.store.search_memory('planilha estoque', limit=5)
            self.assertEqual([self.rel], [row['rel'] for row in rows])
            self.assertTrue(self.session.local_file_sources)
            with self.assertRaises(EgressDenied):
                egress.require_permission('claude-haiku-5-5')
