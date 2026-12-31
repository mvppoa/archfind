"""What WhatsApp and other programs show beside a link to the public site: a title, a description and a picture on every public page."""
import re, struct, sys, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]; S = R / "site/public"; sys.path.insert(0, str(R / "tools"))
WEB = "https://mvppoa.github.io/archfind/"
def pages():
    import publicar
    out = {n: (S / n).read_text(encoding="utf-8") for n in ("index.html", "day.html", "people.html", "sea.html")}
    return {**out, "documents.html": publicar.PAGE}
def tags(t): return dict(re.findall(r'<meta (?:property|name)="([\w:]+)" content="([^"]*)">', t.split("</head>")[0]))
class Preview(unittest.TestCase):
    def test_every_public_page_describes_itself(self):
        for n, t in pages().items():
            m = tags(t)
            self.assertEqual(m.get("og:image"), WEB + "preview.jpg", n); self.assertEqual(m.get("twitter:card"), "summary_large_image", n)
            self.assertEqual(m.get("og:url"), WEB + ("" if n == "index.html" else n), n)
            self.assertTrue(m.get("og:title"), n); self.assertTrue(40 < len(m.get("og:description", "")) <= 160, n); self.assertEqual(m.get("description"), m["og:description"], n)
            self.assertEqual((m.get("og:image:width"), m.get("og:image:height")), ("1200", "630"), n)
    def test_descriptions_differ(self):
        d = [tags(t).get("og:description") for t in pages().values()]; self.assertEqual(len(set(d)), len(d))
    def test_picture_has_the_size_told_and_is_small_enough_for_whatsapp(self):
        b = (S / "preview.jpg").read_bytes(); self.assertLess(len(b), 300_000)
        i = 2
        while b[i + 1] not in (0xC0, 0xC1, 0xC2): i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
        self.assertEqual(struct.unpack(">HH", b[i + 5:i + 9]), (630, 1200))
if __name__ == "__main__": unittest.main()
