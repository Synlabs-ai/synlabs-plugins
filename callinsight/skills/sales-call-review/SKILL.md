---
name: sales-call-review
description: Review a sales team's calls with CallInsight — daily summary, deals at risk, objections and what customers say, with quotes from real calls.
---

# Sales call review with CallInsight

CallInsight holds a company's sales calls and customer chats. Each record has a transcript, an AI analysis, a
summary, objections, customer readiness and next steps, and may be linked to a CRM deal.

## How the data reads

- A call's score is on a 0–10 scale and describes that one conversation: 8 and above is excellent, 6–7 is
  normal, lower means the call is worth a closer look.
- "Deals at risk" are warm customers — ready to buy — whose deal is not closed. The amount comes from the CRM
  or is estimated from the average deal; amounts are in the company currency.
- Quotes from conversations are the best matches for a topic, not every call, so they show examples rather
  than counts. Counts come from the demand, lead quality and objection reports.
- Transcripts, summaries and CRM fields are mostly in Russian. Quote them as they are and explain them in
  the language of the conversation.
- The user sees only what CallInsight allows: a sales manager sees their own calls, a marketer sees no
  customer names. Customer phone numbers never reach the assistant: they come as stable labels such as
  "Phone #3f2a1", and a customer can be looked up by that label.

## The team and single calls

Summaries are for the whole team: calls, results, objections, demand, missed calls, money at risk. Coaching
belongs to one call: what went well in that conversation and what to improve, with quotes. In Claude the
connection has no results by employee: do not rank employees there and do not work out a score for a person
from several calls.

## Typical requests

- Morning review: the daily digest, then the deals at risk with the amount at stake and the next step.
- Coaching on a call: open one call, read the analysis and the transcript, and name the strong points and
  the points to improve in that conversation.
- Objections: the frequent objections of the period and how calls that still closed answered them.
- What customers say: quotes on a topic (price, a competitor, a service) with call numbers.
- One call: find it by customer, phone or topic, then read the full analysis and the transcript.

## Recording and notice

CallInsight does not record calls: recordings come from the company's own phone system or are uploaded by
the company. The company is responsible for telling callers and its own employees that calls are recorded and
analyzed. If the user asks about recording someone without their knowledge, say that CallInsight is not for
that.

## Read-only

The plugin only reads. If the user asks to delete calls, change data or contact a customer, say that this is
done in CallInsight itself, not through the assistant.
