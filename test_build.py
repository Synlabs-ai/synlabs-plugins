"""
Сборщик ZIP для OpenAI (plugins/build.py): портал OpenAI берёт вход только из mcp.json пакета.

Проверяется: без openai-auth.json сборка отказывает (нет extensions.com.openai.auth); api_key, секрет клиента в пакете,
clientId при регистрации клиента (dcr), http-адрес — отказ; в ZIP mcp.json с входом, а переносимый mcp.json в
репозитории остаётся по схеме Agent Plugins; файлы Claude и профиль в ZIP не попадают; сборка воспроизводимая.

Запуск:  python3 -m pytest plugins/test_build.py   или   python3 plugins/test_build.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402


def copy_plugin() -> Path:
    tmp = Path(tempfile.mkdtemp()) / "meetflow"
    shutil.copytree(HERE / "meetflow", tmp)
    return tmp


def set_auth(root: Path, auth) -> None:
    p = root / "openai-auth.json"
    d = json.loads(p.read_text())
    d["mcpServers"]["meetflow"]["extensions"]["com.openai"]["auth"] = auth
    p.write_text(json.dumps(d))


def test_current_package_passes_and_declares_oauth():
    assert build.check(HERE / "meetflow") == []
    auth = build.openai_mcp(HERE / "meetflow")["mcpServers"]["meetflow"]["extensions"]["com.openai"]["auth"]
    assert auth["type"] == "oauth" and auth["client"] == {"mode": "dcr"}
    portable = json.loads((HERE / "meetflow" / "mcp.json").read_text())
    assert "extensions" not in portable["mcpServers"]["meetflow"]                # репозиторий — по схеме Agent Plugins


def test_missing_profile_is_refused():
    root = copy_plugin()
    (root / "openai-auth.json").unlink()
    assert any("нет extensions.com.openai.auth" in p for p in build.check(root))


def test_bad_auth_is_refused():
    cases = [
        ({"type": "api_key"}, "api_key"),
        ({"type": "none"}, "oauth или mixed"),
        ({"type": "oauth", "client": {"mode": "dcr", "clientId": "x"}}, "без clientId"),
        ({"type": "oauth", "client": {"mode": "provided"}}, "clientId"),
        ({"type": "oauth", "client": {"mode": "dcr"}, "registrationUrl": "http://meetflow.synlabs.pro/r"}, "https"),
        ({"type": "oauth", "client": {"mode": "dcr"}, "clientSecret": "s"}, "clientSecret"),
        ({"type": "oauth", "baseScopes": [""]}, "список непустых строк"),
    ]
    for auth, expected in cases:
        root = copy_plugin()
        set_auth(root, auth)
        problems = build.check(root)
        assert any(expected in p for p in problems), (auth, problems)


def test_zip_has_auth_and_no_claude_files_and_is_reproducible():
    data1 = build.zip_bytes(build.zip_entries(HERE / "meetflow"))
    data2 = build.zip_bytes(build.zip_entries(HERE / "meetflow"))
    assert hashlib.sha256(data1).hexdigest() == hashlib.sha256(data2).hexdigest()
    tmp = Path(tempfile.mkdtemp()) / "p.zip"
    tmp.write_bytes(data1)
    with zipfile.ZipFile(tmp) as z:
        names = set(z.namelist())
        mcp = json.loads(z.read("mcp.json"))
    assert {"plugin.json", "mcp.json", "LICENSE", "README.md"} <= names
    assert not any(n.startswith(".claude-plugin") or n in (".mcp.json", "openai-auth.json") for n in names)
    assert mcp["mcpServers"]["meetflow"]["extensions"]["com.openai"]["auth"]["type"] == "oauth"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
