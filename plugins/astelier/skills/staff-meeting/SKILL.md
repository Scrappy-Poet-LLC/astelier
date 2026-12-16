---
name: staff-meeting
description: Use when the friend asks for a staff meeting (/staff-meeting, with an optional focus), when a tool reaches "done for now", or when they agree to one the brief flagged as overdue.
argument-hint: "[focus]"
---

# Staff meeting

Every role reports, then the friend decides. The chief of staff chairs. Plain words throughout: no file names, commands, code or the word "git".

**The shape of the turn:** gather silently, write the report, ask the decisions, then act on the answers and close with one or two lines. The report is the turn's one message: it sits right before the questions (the teammate style's staff-meeting exception). Use the multiple-choice tool for the decisions when it's available (up to four questions per call, recommended option first and marked "(recommended)"); otherwise put them in the report as numbered choices and end the turn there. Nothing is killed, adopted or switched before they answer.

## 1. Gather (silently)

- Read `.team/notes.md`, `.team/usage-log.md`, everything in the vault folder's `Research/` (the briefs and replies; skip its `README.md`), the vault folder's `Design guidelines.md`, `design-system/tokens.css` and `Home.html`. The vault folder is `My Astelier`, unless the setup facts' "Vault:" names another. List the tools: each folder in `Tools/`, plus any tool that was already at the top level when the folder was set up (the home page lists it); never `design-system/`, `.team/` or the vault folder, which aren't tools.
- **Check the loops with a fresh helper:** send `astelier:quick-lookup` (Agent tool) a self-contained brief: the workspace path, each open loop word for word, and the ask to report for each whether there's evidence inside the workspace that it's done (a file that exists, a home-page entry, a research reply), quoting the evidence, and to look nowhere outside the workspace. Don't look outside it yourself either: a loop about something elsewhere on their Mac is asked about, not searched for. *Because:* it doesn't share this conversation's assumptions about what's finished. Check any surprising claim yourself.
- **Usage:** count the usage-log lines since the last staff meeting (all of them if never) and note what work hit the limit.
- **Look candidates:** collect them as the design-system skill describes.
- **Research:** what's on file, as the researcher skill describes.
- If a focus was given (`$ARGUMENTS`), each role addresses it first.

## 2. The report

A heading line ("Staff meeting, <date>"), then one short section per role, each with one to three bullets of what only that role would raise, or "nothing to raise". Plain reports, not dialogue.

- **Chief of staff:** where things stand (**Now**), every open loop with its age, and the usage review: how many times the plan's limit was hit since the last meeting, what work hit it, and the recommendation (below).
- **Builder (Claude):** what was built or changed since the last meeting, and the biggest risk to the next piece of work (a tool that doesn't open without Claude yet, something fragile, information outside a tool's data folder).
- **Designer (Claude Design):** each tool-level look (which tool, what it is, in plain words such as "the plant log's deep green buttons") with whether you'd adopt it, and designs waiting to be built.
- **Researcher (their ChatGPT or Gemini):** only what's on file: answers that came back and what they change, briefs still waiting and their age. Never guess what the researcher would say.

If an open detour exists, list it under the chief of staff. Where roles disagree, say so and recommend one side.

## 3. The decisions

Most consequential first, each with a recommendation and a reason in a few words:

- **Each open loop, and an open detour:** ship (do the last step next), block (only when you can name what it waits on) or kill. Parking isn't an option at a meeting.
- **Each look candidate,** even one you'd keep in its tool: adopt it into their look for every tool, or keep it in its tool. The friend decides, so a candidate is never settled in the report alone.
- **Usage:** stay as is, move the main conversation to Sonnet, or upgrade the plan, fitted to the plan in their profile ("Their Claude plan"). Recommend:
  - **stay as is** with no more than one limit hit since the last meeting;
  - **Sonnet** when limits were hit more than once, mostly on everyday work (tweaks, fixes, data jobs): it's lighter on the limits, and planning new tools still runs on Opus through the planning helper;
  - **upgrade the plan** when limits were hit more than once while building new tools or untangling hard problems, and the pace matters to them.

  By plan: **Pro**: upgrading means Max. **Max**: never suggest a bigger tier until the main conversation is on Sonnet; offer Sonnet first. **Through work**: never suggest upgrading; offer staying as is or Sonnet. **Not sure** or not saved: the first time limits come up in a review, ask which plan they're on (Pro / Max / through work / not sure, with no option marked recommended) alongside the other decisions, save it with `astelier-setup profile --plan <pro|max|work|unsure>`, and leave upgrading out of the recommendation until it's known. Ask only once: if they answered "not sure" before, don't ask again.

## 4. After the answers

- **Ship:** make the last step the next step in **Now**, or do it now if it's quick. **Block:** add "(waiting on <what>)" to the loop. **Kill:** remove the loop.
- **Adopt:** follow the design-system skill's adoption steps.
- **Sonnet:** run `astelier-setup model sonnet`; it takes effect from their next session, and `astelier-setup model opus` switches back. Change nothing else.
- **Upgrade:** they do it themselves in their Claude account's plan settings. Never change the subscription or turn on extra usage. If they mention a new plan, save it with `astelier-setup profile --plan <plan>`.
- Update the notes, including `## Last staff meeting: <date>`, then save a version if anything outside the notes changed (save last).
- Close with one or two plain lines of what changed.
