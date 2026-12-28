"""Run with: python -m unittest discover tests"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import tidy  # noqa: E402


def run(module, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main([str(a) for a in args])
    return code, out.getvalue() + err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name).resolve()

    def file(self, name, content="x"):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path


class SkillFile(unittest.TestCase):
    def test_header_and_links(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        name, about = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text).groups()
        self.assertEqual(name, "tidy-folder")
        self.assertLessEqual(len(about), 1024)
        self.assertNotRegex(about, r"[<>]|: ")
        for path in re.findall(r"\b(?:scripts|examples)/[\w.]+", text):
            self.assertTrue((ROOT / path).exists(), path)


class Tidy(Base):
    def setUp(self):
        super().setUp()
        self.box = self.dir / "box"
        self.box.mkdir()

    def names(self):
        return sorted(p.relative_to(self.box).as_posix() for p in self.box.rglob("*") if p.is_file() and not p.name.startswith(".tidy"))

    def plan(self, *more):
        code, out = run(tidy, "plan", self.box, "--out", self.dir / "plan.json", *more)
        self.assertEqual(code, 0, out)
        return self.dir / "plan.json"

    def log(self):
        return next(self.box.glob(".tidy-log-*"))

    def test_there_and_back(self):
        for name in ("a.JPG", "b.pdf", "c", "sub/d.jpg", ".hidden", "e.crdownload"):
            self.file("box/" + name, name)
        before = self.names()
        plan = self.plan()
        self.assertEqual(self.names(), before)
        self.assertIn("Moved 3 files", run(tidy, "apply", plan)[1])
        self.assertEqual(self.names(), sorted([".hidden", "Documents/b.pdf", "Other/c", "Pictures/a.JPG", "e.crdownload", "sub/d.jpg"]))
        self.assertIn("Put back 3 files", run(tidy, "undo", self.log())[1])
        self.assertEqual(self.names(), before)
        self.assertFalse((self.box / "Pictures").exists())

    def test_never_overwrites(self):
        self.file("box/a.jpg", "new")
        self.file("box/Pictures/a.jpg", "old")
        run(tidy, "apply", self.plan())
        self.assertEqual((self.box / "Pictures/a.jpg").read_text(), "old")
        self.assertEqual((self.box / "Pictures/a (2).jpg").read_text(), "new")

    def test_name_taken_after_planning(self):
        self.file("box/a.jpg", "new")
        plan = self.plan()
        self.file("box/Pictures/a.jpg", "old")
        self.assertIn("already there", run(tidy, "apply", plan)[1])
        self.assertEqual((self.box / "a.jpg").read_text(), "new")

    def test_changed_file_stays(self):
        self.file("box/a.jpg", "one")
        plan = self.plan()
        self.file("box/a.jpg", "changed")
        self.assertIn("changed after", run(tidy, "apply", plan)[1])
        self.assertTrue((self.box / "a.jpg").exists())

    def test_plan_cannot_escape(self):
        self.file("box/a.jpg")
        plan = self.plan()
        data = json.loads(plan.read_text(encoding="utf-8"))
        for bad in ("../a.jpg", str(self.dir / "a.jpg")):
            data["moves"][0]["to"] = bad
            plan.write_text(json.dumps(data), encoding="utf-8")
            code, out = run(tidy, "apply", plan)
            self.assertEqual(code, 1)
            self.assertIn("outside", out)
        self.assertTrue((self.box / "a.jpg").exists())

    def test_undo_after_a_crash(self):
        self.file("box/a.jpg", "a")
        self.file("box/b.jpg", "b")
        run(tidy, "apply", self.plan())
        os.rename(self.box / "Pictures/b.jpg", self.box / "b.jpg")  # as if it had stopped before this move
        self.assertIn("Put back 1 file.", run(tidy, "undo", self.log())[1])
        self.assertEqual(self.names(), ["a.jpg", "b.jpg"])

    def test_refuses_home_drive_and_projects(self):
        for folder in (Path.home(), Path(self.box.anchor)):
            self.assertEqual(run(tidy, "plan", folder, "--out", self.dir / "p.json")[0], 1)
        self.file("box/package.json")
        self.assertIn("code project", run(tidy, "plan", self.box, "--out", self.dir / "p.json")[1])

    def test_by_month(self):
        path = self.file("box/a.txt")
        os.utime(path, (1750000000, 1750000000))
        run(tidy, "apply", self.plan("--by", "month"))
        self.assertTrue((self.box / "2025-06/a.txt").exists())

    def test_duplicates(self):
        self.file("box/a.txt", "same")
        self.file("box/sub/b.txt", "same")
        self.file("box/c.txt", "diff")
        out = run(tidy, "duplicates", self.box)[1]
        self.assertIn("1 sets", out)
        self.assertNotIn("c.txt", out)


if __name__ == "__main__":
    unittest.main()
