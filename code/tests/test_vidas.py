"""One set of tools for the life of either Pedro: which table, folder and files each command reads and writes. Run: python -m unittest tests.test_vidas"""
import os, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import lugares_pedro as P


class Lives(unittest.TestCase):
    def test_without_a_name_the_tools_work_on_the_son(self):
        self.assertEqual((P.ID, P.LIFE["person"], P.DIR, P.TABLE), ("pedro-ii", "Pedro II", ROOT.replace("\\", "/") + "/trail/pedro", ROOT.replace("\\", "/") + "/trail/pedro/pedro_ii_acts.csv"))

    def test_a_name_on_the_command_line_picks_the_life(self):
        code = "import sys; sys.path.insert(0, 'tools'); import lugares_pedro as P, montar_dias_pedro as D; print(P.ID, P.LIFE['person'], P.TABLE.split('/trail/')[1], P.DOCS.split('/documents/')[1], D.OUT.split('/public/')[1])"
        out = subprocess.run([sys.executable, "-I", "-X", "utf8", "-B", "-", "pedro-i"], input=code, cwd=ROOT, capture_output=True, encoding="utf-8")
        self.assertEqual(out.stdout.split(), ["pedro-i", "Pedro", "I", "pedro-i/pedro_i_acts.csv", "dom_pedro_i/pedro_i_acts.csv", "trail-pedro-i-days.json"], out.stderr)

    def test_each_life_has_its_dates(self):
        for k, v in P.LIVES.items():
            self.assertLess(v["born"], v["died"]); self.assertTrue(v["name"].startswith("Dom Pedro"))


if __name__ == "__main__":
    unittest.main()
