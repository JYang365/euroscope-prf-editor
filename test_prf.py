import os
import tempfile
import unittest

from prf import RATINGS, patch_file, patch_text

V = dict(realname="John Yang", certificate="1234567", rating="1", callsign="JY_OBS", password="pw")
LINES = [
    "LastSession\trealname\tJohn Yang",
    "LastSession\tcertificate\t1234567",
    "LastSession\trating\t1",
    "LastSession\tcallsign\tJY_OBS",
    "LastSession\tpassword\tpw",
    "LastSession\tserver\tAUTOMATIC",
]
BLOCK_CRLF = "".join(line + "\r\n" for line in LINES)
BLOCK_LF = "".join(line + "\n" for line in LINES)


class PatchText(unittest.TestCase):
    def test_ratings(self):
        self.assertEqual(len(RATINGS), 12)
        self.assertEqual(RATINGS.index("C2"), 5)
        self.assertEqual(RATINGS.index("ADM"), 11)

    def test_strips_and_appends(self):
        text = "A\r\nLastSession\tcallsign\tOLD\r\nB\r\nLastSession\tpassword\tx\r\n"
        self.assertEqual(patch_text(text, V), "A\r\nB\r\n\r\n" + BLOCK_CRLF)

    def test_lf_preserved(self):
        out = patch_text("A\nLastSession\tserver\tX\nB\n", V)
        self.assertEqual(out, "A\nB\n\n" + BLOCK_LF)

    def test_no_trailing_newline(self):
        self.assertEqual(patch_text("A\r\nB", V), "A\r\nB\r\n\r\n" + BLOCK_CRLF)
        self.assertEqual(patch_text("", V), "\r\n" + BLOCK_CRLF)

    def test_reapply_is_idempotent(self):
        once = patch_text("A\r\nB\r\n", V)
        self.assertEqual(patch_text(once, V), once)

    def test_lookalike_keys_untouched(self):
        keep = ["LastSession\tcallsignX\t1", "LastSessionX\tcallsign\t1", "LastSession\tother\t1"]
        out = patch_text("\r\n".join(keep) + "\r\n", V)
        for line in keep:
            self.assertIn(line + "\r\n", out)


class PatchFile(unittest.TestCase):
    def test_unknown_bytes_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.prf")
            with open(path, "wb") as f:
                f.write(b"\x81\xe9\r\n")
            patch_file(path, V)
            with open(path, "rb") as f:
                data = f.read()
            self.assertTrue(data.startswith(b"\x81\xe9\r\n"))
            self.assertTrue(data.endswith(BLOCK_CRLF.encode()))
            self.assertFalse(os.path.exists(path + ".tmp"))


if __name__ == "__main__":
    unittest.main()
