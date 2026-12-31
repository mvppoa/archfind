"""The local server answers a page that asks for many files at once, and two pages opened together."""
import pathlib, socket, sys, tempfile, unittest
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / "tools")]
import servidor


class ManyAtOnce(unittest.TestCase):
    def test_sixty_callers_wait_in_line_and_none_is_refused(self):
        """The line fills up before the server takes the first caller: with a line of five, Windows refuses the rest."""
        with tempfile.TemporaryDirectory() as d:
            s = servidor.serve(pathlib.Path(d), pathlib.Path(d) / "none.sqlite", 0); held, refused = [], 0
            try:
                for _ in range(60):
                    c = socket.socket(); c.settimeout(3); held.append(c)
                    try: c.connect(s.server_address)
                    except OSError: refused += 1
                    if refused > 2: break
            finally:
                for c in held: c.close()
                s.server_close()
            self.assertEqual(refused, 0)


if __name__ == "__main__": unittest.main()
