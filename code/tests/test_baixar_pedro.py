"""The files fetched for Dom Pedro II: only the approved ones, each checked before it is kept."""
import hashlib, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import baixar_pedro as b


class Listed(unittest.TestCase):
    def test_only_what_was_approved(self):
        hosts = {f["url"].split("/")[2] for f in b.FILES}
        self.assertEqual(hosts, {"museuimperial.museus.gov.br", "upload.wikimedia.org",
                                 "copernicus-dem-30m.s3.amazonaws.com", "naciscdn.org"})
        self.assertEqual(len([f for f in b.FILES if f["kind"] == "pdf"]), 42)
        self.assertEqual(len(b.FILES), 48)

    def test_no_two_files_share_a_place(self):
        self.assertEqual(len({f["dest"] for f in b.FILES}), len(b.FILES))


class Checked(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = os.path.join(self.d.name, "x")

    def tearDown(self):
        self.d.cleanup()

    def put(self, data):
        with open(self.p, "wb") as f:
            f.write(data)

    def test_good_pdf(self):
        self.put(b"%PDF-1.4\n...\n%%EOF\n")
        self.assertEqual(b.problems(self.p, {"kind": "pdf"}), [])

    def test_a_web_page_is_not_a_pdf(self):
        self.put(b"<!DOCTYPE html><html>not found</html>")
        self.assertIn("does not begin as a pdf", b.problems(self.p, {"kind": "pdf"})[0])

    def test_a_pdf_cut_short(self):
        self.put(b"%PDF-1.4\n" + b"0" * 5000)
        self.assertIn("cut short", b.problems(self.p, {"kind": "pdf"})[0])

    def test_wrong_size_and_sum(self):
        self.put(b"\xff\xd8\xffabc")
        good = {"kind": "jpg", "size": 6, "sha1": hashlib.sha1(b"\xff\xd8\xffabc").hexdigest()}
        self.assertEqual(b.problems(self.p, good), [])
        self.assertEqual(len(b.problems(self.p, dict(good, size=7, sha1="0" * 40))), 2)

    def test_a_pdf_that_can_run_something_is_reported(self):
        self.put(b"%PDF-1.4\n1 0 obj<</OpenAction 2 0 R/JavaScript 3 0 R>>\n%%EOF\n")
        self.assertEqual(b.active_content(self.p), ["/JavaScript", "/OpenAction"])


if __name__ == "__main__":
    unittest.main()
