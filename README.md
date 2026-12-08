# SynLabs plugins

Official plugins of [SynLabs](https://meetflow.synlabs.pro) products for ChatGPT, Codex and Claude.

| Plugin | What it does | MCP server |
|---|---|---|
| [`meetflow`](meetflow/) | Ask about your MeetFlow meetings: summaries, action items, transcripts, project commitments and status. Read-only. | `https://mcp.meetflow.synlabs.pro/mcp` |
| `callinsight` | Sales-call analytics — coming later | — |

## Install

- **Claude Code:** `/plugin marketplace add Synlabs-ai/synlabs-plugins`, then `/plugin install meetflow@synlabs`
- **Codex:** `codex plugin marketplace add Synlabs-ai/synlabs-plugins`
- **ChatGPT, Codex, Claude:** once published, find the plugin in the app or connector directory.

Every plugin signs in with your own account of the product (OAuth) and sees only what that account can see.

## Layout

- `<plugin>/plugin.json`, `<plugin>/mcp.json` — OpenAI plugin, [Agent Plugins 1.0.0](https://agent-plugins.org) format
- `<plugin>/.claude-plugin/plugin.json`, `<plugin>/.mcp.json` — Claude plugin
- `<plugin>/skills/` — skills shared by both
- `.claude-plugin/marketplace.json` — marketplace for Claude Code; `.agents/plugins/marketplace.json` — for Codex
- `build.py` — builds the OpenAI ZIP: `python3 build.py meetflow` → `dist/meetflow-openai-<version>.zip`

Source of truth: the product repositories; this repository is published from them. Support: support@synlabs.pro.
