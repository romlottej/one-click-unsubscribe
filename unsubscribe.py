#!/usr/bin/env python3
"""The private half of the unsubscribe page: makes the links and checks the answers. Runs where your mailing list is.

    python3 unsubscribe.py key                                  make the secret key (once)
    python3 unsubscribe.py link jane@example.com                the link and the two mail headers for one address
    python3 unsubscribe.py collect requests.jsonl blocked.txt   add the checked requests to the list of blocked addresses

Set UNSUBSCRIBE_URL to the address of your page. The key is in unsubscribe.key next to this file (or UNSUBSCRIBE_KEY_FILE).
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
from pathlib import Path

URL = os.environ.get("UNSUBSCRIBE_URL", "https://example.com/unsubscribe.php")
KEY_FILE = Path(os.environ.get("UNSUBSCRIBE_KEY_FILE", Path(__file__).resolve().parent / "unsubscribe.key"))


def make_key() -> None:
    with os.fdopen(os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:   # never overwrites
        f.write(secrets.token_hex(32))


def sign(email: str) -> str:
    key = KEY_FILE.read_text().strip()
    if len(key) < 32:
        raise SystemExit(f"{KEY_FILE} is empty or too short")
    return hmac.new(key.encode(), email.encode(), hashlib.sha256).hexdigest()[:32]


def token(email: str) -> str:
    email = email.strip().lower()
    return base64.urlsafe_b64encode(email.encode()).decode().rstrip("=") + "." + sign(email)


def link(email: str) -> str:
    return f"{URL}?t={token(email)}"


def headers(email: str) -> dict[str, str]:
    """Add these to the message, and mail programs show their own unsubscribe button (RFC 8058)."""
    return {"List-Unsubscribe": f"<{link(email)}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def address(code: str) -> str | None:
    """The address in a code, or None if the code was not made with our key."""
    try:
        data, signature = code.split(".")
        email = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode()
        return email if hmac.compare_digest(signature, sign(email)) else None
    except (ValueError, AttributeError, TypeError):
        return None


def collect(requests: Path, blocked: Path) -> tuple[int, int]:
    """Returns (new, invalid). Running it again on the same file changes nothing."""
    if not requests.exists():
        raise SystemExit(f"{requests} is not there, so nobody was added. Did the download work? "
                         "(Before the first person unsubscribes, there is no such file on the server.)")
    have = set(blocked.read_text(encoding="utf-8").split()) if blocked.exists() else set()
    new, invalid = [], 0
    for line in requests.read_text(encoding="utf-8").splitlines():
        try:
            email = address(json.loads(line)["t"])
        except (ValueError, KeyError, TypeError):
            email = None
        if email is None:
            invalid += 1
        elif email not in have:
            have.add(email)
            new.append(email)
    with blocked.open("a", encoding="utf-8") as f:
        f.writelines(e + "\n" for e in new)
    return len(new), invalid


def main(args: list[str]) -> None:
    match args:
        case ["key"]:
            try:
                make_key()
            except FileExistsError:
                raise SystemExit(f"{KEY_FILE} exists already. A new key would break every link you have sent.")
            print(f"key saved in {KEY_FILE}")
        case ["link", email]:
            print(link(email))
            for name, value in headers(email).items():
                print(f"{name}: {value}")
        case ["collect", requests, blocked]:
            new, invalid = collect(Path(requests), Path(blocked))
            print(f"{new} new, {invalid} invalid")
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
