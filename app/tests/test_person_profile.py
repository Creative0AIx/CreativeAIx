"""Instalação gerenciada: o app redireciona o próprio perfil; o que ele abre para a pessoa não pode herdar isso."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import runtime_paths as paths


class PersonProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)               # configure_managed_environment troca a pasta atual

    def test_checkout_launches_stay_untouched(self):
        with patch.object(paths, '_PERSON_ENV', {}), patch('subprocess.Popen') as popen:
            self.assertEqual(paths.person_popen(), {})
            self.assertFalse(paths.open_as_person(r'C:\x\nota.txt'))
        popen.assert_not_called()

    def test_managed_install_opens_programs_with_the_persons_profile(self):
        root = Path(self.tmp.name).resolve()
        mine = str(root / 'perfil-da-pessoa')
        managed = {'APPDATA': mine, 'LOCALAPPDATA': mine, 'USERPROFILE': mine, 'HOME': mine,
                   'CREATIVE_AIX_DATA_DIR': str(root), 'CREATIVE_AIX_RELEASE_ID': 'a' * 64}
        with patch.dict(os.environ, managed), patch.object(paths, '_PERSON_ENV', {}):
            self.assertTrue(paths.configure_managed_environment())
            paths.configure_managed_environment()                # repetir não troca o original pelo redirecionado
            self.assertNotEqual(os.environ['APPDATA'], mine)     # o app continua isolado
            env = paths.person_popen()['env']
            self.assertEqual([env[n] for n in ('APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HOME')], [mine] * 4)
            self.assertFalse([k for k in env if k.startswith('CREATIVE_AIX_')])
            with patch('subprocess.Popen') as popen:
                self.assertTrue(paths.open_as_person('https://exemplo.test/?a=1&b=2', r'C:\n\opera.exe'))
            self.assertEqual(popen.call_args.args[0], [r'C:\n\opera.exe', 'https://exemplo.test/?a=1&b=2'])
            self.assertEqual(popen.call_args.kwargs['env']['APPDATA'], mine)


if __name__ == '__main__':
    unittest.main()
