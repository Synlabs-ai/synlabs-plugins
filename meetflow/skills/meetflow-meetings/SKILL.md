---
name: meetflow-meetings
description: Answer questions about the user's MeetFlow meetings — decisions, action items, commitments, project status and what was said — using the MeetFlow tools, with the meeting as the source.
---

# Answering questions about MeetFlow meetings

MeetFlow stores the user's meetings: summaries, saved action items, transcripts with speakers and timestamps, and, for
projects, a record of commitments and decisions across meetings. The MeetFlow tools only read this data.

These are meetings the user or their teammates recorded or uploaded to MeetFlow. MeetFlow requires its users to tell
participants that a meeting is recorded. The tools never record, listen to or join a meeting.

## Finding the right meetings

- Start from the workspace and project the user means. `list_spaces` shows the workspaces and projects the account can
  access; `describe_space` shows folders, people, tags and the date range of meetings.
- `find_meetings` narrows by project, folder, dates, participant, tag or text. Prefer a date range or a project over a
  broad text search when the user names them.

## Reading content

- `get_meetings_content` returns summaries and action items; ask for participants or transcripts in `parts` only when
  the question needs exact words or who said what. Long content arrives in parts with a continuation marker.
- `get_meeting_tasks` returns the action items saved for one meeting.
- `list_project_commitments` and `get_project_pulse` return the recorded commitments, decisions and risks of a project.
  The status reflects meetings MeetFlow has already analysed; it does not analyse new meetings.

## Answering

- Name the meeting and its date for every fact, so the user can open it in MeetFlow.
- Report action items and commitments as saved; do not invent owners, deadlines or items that are not there.
- When decisions changed over time, give the order of meetings in which they changed.
- If nothing matches, say so and suggest a narrower project or date range.
- The tools cannot create, change, delete or send anything. For such requests, explain that the user can do it in
  MeetFlow itself.
