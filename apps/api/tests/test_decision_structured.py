import json

import pytest
from proofline.agent_hook import pre_tool_use
from proofline.decision_enforce import evaluate_rule, parse_rule
from proofline.decision_structured import dependency_lines, import_lines, manifest_type
from proofline.ingestion import ingest_source
from proofline.models import Decision
from proofline.rule_trial import try_rule
from proofline.schemas import SourceCreate
from sqlalchemy import select

PACKAGE = json.dumps(
    {
        "name": "redis",
        "scripts": {"jest": "jest"},
        "dependencies": {"ioredis": "^5", "@nestjs/platform-express": "^11", "db": "npm:pg@8"},
        "devDependencies": {"left-pad": "workspace:*"},
        "overrides": {"uuid": "11.1.1"},
    },
    indent=2,
)
PYPROJECT = """\
[build-system]
requires = ["hatchling"]
[project]
name = "redis"
keywords = ["celery"]
dependencies = [
  "types-redis",  # not redis
  "Flask_Login[x]>=1; python_version < '3.12'",
]
optional-dependencies.mongo = ["pymongo>=4"]
[dependency-groups]
dev = ["pytest", {include-group = "docs"}]
[tool.poetry.group.ci.dependencies]
ruff = "^1"
[tool.pytest.ini_options]
filterwarnings = ["ignore::DeprecationWarning:gevent"]
"""


def test_parse_name_rules():
    rule = parse_rule("forbid dependency @scope/pkg")
    assert (rule.kind, rule.pattern, rule.glob) == ("forbid_dependency", "@scope/pkg", "**/*")
    rule = parse_rule("Forbid import django.contrib.gis in src/**/*.py")
    assert (rule.kind, rule.pattern) == ("forbid_import", "django.contrib.gis")
    for text in ("dependency x in apps/*/package.json", "dependency x in **/*.toml",
                 "dependency x in requirements/base.txt", "import x in src/**"):  # fmt: skip
        assert parse_rule(f"forbid {text}"), text
    for text in ("dependency", "import a-b", "import x in src/**/*.ts", "dependency x in setup.py",
                 "dependency x in ../package.json", "dependency x in *.lock", "import x y",
                 "dependency x; rm -rf /"):  # fmt: skip
        assert parse_rule(f"forbid {text}") is None, text


@pytest.mark.parametrize(
    ("path", "text", "declared", "absent"),
    [
        ("a/package.json", PACKAGE, ["ioredis", "pg", "db", "left-pad"],
         ["redis", "jest", "express", "uuid"]),
        ("pyproject.toml", PYPROJECT, ["flask-login", "PyMongo", "ruff", "hatchling", "pytest"],
         ["redis", "celery", "gevent", "flask", "include-group"]),
        ("requirements-dev.txt",
         "-r base.txt\n# redis\nfakeredis==2\nzope.interface\nHTTPX[http2]>=1 # x\n"
         "-e git+https://h/r#egg=mine\nurl @ https://h/redis.whl\n",
         ["fakeredis", "zope-interface", "httpx", "mine", "url"], ["redis", "base", "base.txt"]),
        ("Cargo.toml",
         '[package]\nname = "openssl"\n[dependencies]\nserde_json = "1"\n'
         'tls = { package = "native-tls", version = "1" }\n[target.x.dev-dependencies.rand]\n'
         'version = "1"\n',
         ["serde-json", "native-tls", "rand"], ["openssl", "serde", "version"]),
        ("go.mod",
         "module example.com/me\nrequire (\n\tgithub.com/a/b/v2 v2.1.0\n"
         "\tgithub.com/c/d v1.0.0 // indirect\n)\n",
         ["github.com/a/b"], ["github.com/c/d", "github.com/a", "example.com/me"]),
    ],
)  # fmt: skip
def test_manifests_are_read_by_whole_name(path, text, declared, absent):
    for name in declared:
        [number] = dependency_lines(path, text, name)
        assert text.splitlines()[number - 1], name
    for name in absent:
        assert dependency_lines(path, text, name) == [], name


def test_a_broken_manifest_is_read_line_by_line():
    assert dependency_lines("package.json", '{\n"redis": "^4",\n', "redis") == [2]
    assert dependency_lines("pyproject.toml", '[\n  "redis>=4",\n', "redis") == [2]
    assert dependency_lines("package.json", '{\n"ioredis": "^4",\n', "redis") == []


def test_imports_are_read_by_whole_module():
    text = (
        '"""import requests"""\n'
        "import os, requests.adapters\n"
        "from requests import (\n    get,\n)\n"
        "import requests_mock\nfrom . import requests\nfrom .requests import x\n"
        "if x:\n    import requests as r\nfrom django.contrib import gis\n"
    )
    assert import_lines(text, "requests") == [2, 3, 10]
    assert import_lines(text, "django.contrib.gis") == [11]
    assert import_lines(text, "django.contrib.admin") == []
    assert import_lines("def (\nfrom requests import get\nimport requestsx\n", "requests") == [2]


def test_files_are_found_outside_skipped_directories(tmp_path):
    for folder in ("node_modules/x", "apps/web"):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / "package.json").write_text('{"dependencies": {"redis": "1"}}')
    (tmp_path / "notes.txt").write_text("redis\n")
    rule = parse_rule("forbid dependency redis")
    assert evaluate_rule(tmp_path, rule) == [("violated", "apps/web/package.json", 1)]
    assert not rule.covers("node_modules/x/package.json") and not rule.covers("package-lock.json")
    assert manifest_type("requirements/base.txt") and not manifest_type("docs/base.txt")


def test_try_rule_judges_a_sample_line(tmp_path):
    def blocked(rule, line, path=None):
        return try_rule(tmp_path, rule, line, path).sample_blocked

    assert blocked("forbid dependency redis", '"redis": "^4"') is True
    assert blocked("forbid dependency redis", '"redis>=4",') is True
    assert blocked("forbid dependency redis", '"ioredis": "^4"') is False
    assert blocked("forbid dependency redis", '"redis": "^4"', "tsconfig.json") is False
    assert blocked("forbid import requests", "from requests import get") is True
    assert blocked("forbid import requests", "import requests_mock") is False


@pytest.fixture
def denied(session, tmp_path):
    source, _ = ingest_source(session, SourceCreate(title="a", uri="file:///a.md", content=(
        "Decision: No Redis, no requests.\nEnforce: forbid dependency redis\n"
        "Enforce: forbid import requests\n")))  # fmt: skip
    decision = session.scalar(
        select(Decision).where(Decision.source_version_id == source.current_version_id)
    )
    decision.status = "accepted"
    session.commit()

    def run(tool, **tool_input):
        if "file_path" in tool_input:
            tool_input["file_path"] = str(tmp_path / tool_input["file_path"])
        event = {"tool_name": tool, "cwd": str(tmp_path), "tool_input": tool_input}
        result = pre_tool_use(session, event, tmp_path)
        return "permissionDecision" in (result or {}).get("hookSpecificOutput", {})

    return run


def test_hook_judges_the_file_the_edit_would_leave(denied, tmp_path):
    (tmp_path / "package.json").write_text(
        '{\n  "keywords": [\n  ],\n  "dependencies": {\n    "a": "1"\n  }\n}\n'
    )

    def edit(old, new):
        return denied("Edit", file_path="package.json", old_string=old, new_string=new)

    assert edit('"a": "1"', '"a": "1",\n    "redis": "^4"')
    assert not edit('"a": "1"', '"a": "1",\n    "ioredis": "^4"')
    assert not edit('"keywords": [', '"keywords": [\n    "redis"')
    assert not edit('  "dependencies"', '  "scripts": {\n "redis": "2"\n },\n  "dependencies"')
    # The edit does not fit the file, so the line alone is judged.
    assert edit("missing", '"redis": "^4"')
    assert denied("Write", file_path="b/requirements.txt", content="redis\n")
    assert denied(
        "MultiEdit",
        file_path="package.json",
        edits=[{"old_string": '"1"', "new_string": '"2"'},
               {"old_string": '"a": "2"', "new_string": '"redis": "2"'}],
    )  # fmt: skip


def test_hook_does_not_refuse_an_edit_that_adds_nothing_new(denied, tmp_path):
    (tmp_path / "package.json").write_text('{"dependencies": {\n"redis": "1"\n}}\n')
    assert not denied("Edit", file_path="package.json", old_string='"redis": "1"',
                      new_string='"redis": "1",\n"b": "1"')  # fmt: skip


def test_hook_applies_a_codex_patch(denied, tmp_path):
    (tmp_path / "a.py").write_text('"""\ntext\n"""\nx = 1\n')
    head = "*** Begin Patch\n*** Update File: a.py\n"

    def patch(body):
        return denied("apply_patch", command=body + "*** End Patch\n")

    assert patch(head + "@@\n x = 1\n+import requests\n")
    assert not patch(head + "@@\n text\n+import requests\n")  # inside the docstring
    assert patch(head + "*** Move to: b.py\n@@\n x = 1\n+from requests import get\n")
    assert patch("*** Begin Patch\n*** Add File: c.py\n+import requests\n")
