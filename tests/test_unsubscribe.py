"""The page tests need a running page: PAGE_URL and PAGE_REQUESTS (its requests.jsonl). See the README."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

import unsubscribe as u


@pytest.fixture(autouse=True)
def key(tmp_path, monkeypatch):
    monkeypatch.setattr(u, "KEY_FILE", tmp_path / "unsubscribe.key")
    u.make_key()


def test_round_trip():
    assert u.address(u.token(" Jane.Doe+x@Example.com ")) == "jane.doe+x@example.com"


def test_key_is_private_and_never_overwritten():
    assert u.KEY_FILE.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        u.make_key()


@pytest.mark.parametrize("bad", ["", ".", "a.b.c", "YUBi.00000000000000000000000000000000", "é.é", None, 5, "____.x"])
def test_forged_codes(bad):
    assert u.address(bad) is None


def test_signature_of_another_address():
    assert u.address(u.token("a@example.com").split(".")[0] + "." + u.sign("b@example.com")) is None


def test_collect_twice(tmp_path):
    requests, blocked = tmp_path / "r.jsonl", tmp_path / "blocked.txt"
    with pytest.raises(SystemExit, match="is not there"):
        u.collect(requests, blocked)
    assert not blocked.exists()
    requests.write_text(json.dumps({"t": u.token("jane@example.com")}) + '\nrubbish\n[]\n{"t": "x.y"}\n')
    assert u.collect(requests, blocked) == (1, 3)
    assert u.collect(requests, blocked) == (0, 3)
    assert blocked.read_text() == "jane@example.com\n"


def call(code, data=None):
    body = None if data is None else urllib.parse.urlencode(data).encode()
    try:
        with urllib.request.urlopen(f"{os.environ['PAGE_URL']}?t={urllib.parse.quote(code)}", body) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


@pytest.mark.skipif("PAGE_URL" not in os.environ, reason="no page to test")
def test_page(tmp_path):
    requests = Path(os.environ["PAGE_REQUESTS"])
    code = u.token("jane@example.com")
    status, html = call(code)
    assert status == 200 and "j••••@example.com" in html and "jane@" not in html
    assert not requests.exists()                                     # a visit changes nothing
    assert call("<script>x")[1].count("<script") == 0
    assert call("broken", {})[0] == 400 and not requests.exists()
    assert "You are unsubscribed" in call(code, {"x": ""})[1]
    assert call(code, {"List-Unsubscribe": "One-Click"}) == (200, "ok")
    assert [json.loads(line)["how"] for line in requests.read_text().splitlines()] == ["page", "mail program"]
    assert u.collect(requests, tmp_path / "blocked.txt") == (1, 0)
