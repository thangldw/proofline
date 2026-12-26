"""Read the dependencies a manifest declares and the modules a Python file imports.

`Enforce: forbid dependency NAME` and `forbid import MODULE` compare whole names found by a
parser, so `redis` does not match `ioredis`, a comment or a script. A file that does not parse
is read line by line instead, so a broken file cannot hide a violation.
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
import warnings
from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import Any

SAMPLE_MANIFESTS = (
    "pyproject.toml", "package.json", "requirements.txt", "requirements-dev.txt",
    "dev-requirements.txt", "requirements/base.txt", "Cargo.toml", "go.mod",
)  # fmt: skip
_NPM_SECTIONS = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
_CARGO_SECTIONS = ("dependencies", "dev-dependencies", "build-dependencies")
_REQUIREMENT = re.compile(
    r"\s*([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)\s*(?=$|[\[(=<>!~;@,#\\])"
)
_EGG = re.compile(r"[#&]egg=([A-Za-z0-9._-]+)")
_QUOTED = re.compile(r""""((?:[^"\\]|\\.)*)"|'([^']*)'""")
_TOML_KEY = re.compile(r"""\s*["']?([A-Za-z0-9._-]+)["']?\s*=\s*["'{\[]""")
_TOML_TABLE = re.compile(r"""\s*\[[^\]]*dependencies\.["']?([A-Za-z0-9_-]+)["']?\s*\]""")
_NPM_LINE = re.compile(
    r'\s*"(@?[^"\s]+)"\s*:\s*"((?:[\^~<>=*\dvx]|workspace:|catalog:|npm:|file:|link:|git|https?:'
    r'|latest"|next")[^"]*)'
)
_NPM_ALIAS = re.compile(r"npm:(@?[^@]+)")
_GO = re.compile(r"\s*(?:require\s+)?([^\s()]+\.[^\s()]+)\s+v\d\S*\s*(//.*)?$")
_IMPORT_LINE = re.compile(r"\s*import\s+(.+)")
_FROM_LINE = re.compile(r"\s*from\s+([A-Za-z_][\w.]*)\s+import\b\s*\(?(.*)")


def manifest_type(path: str) -> str | None:
    file = PurePosixPath(path)
    if file.name in ("pyproject.toml", "package.json", "Cargo.toml", "go.mod"):
        return file.name
    if file.suffix == ".txt" and (
        "requirements" in file.stem or file.parent.name == "requirements"
    ):
        return "requirements"
    return None


def _python(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).casefold()


def _same(manifest: str, declared: str, wanted: str) -> bool:
    if manifest in ("pyproject.toml", "requirements"):
        return _python(declared) == _python(wanted)
    if manifest == "Cargo.toml":
        return declared.replace("_", "-") == wanted.replace("_", "-")
    if manifest == "go.mod":  # a major version suffix is the same module
        return re.sub(r"/v\d+$", "", declared) == re.sub(r"/v\d+$", "", wanted)
    return declared == wanted


def _requirement(text: str) -> str | None:
    match = _REQUIREMENT.match(text)
    return match.group(1) if match else None


def _table(node: object, *keys: str) -> dict[str, Any]:
    for key in keys:
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, dict) else {}


def _strings(node: object) -> Iterator[str]:
    if isinstance(node, list):
        yield from (item for item in node if isinstance(item, str))
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)


def _pyproject_names(document: dict[str, Any]) -> set[str]:
    project, tool = _table(document, "project"), _table(document, "tool")
    lists: list[object] = [
        _table(document, "build-system").get("requires"),
        project.get("dependencies"),
        project.get("optional-dependencies"),
        document.get("dependency-groups"),
        _table(tool, "uv").get("dev-dependencies"),
        _table(tool, "pdm").get("dev-dependencies"),
    ]
    for environment in _table(tool, "hatch", "envs").values():
        if isinstance(environment, dict):
            lists += [environment.get("dependencies"), environment.get("extra-dependencies")]
    names = {name for item in lists for text in _strings(item) if (name := _requirement(text))}
    poetry = _table(tool, "poetry")
    groups = [poetry, *(g for g in _table(poetry, "group").values() if isinstance(g, dict))]
    for group in groups:
        names |= {*_table(group, "dependencies"), *_table(group, "dev-dependencies")}
    return names


def _cargo_names(document: dict[str, Any]) -> set[str]:
    owners = [document, _table(document, "workspace")]
    owners += [t for t in _table(document, "target").values() if isinstance(t, dict)]
    names: set[str] = set()
    for owner in owners:
        for section in _CARGO_SECTIONS:
            for key, value in _table(owner, section).items():
                renamed = value.get("package") if isinstance(value, dict) else None
                names |= {key} | ({renamed} if isinstance(renamed, str) else set())
    return names


def _line_names(manifest: str, line: str) -> set[str]:
    """Names one line could declare, without knowing which section it is in."""

    if manifest == "requirements":
        stripped = line.strip()
        if egg := _EGG.search(stripped):
            return {egg.group(1)}
        if stripped.startswith(("#", "-")):
            return set()
        name = _requirement(stripped)
        return {name} if name else set()
    if manifest == "package.json":
        found: set[str] = set()
        if match := _NPM_LINE.match(line):
            found.add(match.group(1))
            if alias := _NPM_ALIAS.match(match.group(2)):
                found.add(alias.group(1))
        return found
    if manifest == "go.mod":
        match = _GO.match(line)
        return {match.group(1)} if match and "indirect" not in (match.group(2) or "") else set()
    if line.lstrip().startswith("#"):
        return set()
    names = {m.group(1) for pattern in (_TOML_KEY, _TOML_TABLE) if (m := pattern.match(line))}
    if manifest == "Cargo.toml":
        return names | {m.group(1) for m in re.finditer(r'\bpackage\s*=\s*"([^"]+)"', line)}
    for double, single in _QUOTED.findall(line):
        if name := _requirement(double or single):
            names.add(name)
    return names


def dependency_line(path: str, line: str, name: str) -> bool:
    manifest = manifest_type(path)
    return manifest is not None and any(
        _same(manifest, found, name) for found in _line_names(manifest, line)
    )


def _npm_lines(text: str, name: str) -> list[int]:
    document = json.loads(text)
    if not isinstance(document, dict):
        raise ValueError("package_json_not_an_object")
    wanted: list[tuple[str, str]] = []
    for section in _NPM_SECTIONS:
        for key, value in _table(document, section).items():
            alias = _NPM_ALIAS.match(value) if isinstance(value, str) else None
            if key == name or (alias and alias.group(1) == name):
                wanted.append((key, value if isinstance(value, str) else ""))
    if not wanted:
        return []
    lines = text.splitlines()
    pairs = [
        re.compile(rf"{re.escape(json.dumps(key))}\s*:\s*{re.escape(json.dumps(value))}")
        for key, value in dict.fromkeys(wanted)
    ]
    found = [n for n, line in enumerate(lines, 1) if any(pair.search(line) for pair in pairs)]
    return found or [1]


def dependency_lines(path: str, text: str, name: str) -> list[int]:
    """Lines of a manifest that declare the dependency; empty when it does not."""

    manifest = manifest_type(path)
    if manifest is None:
        return []
    by_line = [
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if dependency_line(path, line, name)
    ]
    try:
        if manifest == "package.json":
            return _npm_lines(text.removeprefix("\ufeff"), name)
        if manifest in ("pyproject.toml", "Cargo.toml"):
            document = tomllib.loads(text)
            names = (_pyproject_names if manifest == "pyproject.toml" else _cargo_names)(document)
            if not any(_same(manifest, declared, name) for declared in names):
                return []
            return by_line or [1]
    except (ValueError, RecursionError):
        pass  # not parseable: fall back to single lines
    return by_line


def _is_module(found: str, module: str) -> bool:
    return found == module or found.startswith(module + ".")


def import_line(line: str, module: str) -> bool:
    if match := _FROM_LINE.match(line):
        names = [item.split()[0] for item in match.group(2).split(",") if item.split()]
        return any(
            _is_module(found, module)
            for found in (match.group(1), *(f"{match.group(1)}.{name}" for name in names))
        )
    if match := _IMPORT_LINE.match(line):
        items = match.group(1).split("#")[0].split(",")
        return any(_is_module(item.split()[0], module) for item in items if item.split())
    return False


def import_lines(text: str, module: str) -> list[int]:
    """Lines of a Python file that import the module or something inside it."""

    if module.rsplit(".", 1)[-1] not in text:
        return []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text.removeprefix("\ufeff"))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return [n for n, line in enumerate(text.splitlines(), 1) if import_line(line, module)]
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.lineno for a in node.names if _is_module(a.name, module)}
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            names = (node.module, *(f"{node.module}.{alias.name}" for alias in node.names))
            if any(_is_module(name, module) for name in names):
                found.add(node.lineno)
    return sorted(found)
