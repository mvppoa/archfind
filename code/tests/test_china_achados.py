"""The possible finds of the people of China: the list of sites reads well, and the batch tool knows the law and the places of China."""
import csv, json, os, sys, unittest
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(R, "trail", d) for d in ("kit", "france", "china")]
import achados_lote as L
from achados import _R, _S


class ChinaFinds(unittest.TestCase):
    def test_the_tool_knows_the_law_and_the_places_of_china(self):
        self.assertIn("belongs to the state", L.RULES_OF["china"])
        self.assertEqual(L.PLACE["linzi"], [118.35, 36.87])

    def test_every_site_is_whole(self):
        import achados_china as C
        self.assertGreater(len(C.S), 200)
        for i, s in C.S.items():
            with self.subTest(i):
                self.assertTrue(s["c"] or (s["at"] or i) in L.PLACE)
                self.assertIn(s["state"], _S); self.assertGreaterEqual(s["km"], 0.3)
                self.assertTrue(s["plus"]); self.assertTrue(all(_R[x][0] == "for" for x in s["plus"].split())); self.assertTrue(all(_R[x][0] == "against" for x in s["minus"].split()))
                self.assertTrue(s["now"].endswith("."))
                if s["state"] in ("found", "near"): self.assertTrue(s["pages"], "work is told of, but no page is named")
                for u, t in s["pages"]:
                    self.assertTrue(u.startswith("https://") and " " not in u and t)
                    for bad in ("wikipedia", "wikiwand", "baike", "epochtimes", "aboluowang", "secretchina"): self.assertNotIn(bad, u.lower())


class Everybody(unittest.TestCase):
    AT = os.path.join(R, "documents", "china")

    def test_the_readme_of_the_folder_keeps_its_warnings_and_tells_the_table(self):
        with open(os.path.join(self.AT, "README.md"), encoding="utf-8") as f: text = f.read()
        with open(os.path.join(self.AT, "china_acts.csv"), encoding="utf-8-sig", newline="") as f: rows = sum(1 for _ in csv.DictReader(f))
        self.assertIn("must never go on the public site", text); self.assertIn(f"{rows} rows", text); self.assertNotIn("{rows}", text)

    def test_each_person_of_the_list_has_a_trail_and_at_least_five_places(self):
        with open(os.path.join(R, "trail", "china", "work", "gente.txt"), encoding="utf-8") as f: ids = [l.split("|")[1].strip() for l in f if l.startswith("person")]
        self.assertEqual(len(ids), 114)
        for i in ids:
            with self.subTest(i):
                with open(os.path.join(R, "site", "public", f"trail-{i}-finds.json"), encoding="utf-8") as f: self.assertGreaterEqual(len(json.load(f)["places"]), 5)

    def test_beijing_is_not_called_dadu_after_the_yuan(self):
        for i, wrong in (("cixi", "Dadu"), ("yongle", "Dadu"), ("cixi", "Jinyang"), ("kangxi", "Jianye"), ("su-shi", "Bianzhou"), ("bao-zheng", "Jiangdu")):
            with open(os.path.join(R, "site", "public", f"trail-{i}.json"), encoding="utf-8") as f: self.assertNotIn(wrong, {s["label"] for s in json.load(f)["stops"]}, i)
        with open(os.path.join(R, "site", "public", "trail-guo-shoujing.json"), encoding="utf-8") as f: self.assertIn("Dadu", {s["label"] for s in json.load(f)["stops"]})

    def test_a_find_without_a_page_is_marked_as_unchecked(self):
        n = 0
        for i in ("cixi", "wu-of-han", "nurhaci"):
            with open(os.path.join(R, "site", "public", f"trail-{i}-finds.json"), encoding="utf-8") as f:
                for p in json.load(f)["places"]: self.assertEqual(bool(p.get("unchecked")), not p["pages"], (i, p["id"])); n += not p["pages"]
        self.assertGreater(n, 5)


if __name__ == "__main__": unittest.main()
