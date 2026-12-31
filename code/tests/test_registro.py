"""The list of people the site offers (tools/montagem.py, register): several trails may be built at the same time.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_registro"""
import concurrent.futures as cf, json, os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import montagem


def add(a): montagem.register(a[0], a[1], id=f"p{a[1]}", title="t" * 2000)


class Register(unittest.TestCase):
    def test_nobody_is_lost_when_many_are_written_at_once(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(f"{d}/site/public")
            with cf.ThreadPoolExecutor(12) as x: list(x.map(add, [(d, n) for n in range(60)]))
            got = json.load(open(f"{d}/site/public/trails.json", encoding="utf-8")); self.assertEqual([p["id"] for p in got], [f"p{n}" for n in range(60)]); self.assertEqual(os.listdir(f"{d}/site/public"), ["trails.json"])


if __name__ == "__main__":
    unittest.main()
