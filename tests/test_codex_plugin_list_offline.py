"""`codex plugin list` without OpenAI's online catalog, which can take minutes to load (openai-curated-remote)."""
import json

import pytest

from loadout import codex, runner

PLAIN = ["codex", "plugin", "list", "--json"]
OFFLINE = [*PLAIN, "--disable", "remote_plugin"]
LISTED = runner.Result(0, json.dumps({"installed": [{"pluginId": codex.LOADOUT_PLUGIN, "version": "1.0"}]}), "")


def _lists(fake_runner):
    return [c for c in fake_runner.calls if c[:3] == PLAIN[:3]]


def test_every_listing_skips_the_online_catalog(fake_home, fake_runner):
    fake_runner.responses[tuple(OFFLINE)] = LISTED
    assert codex.installed_plugins() == {codex.LOADOUT_PLUGIN}
    assert codex.plugin_versions() == {codex.LOADOUT_PLUGIN: "1.0"}
    assert codex.no_plugin_command() is False
    assert _lists(fake_runner) == [OFFLINE] * 3


@pytest.mark.parametrize("error", ["Error: Unknown feature flag: remote_plugin",
                                   "error: unexpected argument '--disable' found"])
def test_a_codex_without_the_flag_lists_as_before(fake_home, fake_runner, error):
    fake_runner.responses[tuple(OFFLINE)] = runner.Result(1, "", error)
    fake_runner.responses[tuple(PLAIN)] = LISTED
    assert codex.installed_plugins() == {codex.LOADOUT_PLUGIN}
    assert _lists(fake_runner) == [OFFLINE, PLAIN]


def test_another_failure_is_not_tried_twice(fake_home, fake_runner):
    fake_runner.responses[tuple(PLAIN)] = runner.Result(1, "", "boom")
    assert codex.installed_plugins() is None
    assert _lists(fake_runner) == [OFFLINE]


def test_a_codex_without_plugin_command_is_still_recognised(fake_home, fake_runner):
    fake_runner.responses[tuple(PLAIN)] = runner.Result(2, "", "error: unrecognized subcommand 'plugin'")
    assert codex.no_plugin_command() is True
    assert _lists(fake_runner) == [OFFLINE]


@pytest.mark.parametrize("answer, detail", [
    (runner.Result(1, "", "boom"), "could not list Codex's plugins"),
    (runner.Result(0, json.dumps({"installed": []}), ""), "loadout plugin not installed in Codex")])
def test_check_tells_a_failed_listing_from_a_missing_plugin(fake_home, fake_runner, monkeypatch, answer, detail):
    monkeypatch.setattr(codex, "enabled", lambda: True)
    monkeypatch.setattr(codex, "unavailable", lambda: None)
    fake_runner.responses[tuple(PLAIN)] = answer
    (row,) = [r for r in codex.checks() if r.name == "Codex plugin"]
    assert not row.ok and row.detail == detail
