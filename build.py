#!/usr/bin/env python3
"""
Собрать ZIP плагина для OpenAI (каталог ChatGPT и Codex) из папки пакета, проверить его или разобрать уже загруженный.

  python3 plugins/build.py meetflow             → plugins/dist/meetflow-openai-<version>.zip и .sha256 рядом
                                                (без имени — все пакеты: meetflow, callinsight)
  python3 plugins/build.py --check meetflow     только проверки, без ZIP
  python3 plugins/build.py --inspect FILE.zip   что внутри ZIP: версия, есть ли вход OAuth в mcp.json, хэши файлов
                                                и совпадение с нынешней сборкой из этой папки

Профиль OpenAI. Портал OpenAI берёт настройки входа только из mcp.json пакета (в кабинете нет редактора OAuth), а
схема Agent Plugins 1.0.0 не допускает extensions у сервера. Поэтому mcp.json в репозитории остаётся переносимым, а в
ZIP для OpenAI сборщик вливает в него блок extensions.com.openai.auth из <пакет>/openai-auth.json и проверяет этот блок
по таблице полей OpenAI (developers.openai.com/plugins/build/plugins, «OAuth configuration reference»).

В ZIP: plugin.json, mcp.json (с входом), skills/, assets/, LICENSE, README.md. Файлы Claude (.claude-plugin/, .mcp.json)
и openai-auth.json в ZIP не идут. Сборка воспроизводимая: одни и те же файлы — один и тот же sha256 ZIP.

Перед сборкой — проверки, без которых портал откажет: схемы Agent Plugins 1.0.0 (если установлен jsonschema), длины
полей листинга, ровно 5 положительных и 3 отрицательных сценария, четыре https-ссылки, иконки квадратные 48–4096 px,
нет хуков, .app.json, учётных данных и заголовков сервера, у каждого сервера объявлен вход.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INCLUDE = ("plugin.json", "mcp.json", "skills", "assets", "LICENSE", "README.md")
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
PLUGINS = ("meetflow", "callinsight")

# Поля extensions.com.openai.auth по документации OpenAI
AUTH_TYPES = {"none", "oauth", "mixed", "api_key"}
AUTH_KEYS = {"type", "client", "authorizationUrl", "tokenUrl", "registrationUrl", "authorizationServerBase", "resource",
             "baseScopes", "defaultScopes", "oidcEnabled", "oidcConfigurationUrl", "oidcUserinfoEndpoint",
             "oidcScopesSupported"}
CLIENT_MODES = {"provided", "dcr", "cimd"}
TOKEN_AUTH = {"none", "client_secret_basic", "client_secret_post", "private_key_jwt"}
URL_KEYS = ("authorizationUrl", "tokenUrl", "registrationUrl", "authorizationServerBase", "oidcConfigurationUrl",
            "oidcUserinfoEndpoint")


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path.name}: not a PNG")
    return struct.unpack(">II", head[16:24])


def schema_errors(doc: dict, name: str) -> list[str]:
    try:
        import jsonschema
    except ImportError:
        print("jsonschema не установлен — проверка по схеме пропущена", file=sys.stderr)
        return []
    schema = json.loads((HERE / "schemas" / f"agent-plugins-1.0.0-{name}.schema.json").read_text())
    return [f"{name}.json: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)]


def openai_mcp(root: Path) -> dict:
    """mcp.json для ZIP OpenAI: переносимый mcp.json + extensions из openai-auth.json."""
    mcp = json.loads((root / "mcp.json").read_text(encoding="utf-8"))
    profile_path = root / "openai-auth.json"
    if not profile_path.exists():
        return mcp
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    merged = copy.deepcopy(mcp)
    for name, extra in profile.get("mcpServers", {}).items():
        if name not in merged.get("mcpServers", {}):
            raise ValueError(f"openai-auth.json: сервера {name} нет в mcp.json")
        merged["mcpServers"][name]["extensions"] = extra["extensions"]
    return merged


def auth_problems(name: str, server: dict) -> list[str]:
    auth = server.get("extensions", {}).get("com.openai", {}).get("auth")
    if not auth:
        return [f"mcp.json {name}: нет extensions.com.openai.auth — портал не узнает, что вход по OAuth"]
    out = []
    unknown = set(auth) - AUTH_KEYS
    if unknown:
        out.append(f"{name}.auth: неизвестные поля {sorted(unknown)}")
    if auth.get("type") not in AUTH_TYPES:
        out.append(f"{name}.auth.type: одно из {sorted(AUTH_TYPES)}")
    if auth.get("type") in ("none", "api_key"):
        out.append(f"{name}.auth.type={auth.get('type')}: защищённому серверу нужен oauth или mixed; api_key портал не подключает")
    client = auth.get("client")
    if client is not None:
        mode = client.get("mode")
        if mode not in CLIENT_MODES:
            out.append(f"{name}.auth.client.mode: одно из {sorted(CLIENT_MODES)}")
        if mode in ("dcr", "cimd") and (set(client) - {"mode"}):
            out.append(f"{name}.auth.client: для {mode} без clientId и способа входа клиента")
        if mode == "provided":
            if not client.get("clientId"):
                out.append(f"{name}.auth.client.clientId: обязателен для provided")
            if client.get("tokenEndpointAuthMethod") not in (None, *TOKEN_AUTH):
                out.append(f"{name}.auth.client.tokenEndpointAuthMethod: одно из {sorted(TOKEN_AUTH)}")
    for key in URL_KEYS:
        if key in auth and not str(auth[key]).startswith("https://"):
            out.append(f"{name}.auth.{key}: https")
    for key in ("baseScopes", "defaultScopes", "oidcScopesSupported"):
        if key in auth and (not isinstance(auth[key], list) or not all(isinstance(s, str) and s.strip() for s in auth[key])):
            out.append(f"{name}.auth.{key}: список непустых строк")
    return out


def check(root: Path) -> list[str]:
    problems: list[str] = []
    manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    portable_mcp = json.loads((root / "mcp.json").read_text(encoding="utf-8"))
    problems += schema_errors(manifest, "plugin") + schema_errors(portable_mcp, "mcp")
    try:
        mcp = openai_mcp(root)
    except ValueError as e:
        return problems + [str(e)]
    if "clientSecret" in json.dumps(mcp) or "clientSecret" in json.dumps(manifest):
        problems.append("clientSecret: секрет клиента в пакет не кладётся")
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
        problems += auth_problems(name, server)
    for banned in ("hooks", "apps"):
        if banned in oa:
            problems.append(f"extensions.com.openai.{banned}: not allowed in the public directory")
    if (root / ".app.json").exists() or (root / "hooks").exists():
        problems.append(".app.json or hooks/: not allowed in the public directory")
    text = json.dumps(manifest)
    for banned in ("test_credentials", "reviewer_instructions"):
        if banned in text:
            problems.append(f"{banned}: credentials do not go into the package")
    return problems


def zip_entries(root: Path) -> list[tuple[str, bytes]]:
    entries = []
    for item in INCLUDE:
        path = root / item
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for f in files:
            rel = f.relative_to(root).as_posix()
            data = (json.dumps(openai_mcp(root), ensure_ascii=False, indent=2) + "\n").encode() if rel == "mcp.json" else f.read_bytes()
            entries.append((rel, data))
    return sorted(entries)


def zip_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in entries:
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return buf.getvalue()


def source_commit() -> str:
    try:
        out = subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        dirty = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "--", "."], capture_output=True, text=True)
        return out.stdout.strip() + ("+правки" if dirty.stdout.strip() else "") if out.returncode == 0 else "?"
    except OSError:
        return "?"


def build(name: str) -> Path:
    root = HERE / name
    problems = check(root)
    if problems:
        raise SystemExit("Пакет не готов:\n- " + "\n- ".join(problems))
    version = json.loads((root / "plugin.json").read_text())["version"]
    data = zip_bytes(zip_entries(root))
    out = HERE / "dist" / f"{name}-openai-{version}.zip"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    out.with_suffix(".zip.sha256").write_text(f"{digest}  {out.name}  (источник {source_commit()})\n")
    print(f"{out}\nsha256 {digest}")
    return out


def inspect(zip_path: Path) -> None:
    data = zip_path.read_bytes()
    print(f"{zip_path.name}: sha256 {hashlib.sha256(data).hexdigest()}, {len(data)} байт")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = sorted(z.namelist())
        files = {n: z.read(n) for n in names if not n.endswith("/")}
    manifest = json.loads(files.get("plugin.json", b"{}") or b"{}")
    mcp = json.loads(files.get("mcp.json", b"{}") or b"{}")
    print(f"пакет {manifest.get('name')} версии {manifest.get('version')}; файлов {len(files)}")
    for sname, server in mcp.get("mcpServers", {}).items():
        auth = server.get("extensions", {}).get("com.openai", {}).get("auth")
        print(f"сервер {sname}: {server.get('url')}; вход в mcp.json: "
              + (json.dumps(auth, ensure_ascii=False) if auth else "НЕТ — портал не получит настройки OAuth"))
    root = HERE / str(manifest.get("name") or "")
    if root.is_dir():
        current = dict(zip_entries(root))
        same = [n for n in files if current.get(n) == files[n]]
        differ = sorted(n for n in files if n in current and current[n] != files[n])
        missing = sorted(set(current) - set(files))
        extra = sorted(set(files) - set(current))
        print(f"против нынешней сборки из {root.name}/: совпадают {len(same)}, отличаются {differ or '—'}, "
              f"нет в ZIP {missing or '—'}, лишние {extra or '—'}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--inspect"]:
        for p in args[1:]:
            inspect(Path(p))
    elif args[:1] == ["--check"]:
        bad = 0
        for plugin in args[1:] or PLUGINS:
            problems = check(HERE / plugin)
            print(f"{plugin}: " + ("в порядке" if not problems else "\n- " + "\n- ".join(problems)))
            bad += bool(problems)
        sys.exit(1 if bad else 0)
    else:
        for plugin in args or PLUGINS:
            build(plugin)
