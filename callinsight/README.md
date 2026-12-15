# CallInsight plugin

Connects ChatGPT, Codex and Claude to [CallInsight](https://calls.synlabs.pro), sales call analytics: every call and
customer chat is transcribed, analyzed by AI and linked to the customer and the CRM deal. Ask what happened
yesterday, which warm deals are at risk, which objections customers raise, what they say about competitors and how
one call went.

## Recording and notice

CallInsight does not record calls. It analyzes recordings that your company's phone system already makes, or files
and chats your company uploads. Your company must tell the people on those calls — customers and its own
employees — that calls are recorded and analyzed, and obtain any consent the law requires
([Terms](https://calls.synlabs.pro/terms), section 2). Do not connect recordings made without the participants'
knowledge.

## The team and single calls

The plugin answers about the whole team (calls, results, objections, demand, missed calls, money at risk) and about
single calls (what went well in a conversation and what to improve). In Claude it gives no scores or rankings of
individual employees.

## Connection

- MCP server: `https://calls.synlabs.pro/mcp` (Streamable HTTP, OAuth 2.1 with dynamic client registration; read-only)
- Sign-in: your CallInsight account; approve access on CallInsight's consent screen
- Access: what your account can see. **Read-only**: the plugin cannot create, change, delete or send anything in
  CallInsight, and nothing is sent to customers. Customer phone numbers are never sent to the assistant.
- Disconnect: CallInsight → Connections → AI assistants
- Documentation: https://calls.synlabs.pro/connect
- Support: https://calls.synlabs.pro/contact
- Privacy policy: https://calls.synlabs.pro/privacy · Terms: https://calls.synlabs.pro/terms
