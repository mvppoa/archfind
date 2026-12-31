"""Liu Bang's trail: the calendar, the order, the two languages, the roads and the real years of the tables. The checks themselves are in trail/liu_bang/test_all.py.
Run: .venv/Scripts/python.exe -m unittest tests.test_trilha_liu_bang"""
import os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LiuBang(unittest.TestCase):
    def test_his_trail_on_the_site(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-B", os.path.join(ROOT, "trail", "liu_bang", "test_all.py")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
