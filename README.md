# SynLabs plugins

Official plugins of [SynLabs](https://meetflow.synlabs.pro) products for ChatGPT, Codex and Claude.

| Plugin | What it does | MCP server |
|---|---|---|
| [`meetflow`](meetflow/) | Ask about your MeetFlow meetings: summaries, action items, transcripts, project commitments and status. Read-only. It does not record; everyone in a meeting must be told before it is recorded. | `https://mcp.meetflow.synlabs.pro/mcp` |
| [`callinsight`](callinsight/) | Ask about your sales team's calls and customer chats: AI scores, objections, deals at risk, managers and customer quotes. Read-only. | `https://calls.synlabs.pro/mcp` |

## Install

- **Claude Code:** `/plugin marketplace add Synlabs-ai/synlabs-plugins`, then `/plugin install meetflow@synlabs` or `/plugin install callinsight@synlabs`
- **Codex:** `codex plugin marketplace add Synlabs-ai/synlabs-plugins`
- **ChatGPT, Codex, Claude:** once published, find the plugin in the app or connector directory.

Every plugin signs in with your own account of the product (OAuth) and sees only what that account can see.

## Layout

- `<plugin>/plugin.json`, `<plugin>/mcp.json` — OpenAI plugin, [Agent Plugins 1.0.0](https://agent-plugins.org) format
- `<plugin>/.claude-plugin/plugin.json`, `<plugin>/.mcp.json` — Claude plugin
- `<plugin>/skills/` — skills shared by both
- `.claude-plugin/marketplace.json` — marketplace for Claude Code; `.agents/plugins/marketplace.json` — for Codex
- `<plugin>/openai-auth.json` — OpenAI build profile: the authentication block `build.py` merges into the ZIP's `mcp.json`
  (the OpenAI portal reads OAuth settings only from there; the portable `mcp.json` stays schema-clean)
- `build.py` — builds the OpenAI ZIP: `python3 build.py meetflow` (or `callinsight`) → `dist/<plugin>-openai-<version>.zip` (+ `.sha256`);
  `--check` validates only; `--inspect FILE.zip` shows what an uploaded ZIP contains and how it differs from the current build
- `test_build.py` — tests of the builder: `python3 -m pytest test_build.py`

Source of truth: the product repositories; this repository is published from them. Support: support@synlabs.pro.
