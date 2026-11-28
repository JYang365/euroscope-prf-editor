import os
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == "win32", "DPAPI is Windows-only")
class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "sub", "profile.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip(self):
        from store import load_profile, save_profile
        profile = dict(realname="John Yang", cid="1234567", password="s3cret", root="C:\\ES")
        save_profile(profile, self.path)
        self.assertEqual(load_profile(self.path), profile)

    def test_password_not_plaintext(self):
        from store import save_profile
        save_profile(dict(realname="", cid="", password="s3cret", root=""), self.path)
        with open(self.path, "rb") as f:
            self.assertNotIn(b"s3cret", f.read())

    def test_missing_file_defaults(self):
        from store import DEFAULT_ROOT, load_profile
        self.assertEqual(load_profile(self.path), dict(realname="", cid="", password="", root=DEFAULT_ROOT))


if __name__ == "__main__":
    unittest.main()
