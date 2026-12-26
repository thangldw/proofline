import json

import pytest
from proofline.cli import main
from proofline.rule_trial import try_rule

RULE = 'forbid "pymongo" in pyproject.toml'


def test_sample_is_blocked_and_nothing_is_written(tmp_path):
    (tmp_path / "pyproject.toml").write_text("dependencies = []\n")
    trial = try_rule(tmp_path, RULE, '"pymongo",')
    assert trial.valid and trial.sample_blocked is True and not trial.current_problems
    assert trial.sample_path == "pyproject.toml" and trial.files_covered == 1
    assert [p.name for p in tmp_path.iterdir()] == ["pyproject.toml"]
    assert try_rule(tmp_path, RULE, '"psycopg",').sample_blocked is False
    assert try_rule(tmp_path, RULE, '"pymongo",', "other.toml").sample_blocked is False


def test_existing_violations_are_reported(tmp_path):
    (tmp_path / "pyproject.toml").write_text('a\n"pymongo"\n')
    [problem] = try_rule(tmp_path, RULE).current_problems
    assert problem == {"problem": "violated", "path": "pyproject.toml", "line": 2}


def test_a_sample_is_not_judged_for_require_rules_or_an_unknown_path(tmp_path):
    assert try_rule(tmp_path, 'require "x" in a.txt', "x").sample_blocked is None
    assert try_rule(tmp_path, 'forbid "x" in src/**', "x").sample_blocked is None


def test_cli_reports_an_invalid_rule(tmp_path, capsys):
    with pytest.raises(SystemExit) as caught:
        main(["try-rule", "run rm -rf /", "--root", str(tmp_path), "--format", "json"])
    assert caught.value.code == 1
    assert json.loads(capsys.readouterr().out)["valid"] is False
    main(["try-rule", RULE, "--root", str(tmp_path), "--line", "pymongo"])
    assert "BLOCKED" in capsys.readouterr().out
