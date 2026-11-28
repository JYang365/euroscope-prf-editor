"""EuroScope .prf credential patching. No GUI or Windows imports, so it is testable anywhere."""
import os

RATINGS = ["OBS", "S1", "S2", "S3", "C1", "C2", "C3", "I1", "I2", "I3", "SUP", "ADM"]  # index = .prf value
KEYS = ("realname", "certificate", "rating", "callsign", "password", "server")


def patch_text(text, values):
    """Remove every LastSession line for KEYS, then append a fresh block after one blank line."""
    nl = "\r\n" if "\r\n" in text or not text else "\n"
    lines = text.splitlines(keepends=True)
    kept = [l for l in lines if l.rstrip("\r\n").split("\t")[:2] not in [["LastSession", k] for k in KEYS]]
    # Trim blank lines at the very end so re-applying doesn't stack them up.
    while kept and not kept[-1].strip("\r\n"):
        kept.pop()
    if kept and not kept[-1].endswith(("\r", "\n")):
        kept[-1] += nl
    block = [f"LastSession\t{k}\t{values[k] if k != 'server' else 'AUTOMATIC'}{nl}" for k in KEYS]
    return "".join(kept) + nl + "".join(block)


def _read(path):
    # surrogateescape round-trips bytes cp1252 can't decode, so unrelated content is never altered.
    with open(path, encoding="cp1252", errors="surrogateescape", newline="") as f:
        return f.read()


def _write(path, text):
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="cp1252", errors="surrogateescape", newline="") as f:
            f.write(text)
        os.replace(tmp, path)  # atomic: a crash never leaves a half-written file
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def patch_file(path, values):
    _write(path, patch_text(_read(path), values))
