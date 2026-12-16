---
name: design-system
description: Use when building or restyling a tool, when the friend wants one tool to look different from the rest, when they want something changed across all their tools, or when a staff meeting reviews which tool-level looks to adopt.
---

# Their design system

Their look lives in two places: `design-system/tokens.css` (the values) and `Design guidelines.md` in the vault folder (how to use them; the vault folder is `My Astelier` unless the setup facts' "Vault:" names another). Every new tool is built from these files, and the design-first step passes the tokens and guidelines into each new design (or design brief), so every design starts from them too. Keep every existing variable name (tools depend on them) and the "Chosen at setup:" line in the guidelines (setup reads it).

## Applying it to a tool

- Every tool page links the tokens (`../../design-system/tokens.css` from `Tools/<tool>/`; `../design-system/tokens.css` from a tool that was already at the top level when the folder was set up) and follows `Design guidelines.md`.
- Use the variables (`var(--color-accent)`, `var(--space-4)`), never literal colors, fonts or sizes the tokens already cover.
- A new design, or a design brief, includes the look: the values from `tokens.css` and the rules from `Design guidelines.md`.

## One tool, its own look

When they want a tool to look different ("make the plant log green"), the difference stays in that tool. At the top of the tool's own styles, override only the variables that change, with a comment saying why in their words:

```css
/* The plant log's own look: "greener, like the plants" */
:root { --color-accent: #3d6b57; }
```

Never edit `design-system/` or the guidelines for one tool's request.

## Changing it for every tool

A change they ask for across all their tools ("use that green everywhere") is an adoption (below), done straight away. A whole new mood, type feel or density goes through the welcome skill's look step.

## Candidates for adoption (staff meetings)

Before a staff meeting, look through each tool's own styles for design-system variables it overrides and for colors or fonts it sets directly instead of through a variable (sizes and spacing set directly are layout, not look). Each one is a **candidate**, and the friend decides: adopt it for every tool, or keep it in its tool. Recommend adopting when two or more tools share it or they said they'd like it everywhere; otherwise recommend keeping it in the tool. Name each in plain words: what it is, which tools use it, and what adopting it would change for the others. At most three per meeting, the most used first.

## Adopting (after they say yes)

1. Change the value in `tokens.css`, or add a new variable with a clear name when it's a new kind of thing. Keep every existing name.
2. Add a line to `Design guidelines.md`: `Adopted <date>: <what, in plain words>, from <tool>.`
3. Remove the now-matching override from the tools that had it, so they follow the design system again.
4. Show the result (the home page and one affected tool, where each opens: the building-tools skill's "Showing it"), then save a version: `astelier-checkpoint "Added <what> to your look"`.
