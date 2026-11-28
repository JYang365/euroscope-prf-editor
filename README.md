# EuroScope .prf Credential Editor

A small Windows tool for VATSIM controllers. It scans your EuroScope folder for `.prf` profiles and writes one set of login details into every profile you select, in one click.

## What it changes

In each selected `.prf`, it removes any existing `LastSession` lines for `realname`, `certificate`, `rating`, `callsign`, `password` and `server`, then appends a fresh block at the end. Nothing else in the file is touched, and the file's line endings are kept.

- **Initials:** typing 2–3 letters (e.g. `JY`) gives an observer callsign `JY_OBS`. Staff can tick *Custom callsign* to use exactly what they type.
- **Hoppie / ACARS code (optional):** written to the nearest `TopSkyCPDLChoppieCode.txt` above each selected profile. Leave it blank to leave those files alone.

## Your saved details

Real name, CID, password and folder are remembered in `%APPDATA%\EuroScope-prf-editor\profile.json`. The password is encrypted with Windows DPAPI, so only your Windows account can read it.

## Download

Download `EuroScope-prf-editor.exe` from the [latest release](../../releases/latest). A new release is published automatically on every push to `main`.

## Run from source

```bash
pip install -r requirements.txt
python app.py
```

Tests: `python -m unittest`
