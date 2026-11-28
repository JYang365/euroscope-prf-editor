"""The single remembered profile. The password is encrypted with Windows DPAPI, readable only by this Windows account."""
import base64
import json
import os

PROFILE_PATH = os.path.join(os.environ.get("APPDATA", "."), "EuroScope-prf-editor", "profile.json")
DEFAULT_ROOT = os.path.join(os.environ.get("APPDATA", ""), "EuroScope")


def load_profile(path=PROFILE_PATH):
    profile = dict(realname="", cid="", password="", root=DEFAULT_ROOT)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        profile.update({k: str(data[k]) for k in ("realname", "cid", "root") if data.get(k)})
    except (OSError, ValueError, AttributeError):
        return profile
    try:
        import win32crypt
        blob = base64.b64decode(data.get("password", ""))
        if blob:
            profile["password"] = win32crypt.CryptUnprotectData(blob, None, None, None, 0)[1].decode()
    except Exception:  # other account / corrupt blob: fall back to blank, never crash on startup
        pass
    return profile


def save_profile(profile, path=PROFILE_PATH):
    import win32crypt
    blob = win32crypt.CryptProtectData(profile["password"].encode(), None, None, None, None, 0)
    data = dict(realname=profile["realname"], cid=profile["cid"], root=profile["root"],
                password=base64.b64encode(blob).decode("ascii"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
