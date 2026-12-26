"""Desfazer arquivos: só o que o app fez e continua igual."""
import os
import tempfile
import unittest
from unittest.mock import patch

from core import undo_files
from core.automation_files import FileActions


class Engine(FileActions):
    dry_run = False


class UndoFiles(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = self.folder.name.replace("\\", "/")
        self.engine = Engine()
        self.trashed = []
        fake = lambda path: (self.trashed.append(os.path.basename(path)), os.remove(path))
        patcher = patch("send2trash.send2trash", fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def path(self, *parts):
        return "/".join((self.root, *parts))

    def test_create_and_move_come_back_in_reverse_order(self):
        records = [self.engine._create_folder({"path": self.path("Fotos")}),
                   self.engine._create_text_file({"path": self.path("nota.txt"), "content": "oi"}),
                   self.engine._move_file({"source": self.path("nota.txt"),
                                           "destination": self.path("Fotos", "nota.txt")})]
        done, kept = undo_files.apply(undo_files.collect(records))
        self.assertEqual(kept, [])
        self.assertEqual(len(done), 3, done)
        self.assertEqual(os.listdir(self.root), [])
        self.assertEqual(self.trashed, ["nota.txt"])

    def test_what_the_person_changed_stays(self):
        records = [self.engine._create_text_file({"path": self.path("nota.txt"), "content": "oi"})]
        with open(self.path("nota.txt"), "a", encoding="utf-8") as stream:
            stream.write(" e mais")
        done, kept = undo_files.apply(undo_files.collect(records))
        self.assertEqual((done, self.trashed), ([], []))
        self.assertIn("foi alterado depois", kept[0])
        self.assertTrue(os.path.exists(self.path("nota.txt")))

    def test_a_folder_that_already_existed_or_has_things_stays(self):
        os.mkdir(self.path("antiga"))
        self.assertEqual(undo_files.collect([self.engine._create_folder({"path": self.path("antiga")})]), [])
        ops = undo_files.collect([self.engine._create_folder({"path": self.path("nova")})])
        open(self.path("nova", "dela.txt"), "w").close()
        done, kept = undo_files.apply(ops)
        self.assertEqual(done, [])
        self.assertIn("não está vazia", kept[0])

    def test_desfaz_is_understood_after_file_work(self):
        from core.followup import resolve
        from core.session import Session
        session = Session()
        session.undo = [{"op": "rmdir", "path": self.path("x")}]
        self.assertEqual(resolve("desfaz isso", session)["kind"], "undo")
        other = Session()
        other.load(session.to_dict())
        self.assertEqual(other.undo, session.undo)


if __name__ == "__main__":
    unittest.main()
