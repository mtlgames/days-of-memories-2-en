"""The batch tool's adapter: what translators see, what check rejects, repeated lines."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


def line(jp, box="dialogue", key="4/T:0x10"):
    return {"id": key, "addr": "0x10", "ptrs": [], "box": box, "max": 255, "jp": jp, "en": ""}


def test_body_hides_plate_codes_and_stripped_quotes():
    assert batches.body(line("{t14}{t12}{giv}{r}{t13}『え？』{eol}{n}")) == "え？"
    assert batches.body(line("{t14}{t12}{giv}{r}{t13}（え？）{eol}{n}")) == "（え？）"
    assert batches.body(line("ダッ{eol}{n}")) == "ダッ"


def test_tidy_and_automatic():
    assert batches.tidy("Um... \u201cwell\u201d -- fine......") == 'Um… "well" — fine…'
    assert batches.automatic(line("{t14}{t12}{giv}{r}{t13}『……？』{eol}{n}")) == "…?"
    assert batches.automatic(line("え？{eol}{n}")) is None


def test_problems():
    said = line("{t14}{t12}{giv}{r}{t13}『{fam}さん、行こう』{eol}{n}")
    assert batches.problems(said, "Let's go.", []) == []  # a name may turn into "you"
    assert batches.problems(said, '"Let\'s go."', [])  # the game strips the outer quotes
    assert batches.problems(said, "{giv}, go.", []) == []  # her plate has {giv}
    assert batches.problems(line("行こう{eol}{n}"), "{giv}, go.", [])  # invented name
    assert batches.problems(said, "word " * 40, [])  # four rows
    assert batches.problems(said, "word " * 20 + "{page}" + "word " * 20, []) == []
    assert batches.problems(said, "行こう", [])
    assert batches.problems(line("はい#いいえ", "choice"), "Yes", [])
    assert batches.problems(line("はい#いいえ", "choice"), "Yes#No", []) == []


def test_name_only_line_needs_english():
    assert batches.needs_english(line("カレン{r}「{giv}」{eol}{n}"))
    assert batches.needs_english(line("PLLL{eol}{n}"))
    assert not batches.needs_english(line("{n}"))


def test_repeated_long_lines_share_a_key_within_a_scenario():
    a, b = line("とても長い同じ台詞です{eol}{n}"), line("とても長い同じ台詞です{eol}{n}", key="4/U:0x20")
    c = line("とても長い同じ台詞です{eol}{n}", key="5/U:0x20")
    assert batches.twin(a) == batches.twin(b) != batches.twin(c)
    assert batches.twin(line("え？{eol}{n}")) is None
