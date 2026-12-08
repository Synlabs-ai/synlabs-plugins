#!/usr/bin/env python3
"""
Собрать ZIP плагина для OpenAI (каталог ChatGPT и Codex) из папки пакета: plugin.json, mcp.json, skills/, assets/,
LICENSE, README.md. Файлы Claude (.claude-plugin/, .mcp.json) в ZIP не идут: Anthropic берёт пакет из репозитория GitHub.

  python3 plugins/build.py meetflow        → plugins/dist/meetflow-openai-<version>.zip

Перед сборкой — проверки, без которых портал откажет: манифест и mcp.json по схемам Agent Plugins 1.0.0 (если
установлен jsonschema), длины полей листинга, ровно 5 положительных и 3 отрицательных сценария, четыре https-ссылки,
иконки квадратные от 48 до 4096 px, нет хуков, .app.json, учётных данных и заголовков сервера.
"""
from __future__ import annotations

import json
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INCLUDE = ("plugin.json", "mcp.json", "skills", "assets", "LICENSE", "README.md")


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path.name}: not a PNG")
    return struct.unpack(">II", head[16:24])


def check(root: Path) -> list[str]:
    problems: list[str] = []
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    mcp = json.loads((root / "mcp.json").read_text(encoding="utf-8"))
    try:
        import jsonschema
        for doc, name in ((manifest, "plugin"), (mcp, "mcp")):
            schema = json.loads((HERE / "schemas" / f"agent-plugins-1.0.0-{name}.schema.json").read_text())
            for err in jsonschema.Draft202012Validator(schema).iter_errors(doc):
                problems.append(f"{name}.json: {err.message}")
    except ImportError:
        print("jsonschema не установлен — проверка по схеме пропущена", file=sys.stderr)
    oa = manifest.get("extensions", {}).get("com.openai", {})
    ui = oa.get("interface", {})
    limits = {"displayName": 30, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
    for key, limit in limits.items():
        if not ui.get(key) or len(ui[key]) > limit:
            problems.append(f"interface.{key}: required, at most {limit} characters")
    for key in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        if not str(ui.get(key, "")).startswith("https://"):
            problems.append(f"interface.{key}: HTTPS URL required for MCP review")
    prompts = ui.get("defaultPrompt", [])
    if len(prompts) > 3 or any(len(p) > 128 for p in prompts):
        problems.append("interface.defaultPrompt: up to 3 prompts, 128 characters each")
    cases = oa.get("review", {}).get("test_cases", {})
    if len(cases.get("positive", [])) != 5 or len(cases.get("negative", [])) != 3:
        problems.append("review.test_cases: exactly 5 positive and 3 negative")
    for case in cases.get("positive", []):
        if not (case.get("prompt") and case.get("tools_triggered") and case.get("expected_behavior")):
            problems.append(f"positive case without prompt, tools_triggered or expected_behavior: {case.get('description')}")
    for key in ("logo", "composerIcon"):
        icon = root / str(ui.get(key, "")).removeprefix("./")
        if not icon.is_file():
            problems.append(f"interface.{key}: file missing")
            continue
        w, h = png_size(icon)
        if w != h or not 48 <= w <= 4096 or icon.stat().st_size > 5 * 1024 * 1024:
            problems.append(f"{icon.name}: square, 48–4096 px, at most 5 MiB")
    servers = mcp.get("mcpServers", {})
    if len(servers) != 1:
        problems.append("mcp.json: exactly one MCP server for plugin-level review cases")
    for name, server in servers.items():
        if not str(server.get("url", "")).startswith("https://") or server.get("headers"):
            problems.append(f"mcp.json {name}: HTTPS URL, no headers")
    for banned in ("hooks", "apps"):
        if banned in oa:
            problems.append(f"extensions.com.openai.{banned}: not allowed in the public directory")
    if (root / ".app.json").exists() or (root / "hooks").exists():
        problems.append(".app.json or hooks/: not allowed in the public directory")
    text = json.dumps(manifest)
    for banned in ("test_credentials", "reviewer_instructions", "clientSecret"):
        if banned in text:
            problems.append(f"{banned}: credentials do not go into the package")
    return problems


def build(name: str) -> Path:
    root = HERE / name
    problems = check(root)
    if problems:
        raise SystemExit("Пакет не готов:\n- " + "\n- ".join(problems))
    version = json.loads((root / "plugin.json").read_text())["version"]
    out = HERE / "dist" / f"{name}-openai-{version}.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in INCLUDE:
            path = root / item
            files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
            for f in files:
                z.write(f, f.relative_to(root).as_posix())
    return out


if __name__ == "__main__":
    for plugin in sys.argv[1:] or ["meetflow"]:
        print(build(plugin))
