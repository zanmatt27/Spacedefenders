"""
Runs the headless test suite and writes visible reports.

    python tools/run_tests.py

Outputs:
    test-results/unittest.txt   one line per test, for reading
    test-results/junit.xml      machine-readable report

The game needs SDL's dummy drivers to run without a screen.
"""

import os
import re
import sys
import time
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "test-results")


class RecordingResult(unittest.TextTestResult):
    """Collects per-test timing so the JUnit report is accurate."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def startTest(self, test):
        self._started = time.time()
        super().startTest(test)

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "pass", "")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "fail", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "skip", reason)

    def _record(self, test, status, message):
        self.records.append({
            "name": str(test),
            "time": max(0.0, time.time() - getattr(self, "_started", time.time())),
            "status": status,
            "message": message,
        })


def write_reports(records, suite, seconds):
    os.makedirs(RESULTS, exist_ok=True)
    root = ET.Element("testsuites")
    group = ET.SubElement(root, "testsuite", {
        "name": "space-defenders",
        "tests": str(len(records)),
        "failures": str(sum(r["status"] == "fail" for r in records)),
        "errors": str(sum(r["status"] == "error" for r in records)),
        "skipped": str(sum(r["status"] == "skip" for r in records)),
        "time": "{:.3f}".format(seconds),
    })
    for record in records:
        match = re.search(r"\(([\w.]+)\)", record["name"])
        full = match.group(1) if match else record["name"]
        parts = full.split(".")
        case = ET.SubElement(group, "testcase", {
            "classname": ".".join(parts[:-1]) or full,
            "name": parts[-1],
            "time": "{:.3f}".format(record["time"]),
        })
        if record["status"] in ("fail", "error"):
            tag = "failure" if record["status"] == "fail" else "error"
            ET.SubElement(case, tag, {"message": "failed"}).text = record["message"]
        elif record["status"] == "skip":
            ET.SubElement(case, "skipped", {"message": record["message"]})
    tree = ET.ElementTree(root)
    tree.write(os.path.join(RESULTS, "junit.xml"), encoding="utf-8",
               xml_declaration=True)


def main():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    suite = unittest.defaultTestLoader.loadTestsFromName("test_game")
    os.makedirs(RESULTS, exist_ok=True)
    report = open(os.path.join(RESULTS, "unittest.txt"), "w")
    runner = unittest.TextTestRunner(
        verbosity=2, resultclass=RecordingResult, stream=report)
    started = time.time()
    result = runner.run(suite)
    seconds = time.time() - started
    report.close()
    write_reports(result.records, suite, seconds)
    passed = len(result.records) - len(result.failures) - len(result.errors) \
        - len(result.skipped)
    print("{} tests, {} passed, {} failed, {} errors in {:.1f}s".format(
        len(result.records), passed, len(result.failures),
        len(result.errors), seconds))
    print("reports: test-results/unittest.txt, test-results/junit.xml")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
