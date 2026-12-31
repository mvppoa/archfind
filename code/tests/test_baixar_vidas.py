"""The files the owner said yes to on 23 December 2026 for the whole lives of both Pedros: those and no others, each checked before it is kept."""
import hashlib, io, os, sys, tempfile, unittest, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import baixar_vidas as b


class Listed(unittest.TestCase):
    def test_only_what_he_said_yes_to(self):
        self.assertEqual({f["url"].split("/")[2] for f in b.FILES}, {
            "www.historicalclimatology.com", "upload.wikimedia.org", "cdn.vanderbilt.edu", "dataverse.csuc.cat", "download.geonames.org",
            "digital.bbm.usp.br", "www2.senado.leg.br", "museuimperial.museus.gov.br"})
        self.assertEqual(len([f for f in b.FILES if f["kind"] == "pdf"]), 7)
        self.assertLess(sum(f["size"] for f in b.FILES if f["kind"] != "pdf"), 176e6)
        self.assertLess(sum(f["size"] for f in b.FILES if f["kind"] == "pdf"), 81e6)
        self.assertTrue(all(f["url"].startswith("https://") and f["licence"] and f["title"] and f["source"] for f in b.FILES))

    def test_each_document_goes_to_its_own_man(self):
        first = [f for f in b.FILES if "/dom_pedro_i/" in f["dest"].replace("\\", "/")]
        self.assertEqual([os.path.basename(f["dest"]) for f in first], ["45000008316_Output.o.pdf"])
        self.assertEqual(len([f for f in b.FILES if "/dom_pedro_ii/" in f["dest"].replace("\\", "/")]), 6)
        self.assertEqual(len({f["dest"] for f in b.FILES}), len(b.FILES))


class Archives(unittest.TestCase):
    def put(self, names):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); p = os.path.join(d.name, "x.zip")
        with zipfile.ZipFile(p, "w") as z:
            for n in names:
                z.writestr(n, b"abc")
        return p

    def raw(self, p):
        with open(p, "rb") as f:
            return f.read()

    def test_a_plain_archive_of_data_is_fine(self):
        self.assertEqual(b.in_archive(self.put(["BR.txt", "a/b.shp", "a/b.dbf"])), [])

    def test_a_program_or_a_path_that_climbs_out_is_reported(self):
        self.assertIn("setup.exe", b.in_archive(self.put(["setup.exe"]))[0])
        self.assertIn("../x.txt", b.in_archive(self.put(["../x.txt"]))[0])
        self.assertIn("C:/x.txt", b.in_archive(self.put(["C:/x.txt"]))[0])

    def test_a_damaged_archive_is_reported(self):
        p = self.put(["BR.txt"]); raw = bytearray(self.raw(p)); raw[raw.index(b"abc")] ^= 1
        with open(p, "wb") as f:
            f.write(raw)
        self.assertIn("damaged", b.in_archive(p)[0])

    def test_the_sum_the_source_lists_is_compared(self):
        p = self.put(["a.txt"]); good = hashlib.md5(self.raw(p)).hexdigest(); size = os.path.getsize(p)
        self.assertEqual(b.wrong(p, dict(kind="zip", size=size, md5=good)), [])
        self.assertIn("MD5", b.wrong(p, dict(kind="zip", size=size, md5="0" * 32))[0])


if __name__ == "__main__":
    unittest.main()
