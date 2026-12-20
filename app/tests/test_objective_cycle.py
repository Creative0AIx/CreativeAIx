from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from core.file_objective import parse
from core.goal import assess, check_numeric_reply, project_preflight
from core.run_context import RunContext
from core.rsi_attribution import evaluate_history
from core.project_tests import required, run_tests
from core.usage_meter import metering, record


class Objectives(TestCase):
    def test_result_and_format(self):
        task = "Quanto é 7,5% de 360? Responda só o número."
        for result in ["27", "27.0", "27,00"]:
            self.assertTrue(check_numeric_reply(task, result))
        for result in ["27 reais", "0", " 27 %", "27,01"]:
            self.assertFalse(check_numeric_reply(task, result))
        self.assertTrue(check_numeric_reply("Quanto é 7 vezes 8?", "56"))
        self.assertIsNone(check_numeric_reply("Quanto é 2+3? Justifique.", "5"))

    def test_exact_files_and_tampering(self):
        with TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).absolute()
            task = f"Em {root.as_posix()} crie a subpasta Fotos e mova para ela apenas sol.png e lua.jpg."
            for name in ["sol.png", "lua.jpg", "outro.dat"]:
                (root/name).write_bytes(name.encode())
            run = RunContext(task, lambda: False)
            self.assertFalse(assess(run, True).goal_verified)
            self.assertIsNone(parse(task + " Apague os outros."))
            def dispatch(params):
                if "source" in params:
                    Path(params["source"]).rename(params["destination"])
                else:
                    Path(params["path"]).mkdir()
                return {"success": True, "verified": True}
            for op in run.selection.steps():
                row = run.execute_step("FILE", op["action"], op["params"], dispatch,
                                       authorize_patch=lambda _: False, allow_directory=lambda _: False)
                run.evidence.append(row)
            self.assertTrue(assess(run, True).goal_verified)
            self.assertFalse(assess(run, True, skipped=True).goal_verified)
            (root/"outro.dat").write_text("changed")
            self.assertEqual(assess(run, True).outcome, "partial")
            self.assertFalse(assess(run, True).success)

    def test_collision_before_first_effect(self):
        with TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).absolute()
            (root/"Fotos").mkdir()
            for name in ("a.txt", "b.txt", "Fotos/b.txt"):
                (root/name).write_text(name)
            op = parse(f"Mova apenas a.txt e b.txt da pasta {root.as_posix()} para a subpasta Fotos.")
            with self.assertRaises(ValueError):
                op.prepare()
            self.assertTrue((root/"a.txt").exists())

    def test_isolation_permissions(self):
        manifest = dict(name="qa", files=[dict(path="test_demo.py", content="pass")])
        self.assertFalse(required("Inclua testes mas não execute os testes."))
        self.assertTrue(required("Crie um projeto e rode os testes."))
        self.assertEqual(run_tests(manifest, "", None, None), "unavailable")
        manifest["files"].append(dict(path="README.md", content="Projeto de teste"))
        self.assertEqual(run_tests(manifest, "", None, None), "unavailable")
        with mock.patch("core.project_tests.DOCKER", Path(__file__)), mock.patch("subprocess.Popen") as pop:
            image = "sha256:" + "a"*64
            self.assertEqual(run_tests(manifest, image, lambda _: False, lambda: False), "denied")
            pop.assert_not_called()
            pop.return_value.returncode = 0
            self.assertEqual(run_tests(manifest, image, lambda _: True, lambda: False), "reported_pass")
            cmd = pop.call_args.args[0]
            self.assertTrue({"--memory-swap=256m", "--read-only", "--network=none", "--pull=never", "--cap-drop=ALL"} <= set(cmd))
            self.assertNotIn("--volume", cmd)

    def test_timeout_stops_runner(self):
        import subprocess
        manifest = dict(name="qa", files=[dict(path="test_demo.py", content="pass")])
        with mock.patch("core.project_tests.DOCKER", Path(__file__)), mock.patch("subprocess.Popen") as pop, \
                mock.patch("subprocess.run") as cleanup:
            proc = pop.return_value
            proc.wait.side_effect = subprocess.TimeoutExpired("docker", .5)
            proc.poll.return_value = None
            cleanup.return_value.returncode = 0
            status = run_tests(manifest, "sha256:"+"f"*64, lambda _: True, lambda: False)
            self.assertEqual(status, "timeout")
            proc.kill.assert_called_once()
            cleanup.assert_called_once()

    def test_early_refusal(self):
        path = Path(__file__).parent.as_posix()
        self.assertTrue(project_preflight(f"Crie um projeto na pasta {path}"))
        self.assertFalse(project_preflight(f"Explique o projeto na pasta {path}"))

    def test_rsi_dedup(self):
        ok = dict(id="x", success=True, verified=True, goal_verified=True, outcome="objective")
        failure = dict(ok, outcome="partial", id="y")
        report = evaluate_history([ok, ok, failure, dict(ok, dry_run=True, id="z")])
        self.assertEqual((report["attempts"], report["objectives"]), (2,1))

    def test_usage_context(self):
        with metering() as a:
            record(2,3,.05,True,agent="X",model="A",read=12)
            with metering() as b:
                record(4,1,.1,True,model="B")
            record(2,3,.05,True,agent="X",model="A")
        self.assertEqual(a.calls,2)
        self.assertEqual(a.merge({})["tokens_est"],22)
        self.assertEqual(b.merge(a.merge({}))["api_calls"],3)
