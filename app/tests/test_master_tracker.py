"""Consolidação de requisitos duplicados no tracker: nenhuma linha some, a métrica única é explícita."""
import unittest

from scripts.master_tracker import consolidate


def row(ident, text, status):
    return {'id': ident, 'requirement': text, 'status': status, 'evidence': []}


class ConsolidateDuplicates(unittest.TestCase):
    def test_exact_substantive_duplicate_points_to_most_advanced_state(self):
        data = {'requirements': [
            row('M-1', 'Preserve PDF, DOCX, XLSX, PPTX, CSV, JSON e Markdown.', 'PENDING'),
            row('N-1', 'preserve pdf docx xlsx pptx csv json e markdown', 'VERIFIED'),
            row('X-1', 'Outro requisito completamente diferente deste aqui.', 'PENDING')]}
        self.assertEqual(consolidate(data), 1)
        rows = {r['id']: r for r in data['requirements']}
        self.assertEqual(rows['M-1']['canonical'], 'N-1')
        self.assertNotIn('canonical', rows['N-1'])
        self.assertEqual(len(data['requirements']), 3)
        self.assertEqual(rows['M-1']['status'], 'PENDING')        # o estado original não é reescrito

    def test_short_fragments_depend_on_section_and_are_never_merged(self):
        data = {'requirements': [row('A', 'Cancelamento.', 'PENDING'), row('B', 'Cancelamento.', 'VERIFIED')]}
        self.assertEqual(consolidate(data), 0)
        self.assertFalse(any('canonical' in r for r in data['requirements']))

    def test_rerun_is_idempotent(self):
        data = {'requirements': [row('A', 'um requisito longo o bastante para contar', 'PENDING'),
                                 row('B', 'um requisito longo o bastante para contar', 'PENDING')]}
        self.assertEqual(consolidate(data), 1)
        self.assertEqual(consolidate(data), 1)
        self.assertEqual(data['requirements'][1]['canonical'], 'A')


if __name__ == '__main__':
    unittest.main()
