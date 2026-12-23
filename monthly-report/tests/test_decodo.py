"""The one thing in the run that spends money, with the spending stubbed out.

Not a seam in the spec: it is here because this module is the only place a Monthly Run
reaches outside the process, and a mistake in its argument list is a mistake nobody
notices until Decodo has been paid for the wrong thing.
"""

import subprocess

import pytest

from ranking import decodo
from tests.conftest import RECORDED_SCREENSHOT


def fake_cli(monkeypatch, returncode=0, stderr="", writes=None, on_run=None):
    """Stand in for the decodo CLI, recording the command it was asked to run."""
    asked = []
    monkeypatch.setattr(decodo.shutil, "which", lambda name: f"/usr/bin/{name}")

    def run(command, **kwargs):
        asked.append((command, kwargs))
        if on_run:
            on_run(command)
        if writes is not None:
            out_path = command[command.index("-o") + 1]
            open(out_path, "wb").write(writes)
        return subprocess.CompletedProcess(command, returncode, "", stderr)

    monkeypatch.setattr(decodo.subprocess, "run", run)
    return asked


def test_one_request_per_keyword_asks_for_a_screenshot_from_the_campuss_city(
    tmp_path, monkeypatch
):
    """One paid request for the picture: `--parse` is the Keyword Check's own request."""
    asked = fake_cli(monkeypatch, writes=RECORDED_SCREENSHOT.read_bytes())

    saved = decodo.screenshot("kairos school fee", "Hyderabad,Telangana,India", tmp_path)

    assert len(asked) == 1, "one keyword is one request"
    command, _ = asked[0]
    assert command[1:3] == ["google-search", "kairos school fee"]
    assert "--headless" in command and command[command.index("--headless") + 1] == "png"
    assert "--parse" not in command
    assert command[command.index("--device-type") + 1] == "desktop"
    assert command[command.index("--geo") + 1] == "Hyderabad,Telangana,India"
    assert command[command.index("--locale") + 1] == "en-IN"
    assert saved.read_bytes().startswith(decodo.PNG_MAGIC)


def test_the_screenshot_is_saved_under_the_folder_it_was_given(tmp_path, monkeypatch):
    """Saved to disk during the run, never linked to."""
    fake_cli(monkeypatch, writes=RECORDED_SCREENSHOT.read_bytes())

    saved = decodo.screenshot("a b c", "Hyderabad,Telangana,India", tmp_path / "shots")

    assert saved.parent == tmp_path / "shots"
    assert saved.name == "a-b-c.png", "the file is named after the keyword"


def test_a_refusal_at_decodo_says_which_keyword_and_why(tmp_path, monkeypatch):
    fake_cli(monkeypatch, returncode=1, stderr="402 payment required\nmore detail")

    with pytest.raises(decodo.DecodoProblem) as refused:
        decodo.screenshot("kairos school fee", "Hyderabad,Telangana,India", tmp_path)

    assert "kairos school fee" in str(refused.value)
    assert "402 payment required" in str(refused.value)


def test_something_that_is_not_a_png_is_refused_rather_than_put_on_a_slide(
    tmp_path, monkeypatch
):
    """An error page saved as a .png would otherwise reach a deck looking like a crop."""
    fake_cli(monkeypatch, writes=b'{"error": "no credit"}')

    with pytest.raises(decodo.DecodoProblem) as refused:
        decodo.screenshot("kairos school fee", "Hyderabad,Telangana,India", tmp_path)

    assert "not a PNG" in str(refused.value)


def test_no_decodo_on_path_is_said_plainly(tmp_path, monkeypatch):
    monkeypatch.setattr(decodo.shutil, "which", lambda name: None)

    with pytest.raises(decodo.DecodoProblem) as refused:
        decodo.screenshot("kairos school fee", "Hyderabad,Telangana,India", tmp_path)

    assert "not on PATH" in str(refused.value)


def test_nothing_here_holds_a_credential(monkeypatch):
    """The CLI reads DECODO_AUTH_TOKEN itself, so the token never passes through here."""
    source = (decodo.__file__ and open(decodo.__file__, encoding="utf-8").read())

    assert "DECODO_AUTH_TOKEN" not in source.replace("`DECODO_AUTH_TOKEN`", "")


def test_a_parsed_search_asks_for_data_not_a_picture(monkeypatch):
    """The Keyword Check's one request per keyword: `--parse`, rendered as HTML so
    Google's AI Overview is in it, and no picture."""
    payload = b'{"results": {"results": {"organic": [{"pos": 1, "url": "u"}]}}}'
    asked = fake_cli(monkeypatch, writes=payload)

    got = decodo.parsed("kairos school fee", "Hyderabad,Telangana,India")

    assert got == {"organic": [{"pos": 1, "url": "u"}]}
    command, _ = asked[0]
    assert len(asked) == 1
    assert command[1:3] == ["google-search", "kairos school fee"]
    assert "--parse" in command
    assert command[command.index("--headless") + 1] == "html"
    assert command[command.index("--geo") + 1] == "Hyderabad,Telangana,India"
    assert command[command.index("--locale") + 1] == "en-IN"


def test_a_parsed_search_that_is_not_parsed_results_is_a_problem(monkeypatch):
    fake_cli(monkeypatch, writes=b'{"errors": ["limited"]}')

    with pytest.raises(decodo.DecodoProblem, match="no parsed results"):
        decodo.parsed("kairos school fee", "Hyderabad,Telangana,India")


def test_a_refused_parsed_search_is_a_problem(monkeypatch):
    fake_cli(monkeypatch, returncode=1, stderr="Requests temporarily limited\n")

    with pytest.raises(decodo.DecodoProblem, match="temporarily limited"):
        decodo.parsed("kairos school fee", "Hyderabad,Telangana,India")
