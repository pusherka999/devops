import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Progress(unittest.TestCase):
    def check(self, data, expected):
        with tempfile.TemporaryDirectory() as folder:
            a, b = [Path(folder)/name for name in ("before", "after")]
            a.write_text('{"done":[0],"notes":{"0":"Приватно"}}', encoding="utf8")
            b.write_text(data, encoding="utf8")
            p = subprocess.run([sys.executable, Path(__file__).with_name("check_progress.py"), a, b],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, expected)
            self.assertNotIn("Приватно", p.stdout+p.stderr)

    def test_same(self):
        self.check('{"done":[0],"notes":{"0":"Приватно"}}', 0)

    def test_growth(self):
        self.check('{"done":[1,0],"notes":{"0":"Приватно"}}', 0)

    def test_lost(self):
        self.check('{"done":[],"notes":{"0":"Приватно"}}', 1)

    def test_deleted(self):
        self.check('{"done":[0],"notes":{}}', 1)

    def test_edited(self):
        self.check('{"done":[0],"notes":{"0":"new"}}', 1)

    def test_course_roundtrip(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, DEVOPS_HOME=folder)
            subprocess.run([sys.executable, "-c", """
import course_core as c
from pathlib import Path
state = c.validate(dict(done=[0], notes={"0":"Приватно"}, labs=[1],
                        flags=[2], passed=[3], best=8, stages={"0":0}))
c.store(state)
c.STATE.rename(c.BASE / "before.json")
c.store(c.validate(dict(done=[0], notes=state["notes"])))
"""], cwd=root / "src", env=env, check=True)
            result = subprocess.run(
                [sys.executable, root / "tools/check_progress.py",
                 Path(folder)/"before.json", Path(folder)/"Прогресс.json"],
                capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 1, result.stderr)
            import json
            counts = json.loads(result.stdout)
            self.assertEqual(counts["score_drop"], 8)
            for key in ("lost_flags", "lost_labs", "lost_passed", "reset_stages"):
                self.assertEqual(counts[key], 1)

    def test_bad(self):
        for bad in ("{", "[]", "{}", '{"done":[true],"notes":{}}'):
            self.check(bad, 2)


if __name__ == "__main__":
    unittest.main()
