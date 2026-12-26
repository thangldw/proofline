#!/usr/bin/env python3
"""Measure how often literal `forbid` rules refuse an edit that does not break them.

Replays the commits of local bare clones as edits (one file in one commit is one edit). The
product's own parser and glob decide what is refused; a parser that the product does not use
(ast, tomllib, packaging, json) decides whether the edit really adds the thing that is forbidden.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import tomllib
import warnings
from collections import defaultdict
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement
from proofline.decision_enforce import Rule, parse_rule

# Fixed before the first run: things a team could plausibly forbid in a decision record.
PYTHON = {  # distribution name -> imported module
    "pymongo": "pymongo", "redis": "redis", "requests": "requests", "httpx": "httpx",
    "aiohttp": "aiohttp", "boto3": "boto3", "celery": "celery", "django": "django",
    "flask": "flask", "fastapi": "fastapi", "sqlalchemy": "sqlalchemy",
    "psycopg2": "psycopg2", "pydantic": "pydantic", "elasticsearch": "elasticsearch",
    "pandas": "pandas", "numpy": "numpy", "openai": "openai", "langchain": "langchain",
    "click": "click", "marshmallow": "marshmallow", "gevent": "gevent", "ujson": "ujson",
    "mock": "mock", "simplejson": "simplejson",
}  # fmt: skip
NPM = (
    "express", "lodash", "moment", "axios", "redux", "mongoose", "mongodb", "redis", "jest",
    "webpack", "prisma", "typeorm", "sequelize", "graphql", "react", "vue", "tailwindcss",
    "styled-components", "zod", "uuid", "mysql", "pg", "firebase", "kafkajs",
)  # fmt: skip
HUNK = re.compile(r"^@@ -\S+ \+(\d+)")


def rules() -> list[tuple[str, str, str]]:
    """(family, forbidden name, rule text)"""

    out = []
    for name, module in PYTHON.items():
        for glob in ("**/pyproject.toml", "**/requirements*.txt"):
            out.append(("python dependency", name, f'forbid "{name}" in {glob}'))
            out.append(("python dependency (name rule)", name, f"forbid dependency {name}"))
        out.append(("python import", module, f'forbid "import {module}" in **/*.py'))
        out.append(("python import and from", module, f'forbid "import {module}" in **/*.py'))
        out.append(("python import and from", module, f'forbid "from {module}" in **/*.py'))
        out.append(("python import (name rule)", module, f"forbid import {module}"))
        out.append(("python bare word", module, f'forbid "{module}" in **/*.py'))
    for name in NPM:
        out.append(("npm dependency", name, f'forbid "{name}" in **/package.json'))
        out.append(("npm dependency (name rule)", name, f"forbid dependency {name}"))
    return list(dict.fromkeys(out))


def edits(repo: Path) -> Iterator[tuple[str, str, list[tuple[int, str]]]]:
    command = ["git", "-C", str(repo), "-c", "core.quotepath=off", "log", "-p", "-U0",
               "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
               "--min-parents=1", "--max-parents=1", "--format=%x00%H", "--",
               "*.py", "*pyproject.toml", "*requirements*.txt", "*package.json"]  # fmt: skip
    process = subprocess.Popen(command, stdout=subprocess.PIPE)
    assert process.stdout is not None
    commit = path = ""
    number, header, added = 0, True, []
    for raw in process.stdout:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith(("\0", "diff --git ")):
            if added:
                yield commit, path, added
            added, header, path = [], True, ""
            if line[0] == "\0":
                commit = line[1:]
        elif header and line.startswith("+++ "):
            path = line[6:].rstrip("\t")
        elif match := HUNK.match(line):
            number, header = int(match.group(1)), False
        elif not header and line.startswith("+"):
            added.append((number, line[1:]))
            number += 1
    if added:
        yield commit, path, added
    if process.wait():
        raise RuntimeError(f"git log failed for {repo.name}")


def normal(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).casefold()


def requirement(text: str) -> str | None:
    try:
        return normal(Requirement(text.split(" #")[0].split(" --hash")[0].strip(" \\")).name)
    except InvalidRequirement:
        return None


def toml_dependencies(text: str) -> set[str]:
    document = tomllib.loads(text)
    names: set[str] = set()

    def walk(node: object, inside: bool) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                here = key == "requires" or "dependencies" in key or key == "dependency-groups"
                if inside and not isinstance(value, list):
                    names.add(normal(key))
                walk(value, inside or here)
        elif isinstance(node, list) and inside:
            names.update(n for item in node if isinstance(item, str) and (n := requirement(item)))

    walk(document, False)
    return names


def true_additions(path: str, text: str, added: list[tuple[int, str]]) -> set[str]:
    """Names of dependencies or modules that the added lines really introduce."""

    if path.endswith(".py"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
        lines, found = {number for number, _ in added}, set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found |= {a.name.split(".")[0] for a in node.names if a.lineno in lines}
            elif isinstance(node, ast.ImportFrom) and not node.level and node.lineno in lines:
                found.add((node.module or "").split(".")[0])
        return found
    if path.endswith(".txt"):
        return {name for _, line in added if (name := requirement(line))}
    if path.endswith(".toml"):
        declared = toml_dependencies(text)
        seen = set()
        for _, line in added:
            for double, single in re.findall(r"""\"([^"]*)\"|'([^']*)'""", line):
                seen.add(requirement((double or single).replace("\\", "")))
            if match := re.match(r"""\s*["']?([\w.-]+)["']?\s*=""", line):
                seen.add(normal(match.group(1)))
        return {name for name in seen if name} & declared
    document = json.loads(text)
    declared = {
        name
        for section, value in document.items()
        if section.lower().endswith("dependencies") and isinstance(value, dict)
        for name in value
    }
    keys = {m.group(1) for _, line in added if (m := re.match(r'\s*"([^"]+)"\s*:\s*"', line))}
    return keys & declared


def applies(family: str, rule: Rule, path: str) -> bool:
    if family.startswith("npm") != path.endswith(".json"):
        return False
    return rule.covers(path)


def measure(repo: Path) -> dict[str, object]:
    grouped: dict[tuple[str, str, str], list[Rule]] = defaultdict(list)
    for family, name, text in rules():
        rule = parse_rule(text)
        assert rule is not None
        grouped[family, name, rule.glob].append(rule)
    compiled = [(family, name, group) for (family, name, _), group in grouped.items()]
    batch = subprocess.Popen(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    )  # fmt: skip
    assert batch.stdin is not None and batch.stdout is not None
    results = []
    total: dict[str, int] = defaultdict(int)
    unparsed = 0
    for commit, path, added in edits(repo):
        active = [item for item in compiled if applies(item[0], item[2][0], path)]
        for family in {item[0] for item in active}:
            total[family] += 1
        joined = "\n".join(line for _, line in added).casefold()
        active = [item for item in active if normal(item[1]) in joined.replace("_", "-")]
        if not active:
            continue
        batch.stdin.write(f"{commit}:{path}\n".encode())
        batch.stdin.flush()
        header = batch.stdout.readline().split()
        if header[-1] == b"missing":
            raise RuntimeError(f"missing blob in {repo.name}")
        text = batch.stdout.read(int(header[-1]) + 1)[:-1].decode("utf-8", "replace")
        try:
            real = true_additions(path, text, added)
        except (SyntaxError, ValueError, RecursionError, AttributeError):
            unparsed += 1
            continue
        for family, name, group in active:
            broken = {n for rule in group for n in rule.forbidden_lines(path, text)}
            hits = [line for number, line in added if number in broken]
            breaks = name in real
            if hits or breaks:
                results.append(
                    (family, name, bool(hits), breaks, path, (hits or [""])[0].strip()[:160])
                )
    batch.stdin.close()
    batch.wait()
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True)
    return {
        "repo": repo.name.removesuffix(".git"), "commit": head.strip(), "edits": dict(total),
        "unparsed": unparsed, "results": results,
    }  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clones", type=Path, help="directory of bare clones")
    parser.add_argument("--details", type=Path, help="write every refused or missed edit here")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        measured = list(pool.map(measure, sorted(args.clones.glob("*.git"))))
    families: dict[str, dict[str, int]] = {}
    for item in measured:
        for family, count in item["edits"].items():  # type: ignore[attr-defined]
            families.setdefault(
                family, {"edits": 0, "refused": 0, "wrongly_refused": 0, "missed": 0,
                         "distinct_refused": 0, "distinct_wrongly_refused": 0}
            )["edits"] += count  # fmt: skip
        distinct = set()  # a line repeated with another version number counts once per repository
        for family, name, hit, breaks, _, line in item["results"]:  # type: ignore[attr-defined]
            row = families[family]
            key = (family, name, breaks, re.sub(r"\d+", "0", line))
            if hit and key not in distinct:
                distinct.add(key)
                row["distinct_refused"] += 1
                row["distinct_wrongly_refused"] += not breaks
            row["refused"] += hit
            row["wrongly_refused"] += hit and not breaks
            row["missed"] += breaks and not hit
    if args.details:
        args.details.write_text(json.dumps(measured, indent=1), encoding="utf-8")
    print(json.dumps({
        "schema": "proofline-rule-precision-v1",
        "repositories": [
            {key: item[key] for key in ("repo", "commit", "unparsed")} for item in measured
        ],
        "families": families,
    }, indent=2))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
