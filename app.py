"""EuroScope .prf credential editor: the window. All file logic lives in prf.py and store.py."""
import os
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

import prf
import store

CHECKED, UNCHECKED, PARTIAL = "☑ ", "☐ ", "▣ "


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EuroScope .prf Credential Editor")
        self.geometry("760x720")
        self.minsize(620, 600)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        profile = store.load_profile()
        self.checked = {}  # .prf path -> ticked

        # Root folder
        top = ctk.CTkFrame(self)
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
        top.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(top, text="EuroScope folder").grid(row=0, column=0, padx=8, pady=8)
        self.root_var = ctk.StringVar(value=profile["root"])
        ctk.CTkEntry(top, textvariable=self.root_var).grid(row=0, column=1, sticky="ew", pady=8)
        ctk.CTkButton(top, text="Browse…", width=80, command=self.browse).grid(row=0, column=2, padx=(8, 0))
        ctk.CTkButton(top, text="Scan", width=80, command=self.scan).grid(row=0, column=3, padx=8)

        # File list
        # One ttk.Treeview instead of a CTk widget per row: CTk rows took ~10 ms each and froze the window.
        files = ctk.CTkFrame(self)
        files.grid(row=1, column=0, sticky="nsew", padx=12, pady=6)
        files.grid_columnconfigure(0, weight=1)
        files.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(files, text="Profiles to update (click to tick or untick; a folder ticks everything inside)"
                     ).grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(6, 0))
        self._style_tree()
        self.tree = ttk.Treeview(files, show="tree", selectmode="browse", style="Prf.Treeview")
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=8)
        scroll = ctk.CTkScrollbar(files, command=self.tree.yview)
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 4), pady=8)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Button-1>", self._on_click)
        self.tree.bind("<space>", lambda _: self.toggle(self.tree.focus()))

        # Credentials
        form = ctk.CTkFrame(self)
        form.grid(row=2, column=0, sticky="ew", padx=12, pady=6)
        form.grid_columnconfigure(1, weight=1)
        self.realname = self._entry(form, 0, "Real name", profile["realname"])
        self.cid = self._entry(form, 1, "CID", profile["cid"])

        ctk.CTkLabel(form, text="Rating").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        self.rating = ctk.StringVar(value="OBS")
        ctk.CTkOptionMenu(form, values=prf.RATINGS, variable=self.rating).grid(row=2, column=1, sticky="w", pady=4)

        self.callsign = self._entry(form, 3, "Initials", "")
        self.callsign.bind("<KeyRelease>", lambda _: self.update_callsign())
        self.preview = ctk.CTkLabel(form, text="", anchor="w")
        self.preview.grid(row=3, column=2, sticky="w", padx=8)
        self.custom = ctk.BooleanVar()
        ctk.CTkCheckBox(form, text="Custom callsign (for staff callsigns, used exactly as typed)", variable=self.custom,
                        command=self.update_callsign).grid(row=4, column=1, sticky="w", pady=4)
        self.warning = ctk.CTkLabel(form, text="", text_color="orange", anchor="w")
        self.warning.grid(row=5, column=1, columnspan=2, sticky="w")

        self.password = self._entry(form, 6, "Password", profile["password"])
        self.password.configure(show="•")
        self.show_pw = ctk.BooleanVar()
        ctk.CTkCheckBox(form, text="Show", variable=self.show_pw, width=60,
                        command=lambda: self.password.configure(show="" if self.show_pw.get() else "•")
                        ).grid(row=6, column=2, sticky="w", padx=8)

        self.hoppie = self._entry(form, 7, "Hoppie / ACARS code (optional)", "")

        # Apply
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=3, column=0, sticky="ew", padx=12, pady=(6, 12))
        bottom.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(bottom, text="Apply to selected", command=self.apply).grid(row=0, column=0)
        self.status = ctk.CTkLabel(bottom, text="", anchor="w")
        self.status.grid(row=0, column=1, sticky="ew", padx=12)

        self.update_callsign()
        self.scan()

    def _entry(self, parent, row, label, value):
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
        entry = ctk.CTkEntry(parent)
        entry.insert(0, value)
        entry.grid(row=row, column=1, sticky="ew", pady=4)
        return entry

    def browse(self):
        folder = filedialog.askdirectory(initialdir=self.root_var.get() or None)
        if folder:
            self.root_var.set(os.path.normpath(folder))
            self.scan()

    def _style_tree(self):
        dark = ctk.get_appearance_mode() == "Dark"
        bg, fg, sel = ("#2b2b2b", "#dce4ee", "#1f538d") if dark else ("#f9f9fa", "#1a1a1a", "#3b8ed0")
        style = ttk.Style(self)
        style.theme_use("default")
        # Plain ttk doesn't follow CustomTkinter's font or DPI scaling, so match them by hand.
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        font = (ctk.CTkFont().cget("family"), -round(13 * scale))  # negative = pixels, as CustomTkinter uses
        style.configure("Prf.Treeview", background=bg, fieldbackground=bg, foreground=fg, font=font,
                        rowheight=round(28 * scale), borderwidth=0)
        style.map("Prf.Treeview", background=[("selected", sel)], foreground=[("selected", "white")])

    def scan(self):
        self.tree.delete(*self.tree.get_children())
        self.checked = {}
        self.names = {}  # tree item -> label without its tick mark
        root = self.scanned_root = self.root_var.get()  # apply always uses the folder these paths came from
        paths = prf.find_prfs(root) if os.path.isdir(root) else []
        if not paths:
            self.tree.insert("", "end", text="No .prf files found under this folder.")
        # Nested folders, all collapsed; at each level subfolders come before files, both alphabetical.
        def key(p):
            parts = os.path.relpath(p, root).split(os.sep)
            return [(0, d.lower()) for d in parts[:-1]] + [(1, parts[-1].lower())]
        for path in sorted(paths, key=key):
            parent = ""
            for folder in os.path.relpath(os.path.dirname(path), root).split(os.sep):
                if folder == ".":
                    break
                iid = "dir:" + (os.path.join(parent[4:], folder) if parent else folder)
                if not self.tree.exists(iid):
                    self.tree.insert(parent, "end", iid=iid, open=False)
                    self.names[iid] = folder
                parent = iid
            self.tree.insert(parent, "end", iid=path)
            self.names[path] = os.path.basename(path)
            self.checked[path] = True
        self._refresh(self.tree.get_children())
        self.status.configure(text=f"Found {len(paths)} .prf file(s).")

    def _on_click(self, event):
        if "indicator" not in self.tree.identify_element(event.x, event.y):  # the arrow only expands/collapses
            self.toggle(self.tree.identify_row(event.y))

    def _files_under(self, iid):
        if iid in self.checked:
            return [iid]
        return [f for child in self.tree.get_children(iid) for f in self._files_under(child)]

    def toggle(self, iid):
        files = self._files_under(iid) if iid else []
        if not files:
            return
        tick = not all(self.checked[f] for f in files)  # a partial or empty folder ticks everything
        for f in files:
            self.checked[f] = tick
        self._refresh(self.tree.get_children())

    def _refresh(self, iids):
        """Redraw tick marks; returns the state of the given items as a set of bools."""
        states = set()
        for iid in iids:
            if iid in self.checked:
                state = {self.checked[iid]}
            else:
                state = self._refresh(self.tree.get_children(iid))
            mark = PARTIAL if len(state) > 1 else CHECKED if state == {True} else UNCHECKED
            if iid in self.names:
                self.tree.item(iid, text=mark + self.names[iid])
            states |= state
        return states

    def selected(self):
        return [path for path, ticked in self.checked.items() if ticked]

    def update_callsign(self):
        callsign, warn = prf.obs_callsign(self.callsign.get(), self.custom.get())
        self.preview.configure(text=f"→ {callsign}" if callsign else "")
        self.warning.configure(text="Not 2–3 letters: will be used as typed, without _OBS" if warn and callsign else "")

    def apply(self):
        selected = self.selected()
        if not selected:
            self.status.configure(text="No files selected.")
            return
        values = dict(
            realname=self.realname.get().strip(),
            certificate=self.cid.get().strip(),
            rating=str(prf.RATINGS.index(self.rating.get())),
            callsign=prf.obs_callsign(self.callsign.get(), self.custom.get())[0],
            password=self.password.get(),
        )
        blank, bad = prf.validate(values)
        if bad:
            messagebox.showerror("Invalid input", "Tabs, line breaks and characters EuroScope can't store aren't allowed in: " + ", ".join(bad))
            return
        if blank and not messagebox.askyesno("Blank fields", f"These fields are blank: {', '.join(blank)}\n\nApply anyway?"):
            return
        try:
            store.save_profile(dict(realname=values["realname"], cid=values["certificate"],
                                    password=values["password"], root=self.scanned_root))
        except Exception as e:  # saving the profile is a convenience; never block the apply on it
            messagebox.showwarning("Profile not saved", f"Couldn't remember your profile: {e}")
        errors = prf.apply(selected, self.scanned_root, values, self.hoppie.get())
        if errors:
            messagebox.showerror("Some files failed", "\n\n".join(f"{p}\n{e}" for p, e in errors))
        self.status.configure(text=f"Updated {len(selected) - sum(p in selected for p, _ in errors)} of {len(selected)} file(s).")


if __name__ == "__main__":
    App().mainloop()
