"""A narrow strait that the coarse ground map closes is opened by the list in chao.py, or by hand (pessoa.py: straits)."""
import os, sys, unittest, unittest.mock
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trail", "kit")]
import chao, fora
STRAIT = [[-6.3, 35.98], [-5.3, 36.08], [-4.7, 36.15], [-4.7, 35.95], [-5.3, 35.87], [-6.3, 35.83]]


class Straits(unittest.TestCase):
    BOX, CADIZ, ALMERIA = (-11, 33, 2, 40), [-6.4, 36.5], [-2.45, 36.75]

    def test_closed_without_help(self):
        with unittest.mock.patch.object(chao, "STRAITS", {}), self.assertRaises(ValueError): fora.Abroad(self.BOX, cell=0.12).sea(self.CADIZ, self.ALMERIA, ("a", "b"))

    def test_open_by_the_list_of_the_kit(self):
        w = fora.Abroad(self.BOX, cell=0.12).sea(self.CADIZ, self.ALMERIA, ("a", "b")); self.assertTrue(200 < w["nm"] < 330, w["nm"])

    def test_open_with_the_ring(self):
        w = fora.Abroad(self.BOX, cell=0.12, straits=[STRAIT]).sea(self.CADIZ, self.ALMERIA, ("a", "b")); self.assertTrue(200 < w["nm"] < 330, w["nm"])


if __name__ == "__main__": unittest.main()
