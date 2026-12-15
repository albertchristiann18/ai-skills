import json
import tomllib

import pytest

from merge_config import diff_paths, load, main, merge, merge_files


def test_object_deep_merge():
    assert merge({"a": {"x": 1, "y": 2}}, {"a": {"y": 3, "z": 4}, "b": 5}) == {
        "a": {"x": 1, "y": 3, "z": 4},
        "b": 5,
    }


def test_array_union_dedupes_and_keeps_order():
    assert merge([1, 2, 3], [3, 4, 1]) == [1, 2, 3, 4]
    assert merge([{"a": 1}], [{"a": 1}, {"a": 2}]) == [{"a": 1}, {"a": 2}]


def test_scalar_override():
    assert merge({"a": 1, "b": "x"}, {"a": 2}) == {"a": 2, "b": "x"}
    assert merge({"a": {"x": 1}}, {"a": "s"}) == {"a": "s"}


def test_missing_and_empty_files_skipped(tmp_path):
    (tmp_path / "a.json").write_text('{"k": 1}')
    (tmp_path / "empty.json").write_text("")
    out = merge_files([tmp_path / "nope.json", tmp_path / "a.json", tmp_path / "empty.json"])
    assert out == {"k": 1}


def test_merge_order_later_wins(tmp_path):
    (tmp_path / "live.json").write_text('{"k": 1, "keep": true}')
    (tmp_path / "tpl.json").write_text('{"k": 2}')
    (tmp_path / "local.json").write_text('{"k": 3}')
    out = tmp_path / "out.json"
    names = ("live.json", "tpl.json", "local.json")
    assert main(["m", "merge", str(out), *(str(tmp_path / n) for n in names)]) == 0
    assert json.loads(out.read_text()) == {"k": 3, "keep": True}


def test_toml_round_trip(tmp_path):
    (tmp_path / "a.toml").write_text('model = "m"\n[tui]\nitems = ["a", "b"]\n')
    (tmp_path / "b.toml").write_text('[tui]\nitems = ["b", "c"]\n')
    out = tmp_path / "out.toml"
    assert main(["m", "merge", str(out), str(tmp_path / "a.toml"), str(tmp_path / "b.toml")]) == 0
    assert load(out) == {"model": "m", "tui": {"items": ["a", "b", "c"]}}


def test_diff_reports_paths_only():
    assert diff_paths({"a": {"x": 1}}, {"a": {"x": 1}}) == []
    assert diff_paths({"a": {"x": 1}}, {"a": {"x": 2}, "b": 1}) == ["a.x", "b"]


def test_empty_inputs_diff_identical(tmp_path):
    (tmp_path / "a.json").write_text("")
    (tmp_path / "b.json").write_text("")
    assert main(["m", "diff", str(tmp_path / "a.json"), str(tmp_path / "b.json")]) == 0


def test_malformed_live_file_fails_to_parse(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(json.JSONDecodeError):
        main(["m", "diff", str(bad), str(bad)])
    badt = tmp_path / "bad.toml"
    badt.write_text("= nope")
    with pytest.raises(tomllib.TOMLDecodeError):
        main(["m", "diff", str(badt), str(badt)])


def test_args_replaced_other_arrays_unioned():
    live = {"mcp": {"args": ["-u", "/x/s.py"], "deny": ["a"]}}
    tpl = {"mcp": {"args": ["run", "python", "-u", "/x/s.py"], "deny": ["b"]}}
    assert merge(live, tpl) == {"mcp": {"args": ["run", "python", "-u", "/x/s.py"], "deny": ["a", "b"]}}
    assert diff_paths(live, merge(live, tpl)) == ["mcp.args", "mcp.deny"]


def test_array_changed_entry_keeps_old(tmp_path):
    assert merge(["old-hook"], ["new-hook"]) == ["old-hook", "new-hook"]


def test_hook_groups_keyed_by_matcher():
    live = {"hooks": {
        "PreToolUse": [{"matcher": "Bash", "hooks": [{"command": "a"}]}, {"matcher": "Bash", "hooks": [{"command": "b"}]}],
        "SessionStart": [{"hooks": [{"command": "herdr"}]}],
    }}
    tpl = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"command": "a"}, {"command": "c"}]}]}}
    assert merge(live, tpl) == {"hooks": {
        "PreToolUse": tpl["hooks"]["PreToolUse"],
        "SessionStart": live["hooks"]["SessionStart"],
    }}
