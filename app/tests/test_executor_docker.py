"""Executor isolado contra um Docker de verdade (sem processo simulado).

Roda só com AIX_DOCKER_IMAGE=sha256:... de uma imagem Python já baixada. Com AIX_DOCKER_REQUIRED=1 (job de CI)
a falta do Docker ou da imagem é falha, não pulo: um pulo silencioso pareceria isolamento comprovado.
"""
import os
import shutil
import subprocess
import time
import unittest
from pathlib import Path
from unittest import mock

from core import project_tests
from core.project_tests import run_tests

IMAGE = os.environ.get("AIX_DOCKER_IMAGE", "")
CLI = str(project_tests.DOCKER) if project_tests.DOCKER.is_file() else shutil.which("docker")
HOST = project_tests.HOST if os.name == "nt" else "unix:///var/run/docker.sock"
REQUIRED = os.environ.get("AIX_DOCKER_REQUIRED") == "1"

ISOLATION = """
import os, socket, unittest

class Isolation(unittest.TestCase):
    def test_no_network(self):
        with self.assertRaises(OSError):
            socket.create_connection(("1.1.1.1", 53), timeout=3)

    def test_read_only_root(self):
        with self.assertRaises(OSError):
            open("/usr/aix-probe", "w")

    def test_unprivileged(self):
        self.assertEqual((os.getuid(), os.getgid()), (65534, 65534))
        status = open("/proc/self/status").read()
        self.assertIn("CapEff:\\t0000000000000000", status)
        self.assertIn("NoNewPrivs:\\t1", status)

    def test_no_host_environment(self):
        self.assertNotIn("AIX_DOCKER_IMAGE", os.environ)
"""


def manifest(content):
    return {"name": "qa", "files": [{"path": "test_qa.py", "content": content}]}


def case(body):
    return manifest("import unittest, time\nclass T(unittest.TestCase):\n    def test_it(self):\n        " + body + "\n")


class RealDocker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (IMAGE and CLI):
            if REQUIRED:
                raise AssertionError("Docker e AIX_DOCKER_IMAGE são obrigatórios neste job.")
            raise unittest.SkipTest("Sem Docker ou sem AIX_DOCKER_IMAGE: isolamento NÃO comprovado aqui.")

    def setUp(self):
        for name, value in (("DOCKER", Path(CLI)), ("HOST", HOST)):
            patcher = mock.patch.object(project_tests, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_project(self, project, cancelled=lambda: False):
        return run_tests(project, IMAGE, lambda _: True, cancelled)

    def assert_no_container_left(self):
        listed = subprocess.run([CLI, "--host", HOST, "ps", "-a", "--filter", "name=aix-test-", "--format", "{{.Names}}"],
                                capture_output=True, text=True, timeout=30, check=True)
        self.assertEqual(listed.stdout.strip(), "")

    def test_statuses(self):
        for project, expected in ((case("self.assertEqual(2 + 2, 4)"), "reported_pass"),
                                  (case("self.fail('x')"), "reported_failure"),
                                  (case("self.skipTest('x')"), "reported_failure"),
                                  (manifest("x = 1\n"), "empty")):
            self.assertEqual(self.run_project(project), expected)
        self.assert_no_container_left()

    def test_isolation_inside_the_container(self):
        self.assertEqual(self.run_project(manifest(ISOLATION)), "reported_pass")
        self.assert_no_container_left()

    def test_memory_limit_ends_the_run(self):
        self.assertIn(self.run_project(case("x = bytearray(600 * 1024 * 1024)")), ("error", "reported_failure"))
        self.assert_no_container_left()

    def test_cancellation_removes_a_running_container(self):
        started = time.monotonic()
        status = self.run_project(case("time.sleep(60)"), cancelled=lambda: time.monotonic() - started > 8)
        self.assertEqual(status, "cancelled")
        self.assert_no_container_left()

    def test_timeout_removes_the_container(self):
        self.assertEqual(self.run_project(case("time.sleep(120)")), "timeout")
        self.assert_no_container_left()


if __name__ == "__main__":
    unittest.main()
