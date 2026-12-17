"""Repeat offline component probes. These results never qualify a model for promotion."""
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
import unittest

APP = Path(__file__).resolve().parents[1]
CASES = {
    "desktop": (
        "test_pilot_target_races.PilotTargetRaces.test_ordinary_click_stays_usable",
        "test_pilot_target_races.PilotTargetRaces.test_element_replacement_blocks_non_sensitive_click_and_type"),
    "web": (
        "test_synthetic_navigation.SyntheticNavigationTests.test_approved_effect_happens_exactly_once_with_receipt",
        "test_synthetic_navigation.SyntheticNavigationTests.test_two_similar_tabs_swap_during_approval_blocks_effect"),
    "chat": (
        "test_voice_dialogue_state.LongConversationMemoryTests.test_everything_done_stays_in_the_context",
        "test_wave_zero.WaveZeroTests.test_long_chat_keeps_outcomes_separate"),
    "voice": (
        "test_voice_dialogue_state.PendingAnswerTests.test_short_answer_is_bound_to_the_question_without_the_model",
        "test_voice_dialogue_state.GroundingTests.test_loose_word_never_becomes_an_action"),
    "artifact": (
        "test_document_workbook.DocumentWorkbookTests.test_resume_preserves_extraction_and_verifies_goal",
        "test_document_workbook.DocumentWorkbookTests.test_altered_artifact_blocks_reconciliation"),
    "long": (
        "test_wave_zero.WaveZeroTests.test_twenty_step_contract_recovers_prefix",
        "test_node_progress.NodeProgressTests.test_controller_real_resumes_only_suffix"),
}
K = 3


def trial():
    sys.path.insert(0, str(APP))
    suite = unittest.defaultTestLoader.loadTestsFromNames(
        ["tests." + case for cases in CASES.values() for case in cases])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (result.wasSuccessful() and not result.skipped and not result.expectedFailures
            and result.testsRun == sum(map(len, CASES.values())))


def main():
    runs = []
    for index in range(K):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, TEMP=folder, TMP=folder, TMPDIR=folder,
                       CREATIVE_AIX_BRAIN_PERSONAL=str(Path(folder) / "brain"),
                       CREATIVE_AIX_ACTION_LOG=str(Path(folder) / "actions.jsonl"))
            start = time.monotonic()
            try:
                result = subprocess.run([sys.executable, __file__, "--trial"], cwd=APP.parent,
                                        env=env, capture_output=True, timeout=120)
                ok = result.returncode == 0
                if not ok:
                    sys.stderr.buffer.write(result.stderr)
            except subprocess.TimeoutExpired:
                ok = False
                print("Trial timed out", file=sys.stderr)
            runs.append({"trial": index + 1, "passed": ok, "seconds": time.monotonic() - start})
    durations = sorted(r["seconds"] for r in runs)
    print(json.dumps({"kind": "offline_component_suite", "cases": CASES, "runs": runs,
                      "median_s": statistics.median(durations),
                      "p95_s": durations[math.ceil(K * .95) - 1]}))
    return all(r["passed"] for r in runs)


if __name__ == "__main__":
    raise SystemExit(0 if (trial() if sys.argv[1:] == ["--trial"] else main()) else 1)
