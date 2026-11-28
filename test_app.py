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

    def test_nested_folders(self):
        tree = window.tree
        area = "dir:" + os.path.join("UK", "Area")
        self.assertEqual(tree.parent(self.paths[0]), area)
        self.assertEqual(tree.parent(area), "dir:UK")  # UK > Area > Bandbox.prf
        self.assertEqual(tree.parent(self.paths[2]), "dir:UK")
        self.assertEqual(tree.parent("dir:UK"), "")
        self.assertEqual(tree.parent(self.paths[3]), "")
        self.assertTrue(tree.item(area, "text").endswith(" Area"))
        self.assertEqual(tree.get_children("dir:UK"), (area, self.paths[2]))  # subfolders before files

    def test_groups_collapsed_by_default(self):
        self.assertFalse(window.tree.item("dir:UK", "open"))
        self.assertFalse(window.tree.item("dir:" + os.path.join("UK", "Area"), "open"))

    def test_text_matches_window_size(self):
        import tkinter.font
        tree_font = tkinter.font.Font(font=app.ttk.Style().lookup("Prf.Treeview", "font")).actual()
        label_font = tkinter.font.Font(font=window.status._label.cget("font")).actual()  # what CustomTkinter renders
        self.assertEqual((tree_font["family"], tree_font["size"]), (label_font["family"], label_font["size"]))

    def test_all_selected_by_default(self):
        self.assertEqual(sorted(window.selected()), sorted(self.paths))

    def test_folder_toggle_unticks_everything_inside(self):
        area = "dir:" + os.path.join("UK", "Area")
        window.toggle(area)
        self.assertEqual(sorted(window.selected()), sorted([self.paths[2], self.paths[3]]))
        window.toggle(area)
        self.assertEqual(sorted(window.selected()), sorted(self.paths))

    def test_file_toggle_marks_folder_partial(self):
        area = "dir:" + os.path.join("UK", "Area")
        window.toggle(self.paths[0])
        self.assertNotIn(self.paths[0], window.selected())
        self.assertTrue(window.tree.item(area, "text").startswith(app.PARTIAL))
        window.toggle(area)  # partial folder click ticks everything back
        self.assertEqual(sorted(window.selected()), sorted(self.paths))

if __name__ == "__main__":
    unittest.main()
