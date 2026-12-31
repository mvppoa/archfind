import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import baixar_mundo as M


class Plain(unittest.TestCase):
    def test_marks_go_and_words_stay(self):
        self.assertEqual(M.plain("{{header|title=x}}\n二十七年，[[始皇]]巡[[隴西郡|隴西]]、北地。{{*|應劭曰}}<ref>note</ref>-{出}-'''雞頭山'''"), "二十七年，始皇巡隴西、北地。(應劭曰)出雞頭山\n")

    def test_a_page_laid_out_by_the_wiki_keeps_its_words_and_drops_readings_and_page_marks(self):
        self.assertEqual(M.bare('<div><style>.a{}</style><p>天正十年<ruby>六月<rp>(</rp><rt>ろくがつ</rt><rp>)</rp></ruby>二日<sup class="reference">[1]</sup></p><p>備中&amp;播磨</p><!-- x --></div>'), "天正十年六月二日\n備中&播磨\n")

    def test_every_file_has_a_name_of_its_own(self):
        for who in M.ARCHIVE | M.WIKI:
            names = list(M.ARCHIVE.get(who, {}).values()) + list(M.WIKI.get(who, {}).values()); self.assertEqual(len(names), len(set(names)), who)


if __name__ == "__main__": unittest.main()
