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


HOPPIE_NAME = "TopSkyCPDLChoppieCode.txt"
CREDENTIAL_KEYS = KEYS[:5]  # server is always AUTOMATIC, not user-entered


def find_prfs(root):
    found = [os.path.join(d, f) for d, _, files in os.walk(root) for f in files if f.lower().endswith(".prf")]
    return sorted(found, key=lambda p: os.path.relpath(p, root).lower())


def find_hoppie(prf_path, root):
    """Nearest HOPPIE_NAME walking up from the .prf's folder to root (inclusive)."""
    stop = os.path.normcase(os.path.abspath(root))
    d = os.path.abspath(os.path.dirname(prf_path))
    while True:
        candidate = os.path.join(d, HOPPIE_NAME)
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(d)
        if os.path.normcase(d) == stop or parent == d:
            return None
        d = parent


def obs_callsign(text, custom):
    """Return (callsign, warn). 2-3 letters get _OBS appended; warn when non-custom input isn't 2-3 letters."""
    text = text.strip()
    if custom:
        return text, False
    if 2 <= len(text) <= 3 and text.isascii() and text.isalpha():
        return text.upper() + "_OBS", False
    return text, True


def validate(values):
    """Return (blank keys, keys containing tab/newline, which would break the .prf's line format)."""
    blank = [k for k in CREDENTIAL_KEYS if not values.get(k, "").strip()]
    bad = [k for k in CREDENTIAL_KEYS if any(c in values.get(k, "") for c in "\t\r\n")]
    return blank, bad


def apply(prf_paths, root, values, hoppie_code):
    """Patch every path, then write the Hoppie code to each distinct nearest Hoppie file. Returns [(path, error)]."""
    errors = []
    for path in prf_paths:
        try:
            patch_file(path, values)
        except (OSError, UnicodeError) as e:
            errors.append((path, str(e)))
    code = hoppie_code.strip()
    if code:
        for hop in dict.fromkeys(filter(None, (find_hoppie(p, root) for p in prf_paths))):
            try:
                with open(hop, "w", encoding="cp1252", newline="") as f:
                    f.write(code)
            except (OSError, UnicodeError) as e:
                errors.append((hop, str(e)))
    return errors
