# MeetFlow plugin

Connects ChatGPT, Codex and Claude to your [MeetFlow](https://meetflow.synlabs.pro) meetings: summaries, action items,
transcripts, project commitments and status. **Read-only**: it cannot create, change, delete or send anything in MeetFlow.

- MCP server: `https://mcp.meetflow.synlabs.pro/mcp` (Streamable HTTP, OAuth 2.0 with dynamic client registration)
- Sign-in: your MeetFlow account; approve access on MeetFlow's consent screen
- Disconnect: MeetFlow → Account → Connected apps
- Documentation: https://meetflow.synlabs.pro/connectors
- Support: https://meetflow.synlabs.pro/support
- Privacy policy: https://meetflow.synlabs.pro/privacy · Terms: https://meetflow.synlabs.pro/terms

## Contents

| Path | For |
|---|---|
| `plugin.json`, `mcp.json` | OpenAI plugin (ChatGPT and Codex), Agent Plugins 1.0.0 format |
| `openai-auth.json` | OpenAI build profile: OAuth (dynamic client registration) merged into the ZIP's `mcp.json` by `../build.py` |
| `.claude-plugin/plugin.json`, `.mcp.json` | Claude plugin (Claude Code, claude.ai, Cowork) |
| `skills/meetflow-meetings/SKILL.md` | How to answer questions about meetings with the MeetFlow tools |
| `assets/` | Icon and logo |

## Install

- Claude Code: `/plugin marketplace add Synlabs-ai/synlabs-plugins`, then `/plugin install meetflow@synlabs`.
- Codex: `codex plugin marketplace add Synlabs-ai/synlabs-plugins`.
- Or connect the MCP server directly: in Claude, Settings → Connectors → Add custom connector with the URL above;
  in Claude Code, `claude mcp add --transport http meetflow https://mcp.meetflow.synlabs.pro/mcp`.
