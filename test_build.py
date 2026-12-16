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


def name_icon(root: Path, path: str) -> None:
    """В копии пакета манифест OpenAI сам называет значок — так пакеты были устроены до версий без ссылок на картинку."""
    p = root / "plugin.json"
    d = json.loads(p.read_text())
    ui = d["extensions"]["com.openai"]["interface"]
    ui["logo"] = ui["composerIcon"] = path
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")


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
        manifest = json.loads(z.read("plugin.json"))
        icon = z.read(build.ZIP_ICON)
    assert {"plugin.json", "mcp.json", "LICENSE", "README.md"} <= names
    assert not any(n.startswith(".claude-plugin") or n in (".mcp.json", "openai-auth.json") for n in names)
    assert mcp["mcpServers"]["meetflow"]["extensions"]["com.openai"]["auth"]["type"] == "oauth"
    # Значок лежит в папке манифеста Claude, которая в ZIP не идёт: в ZIP он под прежним именем, ссылки ведут на него
    ui = manifest["extensions"]["com.openai"]["interface"]
    assert ui["logo"] == ui["composerIcon"] == "./" + build.ZIP_ICON
    assert icon == (HERE / "meetflow" / build.CLAUDE_ICON).read_bytes()
    for key, rel in build.icon_refs(manifest).items():
        assert rel in names, (key, rel)
    repo = json.loads((HERE / "meetflow" / "plugin.json").read_text())
    del ui["logo"], ui["composerIcon"]                        # эти два поля сборщик подставил сам
    assert manifest == repo                                   # в остальном манифест в ZIP тот же


def test_icon_is_where_the_claude_directory_looks_for_it():
    """Правило каталога Claude (текст находки ICON_MISSING в `claude plugin validate --profile directory`): квадратный
    PNG в .claude-plugin/icon.png, 512–2048 px по стороне, меньше 2 МБ; SVG и WebP не принимаются. MeetFlow 1.0.5 со
    значком в assets/icon.png каталог отклонил: «Remove the images and fonts the plugin doesn't need»; CallInsight 1.0.3
    получил предупреждение «Move the icon to .claude-plugin/icon.png»."""
    for name in build.PLUGINS:
        root = HERE / name
        icon = root / build.CLAUDE_ICON
        w, h = build.png_size(icon)
        assert w == h and 512 <= w <= 2048 and icon.stat().st_size < 2 * 1024 * 1024, name
        claude = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
        assert claude.get("icon", "./" + build.CLAUDE_ICON) == "./" + build.CLAUDE_ICON, name
        manifest = json.loads((root / "plugin.json").read_text())
        assert build.packed_icon_refs(root, manifest) == {"logo": build.CLAUDE_ICON,
                                                          "composerIcon": build.CLAUDE_ICON}, name


def test_packages_name_no_image_file_anywhere():
    """Каталог Claude отклонил CallInsight 1.0.5: «In a new plugin, remove every image and font other than the icon. The
    icon counts too if a skill or other text names an image file or points to the icon, so remove that text or the
    icon». На значок ссылались logo и composerIcon корневого plugin.json и icon манифеста Claude. Теперь в папке пакета
    ни один текст не называет файл картинки и не содержит полей со ссылкой на значок; сам значок каталог находит по
    месту (.claude-plugin/icon.png — проверено `claude plugin validate --profile directory` без поля icon), а в ZIP для
    OpenAI поля подставляет сборщик. CallInsight прошёл так с 1.0.6; MeetFlow устроен так же с 1.0.7."""
    import re
    media = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".ttf", ".otf", ".woff", ".woff2")
    for name in build.PLUGINS:
        root = HERE / name
        assert [f.relative_to(root).as_posix() for f in root.rglob("*") if f.suffix.lower() in media] == [build.CLAUDE_ICON], name
        for f in root.rglob("*"):
            if f.is_file() and f.suffix.lower() not in media:
                text = f.read_text(encoding="utf-8")
                assert not re.search(r"\.(png|jpe?g|gif|webp|svg|ico|ttf|otf|woff2?)\b", text, flags=re.I), f
                assert not re.search(r"\bicon\b|\blogo\b|composerIcon", text, flags=re.I), f
        assert "icon" not in json.loads((root / ".claude-plugin" / "plugin.json").read_text()), name
        assert build.icon_refs(json.loads((root / "plugin.json").read_text())) == {}, name
        assert build.check(root) == [], name
    # Лицензия каждого пакета — про свой продукт (до 1.0.6 в лицензии CallInsight по ошибке стояли имя и условия MeetFlow)
    licence = (HERE / "callinsight" / "LICENSE").read_text()
    assert "CallInsight" in licence and "calls.synlabs.pro/terms" in licence and "MeetFlow" not in licence
    licence = (HERE / "meetflow" / "LICENSE").read_text()
    assert "MeetFlow" in licence and "meetflow.synlabs.pro/terms" in licence and "CallInsight" not in licence


def test_callinsight_zip_carries_the_icon_under_assets():
    """Значок лежит рядом с манифестом Claude, а эта папка в ZIP для OpenAI не идёт: в ZIP он под именем assets/icon.png."""
    root = HERE / "callinsight"
    entries = dict(build.zip_entries(root))
    assert not any(n.startswith(".claude-plugin") for n in entries)
    assert entries[build.ZIP_ICON] == (root / build.CLAUDE_ICON).read_bytes()
    packed = json.loads(entries["plugin.json"])
    ui = packed["extensions"]["com.openai"]["interface"]
    assert ui["logo"] == ui["composerIcon"] == "./" + build.ZIP_ICON
    # Кроме двух подставленных полей, манифест в ZIP тот же, что в репозитории
    del ui["logo"], ui["composerIcon"]
    assert packed == json.loads((root / "plugin.json").read_text())
    names = set(entries)
    assert {"plugin.json", "mcp.json", "LICENSE", "README.md", build.ZIP_ICON} <= names


def test_readme_does_not_name_bundled_images_as_code():
    """Каталог Claude отказал CallInsight 1.0.3 (UNREAD_ASSET_REFERENCED): README называл assets/icon.png в обратных
    кавычках. Правило каталога: картинку из пакета в README показывают только Markdown-картинкой, путь к ней не пишут
    в обратных кавычках и блоках кода."""
    import re
    for name in build.PLUGINS:
        text = (HERE / name / "README.md").read_text(encoding="utf-8")
        code = " ".join(re.findall(r"```.*?```|`[^`\n]+`", text, flags=re.S))
        assert not re.search(r"\.(png|jpe?g|gif|webp|svg|ico|ttf|otf|woff2?)\b", code, flags=re.I), name


def test_icon_that_would_not_reach_the_zip_is_refused():
    root = copy_plugin()
    shutil.copy(root / build.CLAUDE_ICON, root / "icon.png")           # значок в корне пакета в ZIP не попадает
    name_icon(root, "./icon.png")
    assert any("is not packed" in x for x in build.check(root))
    root = copy_plugin()
    (root / "assets").mkdir()
    shutil.copy(root / build.CLAUDE_ICON, root / build.ZIP_ICON)       # вторая копия картинки в папке пакета
    assert any("second image" in x for x in build.check(root))


def test_icon_named_by_the_manifest_is_rewritten_for_the_zip():
    """Манифест OpenAI называет значок каталога Claude (так был устроен MeetFlow 1.0.6): в ZIP ссылки ведут на его копию
    в assets/, остальной манифест не меняется."""
    root = copy_plugin()
    name_icon(root, "./" + build.CLAUDE_ICON)
    assert build.check(root) == []
    entries = dict(build.zip_entries(root))
    packed = json.loads(entries["plugin.json"])
    ui = packed["extensions"]["com.openai"]["interface"]
    assert ui["logo"] == ui["composerIcon"] == "./" + build.ZIP_ICON
    assert entries[build.ZIP_ICON] == (root / build.CLAUDE_ICON).read_bytes()
    ui["logo"] = ui["composerIcon"] = "./" + build.CLAUDE_ICON
    assert packed == json.loads((root / "plugin.json").read_text())


def test_manifest_goes_into_zip_unchanged_when_the_icon_is_under_assets():
    """Переписываются только ссылки на значок каталога Claude; пакет со значком в assets/ собирается как раньше."""
    root = copy_plugin()
    (root / "assets").mkdir()
    shutil.move(str(root / build.CLAUDE_ICON), str(root / build.ZIP_ICON))
    name_icon(root, "./" + build.ZIP_ICON)
    assert build.check(root) == []
    entries = dict(build.zip_entries(root))
    assert entries["plugin.json"] == (root / "plugin.json").read_bytes()
    assert entries[build.ZIP_ICON] == (root / build.ZIP_ICON).read_bytes()


def test_callinsight_package_passes_with_read_scope_only():
    assert build.check(HERE / "callinsight") == []
    auth = build.openai_mcp(HERE / "callinsight")["mcpServers"]["callinsight"]["extensions"]["com.openai"]["auth"]
    assert auth["client"] == {"mode": "dcr"}
    assert auth["baseScopes"] == ["calls:read"]            # пакет только на чтение (N-0088)
    # Явно: без defaultScopes портал запоминает права, найденные на сервере при загрузке ZIP, и просит их дальше
    assert auth["defaultScopes"] == ["calls:read"]
    assert auth["registrationUrl"] == "https://calls.synlabs.pro/api/oauth/register"
    assert auth["authorizationUrl"] == "https://calls.synlabs.pro/api/oauth/authorize"
    assert auth["tokenUrl"] == "https://calls.synlabs.pro/api/oauth/token"
    portable = json.loads((HERE / "callinsight" / "mcp.json").read_text())
    assert "extensions" not in portable["mcpServers"]["callinsight"]


def test_callinsight_is_read_only_in_texts_and_review_cases():
    """Пока только чтение (владелец, 13 декабря): ни описание, ни сценарии проверки не обещают действий."""
    manifest = json.loads((HERE / "callinsight" / "plugin.json").read_text())
    oa = manifest["extensions"]["com.openai"]
    assert manifest["version"] == "1.0.7"
    assert oa["interface"]["category"] == "Data & Analytics"         # список OpenAI: plugin_category_unknown
    text = json.dumps(manifest, ensure_ascii=False) + (HERE / "callinsight" / "README.md").read_text() \
        + (HERE / "callinsight" / "skills" / "sales-call-review" / "SKILL.md").read_text()
    for word in ("Allow actions", "analyze_calls", "run_report_template", "plan minutes", "queue"):
        assert word not in text, word
    assert "read-only" in oa["interface"]["longDescription"].lower()
    tools = " ".join(c["tools_triggered"] for c in oa["review"]["test_cases"]["positive"])
    assert "analyze" not in tools and "run_report" not in tools


def test_callinsight_scores_no_named_employee_and_says_who_records():
    """Каталог Claude отклонил коннектор CallInsight 15 декабря по двум пунктам политики: «Scores or ranks a named
    employee» и «Watches or records someone else; nothing says they are told». Пакет не обещает оценок и рейтингов
    сотрудников (в Claude сервер их и не отдаёт) и говорит, что CallInsight сам не записывает, а предупредить людей
    обязана компания."""
    root = HERE / "callinsight"
    manifest = json.loads((root / "plugin.json").read_text())
    claude = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    readme = (root / "README.md").read_text()
    skill = (root / "skills" / "sales-call-review" / "SKILL.md").read_text()
    market = json.dumps(json.loads((HERE / ".claude-plugin" / "marketplace.json").read_text()))
    said = ("no scores or rankings of individual employees", "do not rank employees")     # оговорки называют то, чего нет
    text = " ".join(" ".join([json.dumps(manifest, ensure_ascii=False), json.dumps(claude, ensure_ascii=False), readme,
                              skill, market]).lower().split())
    for phrase in said:
        assert phrase in text, phrase
        text = text.replace(phrase, "")
    for phrase in ("ranking", "rank ", "each manager", "best manager", "manager needs coaching", "needs coaching",
                   "get_manager", "records and analyzes", "answers them best", "manager's week"):
        assert phrase not in text, phrase
    oa = manifest["extensions"]["com.openai"]
    for case in oa["review"]["test_cases"]["positive"]:
        assert "manager" not in case["tools_triggered"], case["description"]
    for where in (manifest["description"], claude["description"], oa["interface"]["longDescription"], readme, skill):
        where = " ".join(where.split())
        assert "does not record calls" in where
        assert "recorded and analyzed" in where


def test_package_texts_carry_no_setup_steps_or_file_names():
    """Каталог Claude отклонил CallInsight 1.0.6: «Remove install steps, download and shell commands, package manager
    names such as npm, variables such as $TOKEN, and names of settings or credentials files such as .mcp.json from
    every file, including the README and plugin.json» — указан README (таблица файлов пакета и раздел Install).
    Проверка каталога ищет слова, поэтому тест тоже по словам: в текстах пакета нет шагов установки, команд, имён
    файлов и переменных. Как подключить — в документации по ссылке и в README репозитория. CallInsight прошёл так с
    1.0.7; у MeetFlow те же таблица и раздел убраны в 1.0.7."""
    import re
    banned = (r"\binstall", r"\bnpm\b", r"\bpip\b", r"\bcurl\b", r"claude mcp", r"/plugin\b", r"marketplace",
              r"\.json\b", r"\.md\b", r"\.py\b", r"\$[A-Z{]", r"[A-Z]{3,}_[A-Z_]{3,}", r"--[a-z]", r"\bhooks?\b",
              r"SessionStart", r"&#\d", r"window\.")
    for plugin in build.PLUGINS:
        root = HERE / plugin
        readme = (root / "README.md").read_text()
        assert len(readme.split()) >= 40, plugin                       # каталог показывает README как описание
        skills = sorted(root.glob("skills/*/SKILL.md"))
        assert skills, plugin
        texts = {"README.md": readme, "LICENSE": (root / "LICENSE").read_text()}
        texts.update({f.relative_to(root).as_posix(): f.read_text() for f in skills})
        for f in (root / "plugin.json", root / ".claude-plugin" / "plugin.json", root / "openai-auth.json",
                  root / "mcp.json", root / ".mcp.json"):
            # В JSON проверяются значения-тексты: ссылка на схему формата — обязательное поле, а не текст пакета
            d = json.loads(f.read_text()); d.pop("$schema", None)
            texts[f.relative_to(root).as_posix()] = json.dumps(d, ensure_ascii=False)
        for name, text in texts.items():
            for pattern in banned:
                found = re.search(pattern, text, flags=0 if "A-Z" in pattern else re.I)
                assert not found, (plugin, name, pattern, found.group(0))
        assert "$comment" not in json.loads((root / "openai-auth.json").read_text()), plugin
        # Ссылки в README — только обычные [текст](адрес) без пробела в адресе
        for target in re.findall(r"\]\(([^)]*)\)", readme):
            assert target.startswith("https://") and " " not in target, (plugin, target)


def test_meetflow_says_it_does_not_record_and_people_must_be_told():
    """Каталог Claude отклонил MeetFlow 1.0.3: «Watches or records someone else; nothing says they are told». С 1.0.4
    описание, README и навык говорят, что плагин не записывает, а участников встречи обязан предупредить пользователь."""
    root = HERE / "meetflow"
    manifest = json.loads((root / "plugin.json").read_text())
    claude = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    readme = " ".join((root / "README.md").read_text().split())
    skill = " ".join((root / "skills" / "meetflow-meetings" / "SKILL.md").read_text().split())
    long = manifest["extensions"]["com.openai"]["interface"]["longDescription"]
    for where in (manifest["description"], claude["description"]):
        assert "does not record" in where and "before it is recorded" in where
    for where in (readme, long):
        assert "does not record, listen to or join meetings" in where
        assert "must be told that it is recorded" in where
    assert "never record, listen to or join a meeting" in skill
    assert "tell participants that a meeting is recorded" in skill


def test_every_plugin_is_in_both_marketplaces_and_manifests_agree():
    claude = json.loads((HERE / ".claude-plugin" / "marketplace.json").read_text())
    codex = json.loads((HERE / ".agents" / "plugins" / "marketplace.json").read_text())
    assert {p["name"] for p in claude["plugins"]} == set(build.PLUGINS)
    assert {p["name"] for p in codex["plugins"]} == set(build.PLUGINS)
    for name in build.PLUGINS:
        openai = json.loads((HERE / name / "plugin.json").read_text())
        claude_manifest = json.loads((HERE / name / ".claude-plugin" / "plugin.json").read_text())
        assert openai["name"] == claude_manifest["name"] == name
        assert openai["version"] == claude_manifest["version"]
        url = json.loads((HERE / name / "mcp.json").read_text())["mcpServers"][name]["url"]
        assert json.loads((HERE / name / ".mcp.json").read_text())["mcpServers"][name]["url"] == url


def test_plugin_folder_holds_only_the_images_it_uses():
    """Каталог Claude отклонил MeetFlow 1.0.4: «Remove the images and fonts the plugin doesn't need» — в папке лежали
    icon.png и его копия logo.png, а каталог читает только icon из манифеста Claude. В папке плагина — только те
    картинки, на которые ссылается манифест Claude или README (Markdown-картинкой); шрифтов нет."""
    import re
    for name in build.PLUGINS:
        root = HERE / name
        claude_manifest = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
        # Без поля icon каталог берёт значок по месту — .claude-plugin/icon.png
        used = {str(claude_manifest.get("icon", build.CLAUDE_ICON)).removeprefix("./")}
        used |= {m.removeprefix("./") for m in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", (root / "README.md").read_text(encoding="utf-8"))
                 if not m.startswith("http")}
        media = {str(f.relative_to(root)) for f in root.rglob("*") if f.is_file()
                 and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico", ".ttf", ".otf", ".woff", ".woff2")}
        assert media == used, (name, sorted(media - used), sorted(used - media))
        refs = build.packed_icon_refs(root, json.loads((root / "plugin.json").read_text()))
        for key in ("logo", "composerIcon"):                     # ChatGPT берёт тот же файл, отдельной копии не нужно
            assert refs[key] in used, (name, key, refs[key])


def test_packages_hold_no_phone_numbers():
    import re
    for name in build.PLUGINS:
        for f in (HERE / name).rglob("*"):
            if f.is_file() and f.suffix in (".json", ".md"):
                assert not re.search(r"\+?\d[\d\s()-]{9,}\d", f.read_text(encoding="utf-8")), f


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
