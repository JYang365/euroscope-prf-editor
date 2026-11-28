import os
import tempfile
import unittest

try:
    import app
    window = app.App()
    window.withdraw()
except Exception:  # no tkinter, customtkinter or display here
    window = None


@unittest.skipIf(window is None, "needs a display with tkinter and customtkinter")
class FileTree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.paths = [os.path.join(self.root, *p) for p in
                      [("UK", "Area", "Bandbox.prf"), ("UK", "Area", "North.prf"), ("UK", "Tower.prf"), ("Top.prf",)]]
        for p in self.paths:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").close()
        window.root_var.set(self.root)
        window.scan()

    def tearDown(self):
        self.tmp.cleanup()

    def test_grouped_by_folder(self):
        tree = window.tree
        uk = "dir:UK"
        area = "dir:" + os.path.join("UK", "Area")
        self.assertEqual(tree.parent(self.paths[0]), area)
        self.assertEqual(tree.parent(area), uk)
        self.assertEqual(tree.parent(self.paths[3]), "")
        self.assertTrue(tree.item(self.paths[0], "text").endswith("Bandbox.prf"))

    def test_all_selected_by_default(self):
        self.assertEqual(sorted(window.selected()), sorted(self.paths))

    def test_folder_toggle_unticks_everything_inside(self):
        window.toggle("dir:UK")
        self.assertEqual(window.selected(), [self.paths[3]])
        window.toggle("dir:UK")
        self.assertEqual(sorted(window.selected()), sorted(self.paths))

    def test_file_toggle_marks_folder_partial(self):
        window.toggle(self.paths[0])
        self.assertNotIn(self.paths[0], window.selected())
        self.assertTrue(window.tree.item("dir:UK", "text").startswith(app.PARTIAL))
        window.toggle("dir:UK")  # partial folder click ticks everything back
        self.assertEqual(sorted(window.selected()), sorted(self.paths))


if __name__ == "__main__":
    unittest.main()
