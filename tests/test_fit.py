import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import fit

ADV = {c: 6 for c in "abcdefghijklmnopqrstuvwxyz .W"} | {"\u2026": 6}


def test_wrap_breaks_at_spaces_and_after_an_ellipsis():
    assert fit.wrap("aaa bbb ccc", 42, ADV) == ["aaa bbb", "ccc"]
    assert fit.wrap("aaa\u2026bbb", 30, ADV) == ["aaa\u2026", "bbb"]
    assert fit.wrap("a{n}b", 42, ADV) == ["a", "b"]


def test_check_flags_each_limit():
    e = {"id": "x", "en": "aaa bbb ccc ddd"}
    assert fit.check(e, "dialogue", {"px": 42, "lines": 2}, ADV) == []
    assert fit.check(e, "dialogue", {"px": 42, "lines": 1}, ADV)
    assert fit.check({"id": "x", "en": "a" * 8}, "dialogue", {"px": 42, "lines": 3}, ADV)
    assert fit.check({"id": "x", "en": "aaa#" + "b" * 8}, "choice", {"px": 42}, ADV)
    assert fit.check({"id": "x", "en": "aaaa"}, "ending_row", {"px": 42, "bytes": 3}, ADV)


def test_every_string_has_a_measured_group():
    groups = {l.split("\t")[0] for l in fit.BOXES.read_text(encoding="utf-8").splitlines() if l[:1] not in ("", "#")}
    assert {fit.group_of(e) for e in fit.entries()} <= groups
