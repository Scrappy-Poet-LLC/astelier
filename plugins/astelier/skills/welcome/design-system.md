# The personal design system

Three files: `design-system/tokens.css` and `design-system/sample.html` in the workspace, and `Design guidelines.md` in the vault folder (`My Astelier`), where they can read it in Obsidian. Every tool links `tokens.css` and follows the guidelines; Claude Design reads both. Keep every variable name below: existing tools depend on them.

## Values for each answer

Color mood (`--color-background`, `--color-surface`, `--color-text`, `--color-muted`, `--color-accent`):

| Mood | background | surface | text | muted | accent |
|---|---|---|---|---|---|
| warm | `#faf6f0` | `#fffdf9` | `#2b2420` | `#73675d` | `#b8582f` |
| cool | `#f4f7fa` | `#ffffff` | `#1c2430` | `#5f6b7a` | `#2f6fed` |
| calm neutral | `#f7f7f5` | `#ffffff` | `#222222` | `#666666` | `#3d6b57` |
| bold | `#fffef8` | `#ffffff` | `#111111` | `#5c5c5c` | `#d7261e` |

Type feel (`--font-body`, `--font-heading`):

| Feel | body | heading |
|---|---|---|
| clean | `-apple-system, "Helvetica Neue", Arial, sans-serif` | same as body |
| classic | `"Iowan Old Style", Georgia, serif` | same as body |
| friendly | `ui-rounded, "SF Pro Rounded", -apple-system, sans-serif` | same as body |

Density (`--space-1` … `--space-6`, `--radius`, `--text-base`):

| Density | space-1 | space-2 | space-3 | space-4 | space-6 | radius | text-base |
|---|---|---|---|---|---|---|---|
| roomy | `0.375rem` | `0.75rem` | `1rem` | `1.5rem` | `3rem` | `0.75rem` | `1.0625rem` |
| balanced | `0.25rem` | `0.5rem` | `0.75rem` | `1rem` | `2rem` | `0.5rem` | `1rem` |
| compact | `0.125rem` | `0.375rem` | `0.5rem` | `0.75rem` | `1.5rem` | `0.375rem` | `0.9375rem` |

An answer in their own words ("earthy greens", "like a magazine") gets values in the same spirit, with text that stays easy to read on the background.

## tokens.css

```css
:root {
  --color-background: <background>;
  --color-surface: <surface>;
  --color-text: <text>;
  --color-muted: <muted>;
  --color-accent: <accent>;
  --font-body: <body>;
  --font-heading: <heading>;
  --text-sm: 0.875rem;
  --text-base: <text-base>;
  --text-lg: 1.25rem;
  --text-xl: 1.75rem;
  --space-1: <space-1>;
  --space-2: <space-2>;
  --space-3: <space-3>;
  --space-4: <space-4>;
  --space-6: <space-6>;
  --radius: <radius>;
}
```

## Design guidelines.md

```markdown
# Design guidelines

Chosen at setup: <mood> colors, <feel> type, <density> layout.

- Build every screen from the values in tokens.css; don't add new colors or fonts without a reason.
- Background for the page, surface for cards and panels, accent only for the one main action on a screen.
- Headings use the heading font; everything else uses the body font.
- Spacing comes from the space scale; corners use the radius.
- A tool may vary from this look; keep those differences inside the tool.
```

## sample.html

One screen that shows the look: a page title, a short paragraph, a card with a heading, a line of muted text and an accent button. It links `tokens.css` (same folder), uses only those variables, and has no scripts, so it opens in the Browser pane.
