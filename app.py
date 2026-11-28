"""EuroScope .prf credential editor: the window. All file logic lives in prf.py and store.py."""
import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

import prf
import store


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EuroScope .prf Credential Editor")
        self.geometry("760x720")
        self.minsize(620, 600)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        profile = store.load_profile()
        self.checks = []  # (BooleanVar, path)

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
        self.files = ctk.CTkScrollableFrame(self, label_text="Profiles to update")
        self.files.grid(row=1, column=0, sticky="nsew", padx=12, pady=6)
        self.files.grid_columnconfigure(2, weight=1)

        # Credentials
        form = ctk.CTkFrame(self)
        form.grid(row=2, column=0, sticky="ew", padx=12, pady=6)
        form.grid_columnconfigure(1, weight=1)
        self.realname = self._entry(form, 0, "Real name", profile["realname"])
        self.cid = self._entry(form, 1, "CID", profile["cid"])

        ctk.CTkLabel(form, text="Rating").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        self.rating = ctk.StringVar(value="OBS")
        ctk.CTkOptionMenu(form, values=prf.RATINGS, variable=self.rating).grid(row=2, column=1, sticky="w", pady=4)

        self.callsign = self._entry(form, 3, "Callsign", "")
        self.callsign.bind("<KeyRelease>", lambda _: self.update_callsign())
        self.preview = ctk.CTkLabel(form, text="", anchor="w")
        self.preview.grid(row=3, column=2, sticky="w", padx=8)
        self.custom = ctk.BooleanVar()
        ctk.CTkCheckBox(form, text="Custom callsign (use exactly as typed)", variable=self.custom,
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

    def scan(self):
        for child in self.files.winfo_children():
            child.destroy()
        self.checks = []
        root = self.scanned_root = self.root_var.get()  # apply always uses the folder these paths came from
        paths = prf.find_prfs(root) if os.path.isdir(root) else []
        if not paths:
            ctk.CTkLabel(self.files, text="No .prf files found under this folder.").grid(row=0, column=0, columnspan=3, pady=8)
        for i, path in enumerate(paths):
            var = ctk.BooleanVar(value=True)
            ctk.CTkCheckBox(self.files, text="", variable=var, width=24).grid(row=i, column=0, padx=(4, 0))
            folder = os.path.relpath(os.path.dirname(path), root)
            ctk.CTkLabel(self.files, text=folder, anchor="w").grid(row=i, column=1, sticky="w", padx=8)
            ctk.CTkLabel(self.files, text=os.path.basename(path), anchor="w").grid(row=i, column=2, sticky="w", padx=8)
            self.checks.append((var, path))
        self.status.configure(text=f"Found {len(paths)} .prf file(s).")

    def update_callsign(self):
        callsign, warn = prf.obs_callsign(self.callsign.get(), self.custom.get())
        self.preview.configure(text=f"→ {callsign}" if callsign else "")
        self.warning.configure(text="Not 2–3 letters: will be used as typed, without _OBS" if warn and callsign else "")

    def apply(self):
        selected = [path for var, path in self.checks if var.get()]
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
