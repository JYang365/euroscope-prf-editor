# EuroScope .prf Credential Editor — Design Doc

Date: 2026-11-28
Author: John Yang (design captured by Claude)

## Intent & Why

EuroScope profile files (`.prf`) store a controller's login credentials
(real name, CID, rating, callsign, password) in a plain-text
`LastSession` block. Switching between profiles, logging on as an
observer (required to use an `_OBS` callsign per VATSIM Code of Conduct
C3), or updating a Hoppie/ACARS code currently means manually editing
these files by hand, one at a time, across however many `.prf` files
exist under a controller's EuroScope installation.

This app is a small Windows desktop tool, for any VATSIM controller (not
tied to any one vACC), that scans an EuroScope folder for all `.prf`
files, lets the user pick which ones to touch, and applies one set of
credentials to all of them in a single action — including deriving an
observer callsign automatically from initials.

## Goals

- Scan a configurable root folder (default
  `C:\Users\<user>\AppData\Roaming\EuroScope`) recursively for all
  `.prf` files.
- List every `.prf` found, showing both its relative folder path and its
  filename (e.g. folder `UK\Area\London AC`, file `Bandbox.prf`).
- Select/deselect individual files to apply to (all pre-selected by
  default).
- A one-time "My Profile" area: realname and CID, remembered locally
  (single local user/profile — no switching between multiple saved
  identities).
- Apply the same `LastSession` credential block to every selected file:
  realname, certificate (CID), rating, callsign, password, server.
- Rating selectable from the full set EuroScope supports: OBS, S1, S2,
  S3, C1, C2, C3, I1, I2, I3, SUP, ADM — mapped to their numeric
  `.prf` values 0–11 (see Approaches/Constraints below for where this
  mapping comes from).
- A "smart" callsign field: typing 2–3 letters live-shows `_OBS`
  appended to the right of the box (e.g. typing `JY` shows `JY_OBS`). A
  "custom callsign" toggle switches to verbatim freeform entry (no
  suffix, no warning) for staff/non-observer callsigns. Without that
  toggle, anything outside 2–3 letters is used as typed but shows a
  non-blocking warning that it wasn't auto-suffixed.
- Password field: masked by default with a show/hide toggle. Stored
  locally, encrypted via Windows DPAPI (tied to the Windows account —
  no separate master password).
- Validate before applying: warn (non-blocking is fine, builder's call
  on whether to hard-block) if realname, certificate, rating, callsign,
  or password is blank. The Hoppie/ACARS code is optional — no warning
  if blank.
- Hoppie/CPDLC: recursively find every file literally named
  `TopSkyCPDLChoppieCode.txt` under the configured root. For each
  selected `.prf`, find the nearest such file by walking up from the
  `.prf`'s own folder toward the root, and overwrite its contents with
  the entered ACARS logon code. If none is found in that file's
  ancestry, skip silently for that `.prf`.
- Patch files in place: for every selected `.prf`, remove *all* existing
  `LastSession` lines for realname/certificate/rating/callsign/password/
  server wherever they occur in the file (exact tab-delimited key match,
  so only lines starting `LastSession\t<key>` are touched), then append
  a fresh block — a blank line followed by the six `LastSession` lines —
  at the end of the file. Nothing else in the file is modified or
  reordered.
- Ship as a single Windows `.exe` (Python + CustomTkinter, packaged with
  PyInstaller).
- Live in its own GitHub repository, laid out so a GitHub Actions
  workflow builds the `.exe` automatically (see "Repository & CI/CD"
  below) rather than requiring a local PyInstaller run every release.

## Non-Goals

- Not a KWIQ-specific or vACC-branded tool — general VATSIM use.
- Not a replacement for ORBB Configurator. Sectorfile/path rewriting,
  `structure.json`-driven file reorganization, and KWIQ-specific
  defaults stay out of scope for this app.
- No cloud sync, no multiple saved identities/profiles to switch
  between — one local user, one remembered profile.
- No editing of `.prf` settings beyond the six `LastSession` credential
  lines and the Hoppie code file.

## Anti-Goals

Things that would make this a failure even if it "runs":

- Corrupting a `.prf` by matching the wrong lines (losing unrelated
  settings). Line matching must stay conservative — exact
  tab-delimited key prefix only.
- Storing the password somewhere another Windows account/user could
  read it.
- Applying any change without the user having explicitly selected the
  file and clicked an explicit "Apply" action — no silent writes.

## Constraints

- Windows-only (DPAPI and EuroScope both are Windows-specific).
- Minimal external dependencies: `customtkinter`, `pywin32` (for DPAPI),
  `pyinstaller`. No other third-party packages unless unavoidable.
- Flat, minimal file/folder structure for the codebase.
- Complete file outputs, not partial diffs, for every file produced.

## Approaches Considered

1. **Python + CustomTkinter, packaged with PyInstaller — chosen.** Free
   (MIT-licensed), modern rounded/dark-mode-capable look with very
   little styling work, and the same toolchain John already uses and
   knows how to package (ORBB Configurator uses the same stack). Lowest
   friction path to "good-looking and free" with no new build pipeline
   to learn.
2. **PySide6/Qt.** More native-feeling polish, but a heavier dependency
   and LGPL distribution terms that need more care than this
   single-purpose tool warrants. Rejected.
3. **A local web-wrapped app** (e.g. a bundled browser view over a small
   local server). Rejected — adds packaging and runtime complexity for
   what is fundamentally a local file-editing GUI with no need for web
   technology.

Chosen: **1**, since John deferred the GUI-framework choice and this is
the lowest-friction option that still looks good and stays free.

## Decisions (as settled in conversation)

- Standalone app, general VATSIM audience, no vACC branding.
- Default scan root: `C:\Users\<user>\AppData\Roaming\EuroScope`,
  user-editable.
- File list shows folder path (e.g. `UK\Area\London AC` or
  `ORBB-2612-DEV`) and `.prf` filename separately; all files pre-checked,
  user can deselect individual ones.
- "My Profile": CID and realname are fixed and remembered across runs
  (single user, no profile switching).
- Rating dropdown covers all 12 EuroScope rating values (OBS through
  ADM), unlike ORBB Configurator's dropdown which omits C2 and I2 — see
  "Rating mapping" below.
- Callsign: smart field with live `_OBS` suffix preview for 2–3 letter
  input, a "custom callsign" toggle for verbatim entry, and a
  non-blocking warning when non-custom input isn't 2–3 letters.
- Password: masked with show/hide toggle, persisted locally encrypted
  via Windows DPAPI.
- Patch logic: strip then append (never in-place line replacement),
  append order as in the example John gave: realname, certificate,
  rating, callsign, password — plus a `server\tAUTOMATIC` line (see open
  item below). Each line is tab-separated (`LastSession\t<key>\t<value>`),
  one line per key, matching ORBB Configurator's own format:
  ```
  LastSession	realname	{name}
  LastSession	certificate	{cid}
  LastSession	rating	{rating}
  LastSession	callsign	{callsign}
  LastSession	password	{password}
  LastSession	server	AUTOMATIC
  ```
  preceded by a single blank line separating it from the file's existing
  content. Line endings should match whatever the source `.prf` already
  uses (read and preserve, rather than assuming CRLF or LF).
- Blank-field validation on apply (Hoppie excluded from this check).
- Hoppie file discovery: recursive search for `TopSkyCPDLChoppieCode.txt`,
  nearest-ancestor match per `.prf`, contents overwritten, silent skip
  if none found.
- Stack: Python + CustomTkinter + PyInstaller → single `.exe`.

### Rating mapping

Pulled from KWIQ's existing ORBB Configurator script
(`configurator.py` in `ORBB-Sectorfile`), which maps rating names to the
numeric values EuroScope's `.prf` format expects:

OBS=0, S1=1, S2=2, S3=3, C1=4, C2=5, C3=6, I1=7, I2=8, I3=9, SUP=10,
ADM=11.

ORBB Configurator's own dropdown skips C2 and I2 (coercing an existing
`5` down to `4` and an existing `8` down to `7` when loading), but this
app should offer the full set since it isn't KWIQ-specific.

## Open Item (flagged for confirmation, not blocking)

ORBB Configurator's appended block also includes
`LastSession\tserver\tAUTOMATIC`, which John didn't mention explicitly.
Default assumption for this build: **include it**, since it matches the
existing working tool and is very likely required for EuroScope to
auto-connect. If this turns out to be unwanted, it's a one-line removal.

## Hoppie File Overwrite Format

Confirmed: complete overwrite of `TopSkyCPDLChoppieCode.txt` with
exactly the entered code, nothing added (no extra trailing newline),
matching ORBB Configurator's own `f.write(cpdlc_code)` behavior.

## Repository & CI/CD

- The app gets its own new GitHub repository (not folded into
  ORBB-Sectorfile or another existing repo), with a flat, minimal
  layout — source in the repo root or a single `src/` folder, no deep
  nesting.
- A GitHub Actions workflow builds the Windows `.exe` with PyInstaller
  on every push (or on tagged releases — see open item below), and
  publishes the built `.exe` as a workflow artifact and/or a GitHub
  Release asset, so there's never a need to run PyInstaller locally to
  get a distributable build.
- Per John's standing GitHub conventions: commits/PRs/issues authored
  and committed as John Yang himself (never a Claude author/committer),
  every PR has a linked issue opened first with "Closes #N" in the body,
  and no Claude attribution anywhere in the repo (commit messages, PR/
  issue text, branch names, comments, CI workflow files included).

### Decided

- **Repo location**: John's personal GitHub account (`JYang365`),
  cloned locally to `C:\GitHub\euroscope-prf-editor`.
- **Repo name**: `EuroScope-prf-editor`.
- **Release trigger**: the build workflow runs on every push to `main`,
  producing a fresh `.exe` artifact each time.
- **Visibility**: public.

## What's Left to the Builder

- Exact on-screen layout (left to CustomTkinter conventions/builder
  judgment).
- Local storage format/filename for the encrypted "My Profile" data
  (e.g. a single JSON file next to the `.exe` with the password field
  DPAPI-encrypted).
- Exact wording of warning messages (blank field, callsign-not-suffixed).
- Packaging details — icon, versioning, installer vs. plain `.exe` —
  unless John specifies otherwise.
