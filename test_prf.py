import os
import tempfile
import unittest

from prf import HOPPIE_NAME, RATINGS, apply, find_hoppie, find_prfs, obs_callsign, patch_file, patch_text, validate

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


def touch(path, data=b""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def read(path):
    with open(path, "rb") as f:
        return f.read()


class Discovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def p(self, *parts):
        return os.path.join(self.root, *parts)

    def test_find_prfs(self):
        a = self.p("UK", "Area", "London AC", "Bandbox.prf")
        b = self.p("X.PRF")
        for f in (a, b, self.p("a.txt")):
            touch(f)
        self.assertEqual(sorted(find_prfs(self.root)), sorted([a, b]))

    def test_find_hoppie_nearest(self):
        touch(self.p(HOPPIE_NAME))
        touch(self.p("UK", HOPPIE_NAME))
        prf = self.p("UK", "Area", "a.prf")
        touch(prf)
        self.assertEqual(find_hoppie(prf, self.root), self.p("UK", HOPPIE_NAME))

    def test_find_hoppie_none(self):
        prf = self.p("UK", "a.prf")
        touch(prf)
        touch(self.p("Other", HOPPIE_NAME))
        self.assertIsNone(find_hoppie(prf, self.root))

    def test_find_hoppie_outside_root(self):
        touch(self.p(HOPPIE_NAME))  # above both folders, so outside the chosen root
        prf = self.p("elsewhere", "a.prf")
        touch(prf)
        self.assertIsNone(find_hoppie(prf, self.p("chosen")))

    def test_failed_hoppie_write_keeps_file(self):
        hop = self.p(HOPPIE_NAME)
        touch(hop, b"OLD")
        prf = self.p("a.prf")
        touch(prf)
        errors = apply([prf], self.root, V, "CODE\u0141")
        self.assertEqual([e[0] for e in errors], [hop])
        self.assertEqual(read(hop), b"OLD")

    def test_apply_writes_hoppie_once(self):
        hop = self.p("UK", HOPPIE_NAME)
        touch(hop, b"OLD\r\n")
        prfs = [self.p("UK", "a.prf"), self.p("UK", "Area", "b.prf")]
        for f in prfs:
            touch(f, b"A\r\n")
        self.assertEqual(apply(prfs, self.root, V, "CODE"), [])
        self.assertEqual(read(hop), b"CODE")
        for f in prfs:
            self.assertTrue(read(f).endswith(BLOCK_CRLF.encode()))

    def test_apply_blank_hoppie_skips(self):
        hop = self.p(HOPPIE_NAME)
        touch(hop, b"OLD")
        prf = self.p("a.prf")
        touch(prf)
        self.assertEqual(apply([prf], self.root, V, "  "), [])
        self.assertEqual(read(hop), b"OLD")

    def test_apply_continues_after_failure(self):
        bad = self.p("bad.prf")
        os.makedirs(bad)
        good = self.p("good.prf")
        touch(good, b"A\r\n")
        errors = apply([bad, good], self.root, V, "")
        self.assertEqual([e[0] for e in errors], [bad])
        self.assertTrue(read(good).endswith(BLOCK_CRLF.encode()))

    def test_unencodable_name_reported(self):
        prf = self.p("a.prf")
        touch(prf, b"A\r\n")
        errors = apply([prf], self.root, {**V, "realname": "\u9673"}, "")
        self.assertEqual(len(errors), 1)
        self.assertEqual(read(prf), b"A\r\n")
        self.assertFalse(os.path.exists(prf + ".tmp"))


class Fields(unittest.TestCase):
    def test_obs_callsign(self):
        self.assertEqual(obs_callsign("jy", False), ("JY_OBS", False))
        self.assertEqual(obs_callsign(" ABC ", False), ("ABC_OBS", False))
        self.assertEqual(obs_callsign("J", False), ("J", True))
        self.assertEqual(obs_callsign("EGLL_APP", False), ("EGLL_APP", True))
        self.assertEqual(obs_callsign("EGLL_APP", True), ("EGLL_APP", False))

    def test_validate_rejects_control_chars(self):
        self.assertEqual(validate({**V, "password": "a\tb", "realname": ""}), (["realname"], ["password"]))

    def test_validate_rejects_unencodable(self):
        self.assertEqual(validate({**V, "realname": "\u0141ukasz"}), ([], ["realname"]))
        self.assertEqual(validate({**V, "realname": "J\u00e9r\u00f4me"}), ([], []))


if __name__ == "__main__":
    unittest.main()
