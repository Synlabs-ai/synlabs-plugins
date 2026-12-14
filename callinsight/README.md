# CallInsight plugin

Connects ChatGPT, Codex and Claude to [CallInsight](https://calls.synlabs.pro), sales call analytics: every call and
customer chat is transcribed, scored by AI on a 0–10 scale and linked to the customer and the CRM deal. Ask what
happened yesterday, which warm deals are at risk, how each manager is doing, which objections customers raise and
what they say about competitors.

- MCP server: `https://calls.synlabs.pro/mcp` (Streamable HTTP, OAuth 2.1 with dynamic client registration; read-only)
- Sign-in: your CallInsight account; approve access on CallInsight's consent screen
- Access: what your account can see. **Read-only**: the plugin cannot create, change, delete or send anything in
  CallInsight, and nothing is sent to customers. Customer phone numbers are never sent to the assistant.
- Disconnect: CallInsight → Connections → AI assistants
- Documentation: https://calls.synlabs.pro/connect
- Support: https://calls.synlabs.pro/contact
- Privacy policy: https://calls.synlabs.pro/privacy · Terms: https://calls.synlabs.pro/terms

## Contents

| Path | For |
|---|---|
| `plugin.json`, `mcp.json` | OpenAI plugin (ChatGPT and Codex), Agent Plugins 1.0.0 format |
| `openai-auth.json` | OpenAI build profile: OAuth (dynamic client registration) merged into the ZIP's `mcp.json` by `../build.py` |
| `.claude-plugin/plugin.json`, `.mcp.json` | Claude plugin (Claude Code, claude.ai, Cowork) |
| `skills/sales-call-review/SKILL.md` | How to read CallInsight data and answer typical questions |
| `assets/icon.png` | Icon, 512 × 512 |

## Install

- Claude Code: `/plugin marketplace add Synlabs-ai/synlabs-plugins`, then `/plugin install callinsight@synlabs`.
- Codex: `codex plugin marketplace add Synlabs-ai/synlabs-plugins`.
- Or connect the MCP server directly: in Claude, Settings → Connectors → Add custom connector with the URL above;
  in Claude Code, `claude mcp add --transport http callinsight https://calls.synlabs.pro/mcp`.
