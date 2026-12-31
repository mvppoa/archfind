"""The calendar, the words and the places of the Chinese lives (trail/kit/china.py)."""
import os, sys, tempfile, unittest
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "trail", "kit"))
import china


class Calendar(unittest.TestCase):
    def test_days_known_from_other_books(self):
        for t, want in {"c1368-01-乙亥": "1368-01-23", "c626-06-庚申": "0626-07-02", "c755-11-甲子": "0755-12-16", "c1449-08-壬戌": "1449-09-01", "c1127-05-庚寅": "1127-06-12", "cb207-10": None}.items():
            if want: self.assertEqual(china.date(t), want, t)
        self.assertEqual(china.date("c1722-11-甲午", new=True), "1722-12-20"); self.assertEqual(china.date("c1644-03-丁未", new=True), "1644-04-25"); self.assertEqual(china.off, [])

    def test_days_by_number(self): self.assertEqual(china.date("c1644-03-19", new=True), "1644-04-25"); self.assertEqual(china.date("c1101-07-28"), "1101-08-24")

    def test_months_seasons_and_years(self):
        a, b = china.date("cb207-10").split(".."); self.assertTrue(a.startswith("b207-11") and b.startswith("b207-12"), (a, b))
        a, b = china.date("c200-s1").split(".."); self.assertTrue(a.startswith("0200-02") and b.startswith("0200-0"), (a, b))
        self.assertEqual(china.date("0200..0201"), "0200..0201"); self.assertTrue(china.date("c200-1..0201").endswith("..0201"))

    def test_a_day_that_is_not_in_its_month_is_told(self):
        for t in ("c1368-01-甲戌", "c1368-01-甲午"): china.date(t)
        self.assertEqual(china.off, []); china.date("c1368-01-戊辰"); self.assertEqual(len(china.off), 1); china.off.clear()


class Words(unittest.TestCase):
    def setUp(self):
        self.f = os.path.join(tempfile.mkdtemp(), "KR9.txt")
        with open(self.f, "w", encoding="utf-8") as f: f.write("[p. 001-1a]\n曺操字孟徳(沛國/人)也\n[p. 001-2b]\n建安五年与袁紹\n[p. 002-1a]\n戰於官渡破之\n建安五年又")
        self.b = china.Book(self.f)

    def test_other_ways_of_writing_and_commentary(self): self.assertEqual(self.b.find("曹操字孟德也"), (100, "曺操字孟徳也", "juan 1, leaf 1a"))
    def test_over_a_page(self): self.assertEqual(self.b.find("與袁紹…官渡"), (100, "与袁紹戰於官渡", "juan 1, leaf 2b"))
    def test_in_one_juan(self): self.assertEqual(self.b.find("建安五年", 2)[2], "juan 2, leaf 1a")
    def test_all(self): self.assertEqual(len(self.b.all("建安五年", width=5)), 2)


class Places(unittest.TestCase):
    def test_old_names(self):
        x, y = china.town("襄陽")[0]; self.assertAlmostEqual(x, 112.15, 1); self.assertAlmostEqual(y, 32.02, 1); self.assertIsNone(china.town("不有之縣")[0])


if __name__ == "__main__": unittest.main()
