# MeetFlow plugin

Connects ChatGPT, Codex and Claude to your [MeetFlow](https://meetflow.synlabs.pro) meetings: summaries, action items,
transcripts, project commitments and status. **Read-only**: it cannot create, change, delete or send anything in MeetFlow.

## Recording and consent

**The plugin does not record, listen to or join meetings.** It only reads meetings that already exist in MeetFlow and
that your account can open: the ones you recorded or uploaded yourself, and the ones teammates shared with you.

**Everyone in a meeting must be told that it is recorded.** Before you record or upload a meeting, tell every
participant that it is being recorded and processed by MeetFlow, and get their consent where the law requires it.
MeetFlow requires this of every user: see [Terms of Service](https://meetflow.synlabs.pro/terms?lang=en), section 3
"User responsibilities (recordings)", and [Privacy Policy](https://meetflow.synlabs.pro/privacy?lang=en), section 12
"Recording other people". Do not use MeetFlow or this plugin for recordings made without the participants' knowledge.

- The MeetFlow recorder captures audio only after you start a recording yourself.
- MeetFlow recognises a person's voice across meetings (Voice memory) only if that person gave consent.
- People who appear in a recording and have no MeetFlow account can ask about their data at support@synlabs.pro.

## Connection

- MCP server: `https://mcp.meetflow.synlabs.pro/mcp` (Streamable HTTP, OAuth 2.0 with dynamic client registration)
- Sign-in: your MeetFlow account; approve access on MeetFlow's consent screen
- Disconnect: MeetFlow → Account → Connected apps
- Documentation: https://meetflow.synlabs.pro/connectors
- Support: https://meetflow.synlabs.pro/support
- Privacy policy: https://meetflow.synlabs.pro/privacy?lang=en · Terms: https://meetflow.synlabs.pro/terms?lang=en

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
