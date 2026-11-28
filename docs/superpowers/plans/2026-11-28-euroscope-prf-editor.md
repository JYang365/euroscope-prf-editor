# EuroScope .prf Credential Editor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A single-`.exe` Windows app that writes one set of VATSIM login credentials (and an optional Hoppie code) into every selected EuroScope `.prf` under a root folder.

**Architecture:** All file logic lives in one pure-Python module (`prf.py`) with no GUI or Windows imports, so it is unit-tested anywhere. `store.py` holds the remembered profile (DPAPI-encrypted password). `app.py` is a thin CustomTkinter window that calls those two. GitHub Actions on `windows-latest` runs the tests and builds the `.exe` with PyInstaller.

**Tech Stack:** Python 3.12, CustomTkinter, pywin32 (`win32crypt`), PyInstaller, stdlib `unittest` (no pytest), GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-28-euroscope-prf-editor-design.md`

## Global Constraints

- Windows-only app. Dependencies: `customtkinter`, `pywin32`, `pyinstaller`, nothing else.
- Flat layout: `prf.py`, `store.py`, `app.py`, `test_prf.py`, `test_store.py`, `requirements.txt`, `README.md`, `.gitignore`, `.github/workflows/build.yml`.
- Ratings, in order, index = `.prf` value: `OBS S1 S2 S3 C1 C2 C3 I1 I2 I3 SUP ADM` (0–11).
- Appended block, exact order, tab-separated, preceded by one blank line:
  `LastSession\trealname\t{name}`, `certificate\t{cid}`, `rating\t{n}`, `callsign\t{cs}`, `password\t{pw}`, `server\tAUTOMATIC`.
- Strip only lines whose first two tab fields are exactly `LastSession` and one of the six keys. Touch nothing else.
- Preserve each `.prf`'s line ending (CRLF if the file contains `\r\n`, else LF; an empty file gets CRLF).
- Hoppie file name is `TopSkyCPDLChoppieCode.txt`. Overwrite it with exactly the code, no trailing newline. Blank code means no Hoppie writes.
- Nothing is written until the user clicks Apply, and only the checked files are written.
- Git: author and committer are `John Yang <80060163+JYang365@users.noreply.github.com>`, with no co-author or AI lines. Work on branch `feat/initial-app`. Open the issue first, then put `Closes #N` in the PR body. No AI-assistant mention in any file, commit, issue or PR.

## Review Focus

1. **Re-applying the same credentials:** the second Apply must leave the file byte-identical to the first. Blank lines must not pile up at the end, and the block must not be duplicated. Test: `test_reapply_is_idempotent` (Task 1).
2. **`.prf` with no trailing newline, or LF-only:** the block is still on its own lines with one blank line before it, using the file's own ending. Tests: `test_no_trailing_newline`, `test_lf_preserved` (Task 1).
3. **Non-ASCII bytes in a `.prf`, or an accented real name:** unknown bytes round-trip unchanged. A name that can't be encoded in cp1252 is reported for that file and doesn't crash the app. Tests: `test_unknown_bytes_roundtrip`, `test_unencodable_name_reported` (Task 1, Task 2).
4. **Look-alike keys, and values containing a tab or newline:** `LastSession\tcallsignX`, `LastSessionX\tcallsign` and other `LastSession` keys survive. A value with `\t`, `\r` or `\n` is refused before any write, because it would create extra lines. Tests: `test_lookalike_keys_untouched`, `test_validate_rejects_control_chars` (Task 1, Task 2).
5. **A `.prf` that is locked or read-only (for example, EuroScope is open):** that file is reported as failed, every other selected file is still written, and no file is left half-written (the write is atomic). Test: `test_apply_continues_after_failure` (Task 2).

---

### Task 1: Patch engine

**Files:**
- Create: `prf.py`, `test_prf.py`, `requirements.txt`, `.gitignore`

**Interfaces:**
- Produces:
  - `RATINGS: list[str]`: the 12 names in order.
  - `KEYS: tuple[str, ...] = ("realname", "certificate", "rating", "callsign", "password", "server")`
  - `patch_text(text: str, values: dict[str, str]) -> str`. `values` holds the first five keys (rating already numeric, e.g. `"1"`). `server` is always `AUTOMATIC`. Removes matching lines, trims trailing blank lines at end of file only, then appends `nl + block` with each line ending in `nl`.
  - `patch_file(path: str, values: dict[str, str]) -> None`. Reads with `encoding="cp1252", errors="surrogateescape", newline=""`, writes the same way to `path + ".tmp"`, then `os.replace`. Raises `OSError`/`UnicodeEncodeError` to the caller.

- [ ] **Step 1:** Set the local git identity, create the branch and write `requirements.txt` (`customtkinter`, `pywin32; sys_platform == "win32"`, `pyinstaller`) and `.gitignore` (`__pycache__/`, `build/`, `dist/`, `*.spec`, `*.tmp`).

```bash
git config user.name "John Yang"
git config user.email "80060163+JYang365@users.noreply.github.com"
git checkout -b feat/initial-app
```

- [ ] **Step 2: Write failing tests in `test_prf.py`** (`unittest`). `V = dict(realname="John Yang", certificate="1234567", rating="1", callsign="JY_OBS", password="pw")`, and `BLOCK` is the six lines joined with the chosen ending.
  - `test_ratings`: `RATINGS.index("C2") == 5`, `RATINGS.index("ADM") == 11`, `len(RATINGS) == 12`.
  - `test_strips_and_appends`: input `"A\r\nLastSession\tcallsign\tOLD\r\nB\r\nLastSession\tpassword\tx\r\n"` gives `"A\r\nB\r\n\r\n" + BLOCK_CRLF`.
  - `test_lf_preserved`: an LF-only input gives output with no `\r`.
  - `test_no_trailing_newline`: `"A\r\nB"` gives `"A\r\nB\r\n\r\n" + BLOCK_CRLF`. Also, `""` gives `"\r\n" + BLOCK_CRLF`, because an empty file defaults to CRLF.
  - `test_reapply_is_idempotent`: `patch_text(patch_text(t, V), V) == patch_text(t, V)`.
  - `test_lookalike_keys_untouched`: `LastSession\tcallsignX\t1`, `LastSessionX\tcallsign\t1` and `LastSession\tother\t1` all remain in the output.
  - `test_unknown_bytes_roundtrip`: a temp file containing bytes `b"\x81\xe9\r\n"` gets `patch_file`, and the output starts with `b"\x81\xe9\r\n"`.

- [ ] **Step 3:** Run `python -m unittest -v`. Expected: the tests fail with ImportError.
- [ ] **Step 4:** Implement `RATINGS`, `KEYS`, `patch_text` and `patch_file` in `prf.py`. Match a line by `line.split("\t")[:2] == ["LastSession", key]` for `key in KEYS`.
- [ ] **Step 5:** Run `python -m unittest -v`. Expected: all pass.
- [ ] **Step 6:** Commit with `git add prf.py test_prf.py requirements.txt .gitignore` and `git commit -m "Add .prf LastSession patch engine"`.

### Task 2: Discovery, Hoppie, callsign, validation, apply

**Files:**
- Modify: `prf.py`, `test_prf.py`

**Interfaces:**
- Consumes: `patch_file`, `KEYS` (Task 1).
- Produces:
  - `HOPPIE_NAME = "TopSkyCPDLChoppieCode.txt"`
  - `find_prfs(root: str) -> list[str]`: absolute paths of all `*.prf` under `root` (case-insensitive extension), sorted by relative path.
  - `find_hoppie(prf_path: str, root: str) -> str | None`: checks `dirname(prf_path)`, then each parent, stopping after `root` (inclusive). Returns the first existing `HOPPIE_NAME`.
  - `obs_callsign(text: str, custom: bool) -> tuple[str, bool]`: returns `(callsign, warn)`. Input is stripped. If `custom`, returns `(text, False)`. If the text is 2–3 ASCII letters, returns `(text.upper() + "_OBS", False)`. Otherwise returns `(text, True)`.
  - `validate(values: dict[str, str]) -> tuple[list[str], list[str]]`: returns `(blank_keys, bad_keys)` over the five credential keys. Bad means the value contains `\t`, `\r` or `\n`.
  - `apply(prf_paths: list[str], root: str, values: dict[str, str], hoppie_code: str) -> list[tuple[str, str]]`: patches each file and records `(path, str(error))` on `OSError`/`UnicodeEncodeError`, then carries on. If `hoppie_code` is not blank, writes each distinct `find_hoppie` result once (`newline=""`, no trailing newline), recording errors the same way. Returns the failures.

- [ ] **Step 1: Write failing tests** (with `tempfile.TemporaryDirectory`).
  - `test_find_prfs`: `root/UK/Area/London AC/Bandbox.prf`, `root/X.PRF` and `root/a.txt` give exactly the two `.prf` paths.
  - `test_find_hoppie_nearest`: with Hoppie files at `root/` and `root/UK/`, a prf in `root/UK/Area/` resolves to `root/UK/…`.
  - `test_find_hoppie_none`: no Hoppie file gives `None`. A Hoppie file in a sibling folder is not matched.
  - `test_obs_callsign`: `("jy", False)` gives `("JY_OBS", False)`, `("ABC", False)` gives `("ABC_OBS", False)`, `("J", False)` gives `("J", True)`, `("EGLL_APP", False)` gives `("EGLL_APP", True)`, and `("EGLL_APP", True)` gives `("EGLL_APP", False)`.
  - `test_validate_rejects_control_chars`: `validate({**V, "password": "a\tb", "realname": ""}) == (["realname"], ["password"])`.
  - `test_apply_writes_hoppie_once`: two prfs share one Hoppie file. The result is `[]`, and the file's bytes equal `b"CODE"`.
  - `test_apply_blank_hoppie_skips`: the existing Hoppie content is unchanged.
  - `test_apply_continues_after_failure`: the first path is a directory named `bad.prf` (so the open fails) and the second is a real prf. The result has one entry for `bad.prf`, and the second file contains the block.
  - `test_unencodable_name_reported`: `realname="陳"` gives one `UnicodeEncodeError` entry, and the original file is unchanged.

- [ ] **Step 2:** Run `python -m unittest -v`. Expected: the new tests fail.
- [ ] **Step 3:** Implement the five functions in `prf.py`.
- [ ] **Step 4:** Run `python -m unittest -v`. Expected: all pass.
- [ ] **Step 5:** Commit with `git commit -am "Add prf discovery, Hoppie code, callsign and apply"`.

### Task 3: Remembered profile (DPAPI)

**Files:**
- Create: `store.py`, `test_store.py`

**Interfaces:**
- Produces:
  - `PROFILE_PATH = os.path.join(os.environ.get("APPDATA", "."), "EuroScope-prf-editor", "profile.json")`. This is per-user and always writable, unlike a folder next to the `.exe`.
  - `DEFAULT_ROOT = os.path.join(os.environ.get("APPDATA", ""), "EuroScope")`
  - `load_profile(path: str = PROFILE_PATH) -> dict[str, str]`: keys `realname`, `cid`, `password`, `root`. A missing or corrupt file, or a password DPAPI can't decrypt (another account), gives `""` for that value (or `DEFAULT_ROOT` for `root`).
  - `save_profile(profile: dict[str, str], path: str = PROFILE_PATH) -> None`: creates the parent dir and stores the password as `base64(win32crypt.CryptProtectData(pw.encode(), None, None, None, None, 0))`. Reading it back uses `CryptUnprotectData(...)[1]`. Imports `win32crypt` inside the functions so `store.py` can be imported on non-Windows.

- [ ] **Step 1: Write failing tests**, the whole class decorated `@unittest.skipUnless(sys.platform == "win32", "DPAPI")`.
  - `test_roundtrip`: after save and load in a temp path, the result equals the input.
  - `test_password_not_plaintext`: `"s3cret"` doesn't appear in the raw file bytes.
  - `test_missing_file_defaults`: `load_profile(nonexistent)["root"] == DEFAULT_ROOT`, and the other values are `""`.
- [ ] **Step 2:** Run `python -m unittest -v`. Expected on Linux: the 3 tests are skipped and the rest pass. They run for real in CI (Task 5).
- [ ] **Step 3:** Implement `store.py`.
- [ ] **Step 4:** Commit with `git add store.py test_store.py` and `git commit -m "Add DPAPI-encrypted profile storage"`.

### Task 4: GUI

**Files:**
- Create: `app.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `class App(customtkinter.CTk)`, run by `if __name__ == "__main__": App().mainloop()`.

Layout (one window, top to bottom):
1. **Root row:** an entry for the root path (from the profile), a Browse button (`filedialog.askdirectory`) and a Scan button. The app runs Scan once on start.
2. **File list:** a `CTkScrollableFrame` with one row per prf, holding a checkbox (checked by default), the folder relative to root (`.` when the file is at the root itself) and the filename. When nothing is found, it shows "No .prf files found under this folder."
3. **My Profile:** Real name and CID entries.
4. **Session:** a Rating `CTkOptionMenu(values=RATINGS)` (default `OBS`). A Callsign entry with a live preview label to its right, bound to `<KeyRelease>`, showing `obs_callsign(...)[0]`, plus the warning "Not 2–3 letters: will be used as typed, without _OBS" when `warn`. A "Custom callsign" checkbox. A Password entry with `show="•"` and a Show checkbox. A "Hoppie / ACARS code (optional)" entry.
5. **Apply button**, plus a status label.

Apply flow:
1. Collect the checked paths. If there are none, the status shows "No files selected." and the flow stops.
2. Run `validate`. Bad keys show an error box ("Tabs and line breaks aren't allowed in: …") and the flow stops. Blank keys show a yes/no prompt ("These fields are blank: … Apply anyway?").
3. Save the profile (realname, cid, password, root), then call `apply`.
4. Show the result: "Updated N file(s)." or an error box listing each failed path and its reason.

- [ ] **Step 1:** Implement `app.py`.
- [ ] **Step 2:** Smoke-test the build and teardown. `tkinter` isn't installed in this container, so the import check and the window check run on the Windows CI runner (Task 5). Locally, run `python -m py_compile app.py`. Expected: no output.
- [ ] **Step 3:** Commit with `git add app.py` and `git commit -m "Add CustomTkinter GUI"`.

### Task 5: CI build, README, issue and PR

**Files:**
- Create: `.github/workflows/build.yml`, `README.md`

- [ ] **Step 1:** Write `build.yml`.
  - **Name:** `Build`.
  - **Triggers:** `push` on `main`, and `pull_request`, so the PR is checked on Windows before merge. Please confirm you want the `pull_request` trigger. It isn't in the spec.
  - **Job:** runs on `windows-latest`, with `actions/checkout@v4` and `actions/setup-python@v5` (`3.12`). It runs `pip install -r requirements.txt` and `python -m unittest -v`.
  - **Smoke check:** `python -c "import app; a = app.App(); a.update(); a.destroy()"`.
  - **Build:** `pyinstaller --onefile --windowed --name EuroScope-prf-editor --collect-data customtkinter app.py`.
  - **Upload:** `actions/upload-artifact@v4` with `name: EuroScope-prf-editor` and `path: dist/EuroScope-prf-editor.exe`.
- [ ] **Step 2:** Write `README.md` covering what the app does, where to download the build (the Actions run's artifact), what it changes (the six `LastSession` lines and the Hoppie file), that the profile lives in `%APPDATA%\EuroScope-prf-editor` with the password encrypted by Windows DPAPI, and how to run it from source.
- [ ] **Step 3:** Commit with `git add .github README.md` and `git commit -m "Add Windows build workflow and README"`. Then run `git push -u origin feat/initial-app`.
- [ ] **Step 4:** Open the issue "Build EuroScope .prf credential editor" with a short summary that links the spec. Open the PR from `feat/initial-app` to `main` with a summary and `Closes #<issue>`, and no AI attribution.
- [ ] **Step 5:** Watch the PR's CI run. Expected: the tests pass, including the 3 DPAPI tests, the smoke check passes, and the artifact `EuroScope-prf-editor` contains the `.exe`.
