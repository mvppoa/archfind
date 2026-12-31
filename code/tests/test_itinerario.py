"""trail/kit/itinerario.py: from printed rows (day, place, words) to seal.txt and the places of a shelf.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_itinerario"""
import pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "trail" / "kit"))
import itinerario, leitor

HAND = [("westminster", "Westminster", -0.1246, 51.4998, "GB", "Westm"), ("york", "York", -1.0815, 53.9590, "GB")]
ROWS = [("1300-05-01", "Westm", "k", "May 1. Westm.", "p. 1"), ("1300-05-02", "St Albans", "k", "May 2. St Albans.", "p. 1"), ("1300-05-02", "St Albans", "k", "May 2. St Albans.", "p. 2"), ("1300-05-03", "York", "k", "May 3. York.", "p. 2"), ("1300-05-04", "Luton", "k", "May 4. Luton.", "p. 2")]


class Itinerary(unittest.TestCase):
    def test_rows_become_placed_days_and_new_towns_get_an_entry(self):
        seals, places, lost = itinerario.place(ROWS, HAND, countries=("GB",)); self.assertEqual([(s[0], s[1]) for s in seals], [("westminster", "1300-05-01"), ("stalbans", "1300-05-02"), ("luton", "1300-05-04")])
        self.assertEqual(sorted(places), ["luton", "stalbans"]); self.assertEqual([l[1] for l in lost], ["York"])

    def test_the_leap_day_of_the_old_calendar_is_put_on_the_day_after(self):
        """1300, 1400, 1500 and 1700 had a 29 February in England, and the calendar of the site has none."""
        x = itinerario.leap(("greenwich", "1300-02-29", "k", "Greenwich", "p. 197")); self.assertEqual(x[1], "1300-03-01"); self.assertIn("29 February", x[4]); self.assertIn("p. 197", x[4])
        for d in ("1304-02-29", "1300-02-28"): self.assertEqual(itinerario.leap(("a", d, "k", "w", "p"))[1], d)

    def test_a_seat_of_the_office_does_not_push_out_the_road(self):
        rows = [("1300-05-01", "York", "k", "a", "p"), ("1300-05-01", "Westm", "k", "b", "p"), ("1300-05-02", "York", "k", "c", "p"), ("1300-05-02", "Westm", "k", "d", "p"), ("1300-05-03", "Westm", "k", "e", "p")]
        seals, _, _ = itinerario.place(rows, HAND, countries=("GB",), seats={"westminster"}); self.assertEqual(sorted(s[0] for s in seals), ["westminster"] * 3 + ["york"] * 2)

    def test_two_towns_of_one_name_get_two_entries(self):
        rows = [("1300-05-01", "Luton", "k", "a", "p"), ("1300-05-02", "Newport", "k", "b", "p"), ("1300-08-01", "Cowes", "k", "c", "p"), ("1300-08-02", "Newport", "k", "d", "p")]
        seals, places, _ = itinerario.place(rows, HAND, countries=("GB",)); two = {s[0] for s in seals if s[0].startswith("newport")}; self.assertEqual(len(two), 2, seals)


if __name__ == "__main__":
    unittest.main()
