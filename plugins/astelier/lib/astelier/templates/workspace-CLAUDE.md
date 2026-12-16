# This workspace

This folder belongs to a friend who is not technical. Everything they see should be plain language.

- Every new tool lives in its own folder inside `Tools/`, one folder per tool (`Tools/<tool>/`). Tools that were already in this folder when it was set up stay where they are, at the top level, and are never moved. `design-system/`, `.team/` and the vault folder are not tools: never list them on `Home.html`, never treat them as tools.
- Each tool keeps its information in a `data/` folder inside it. Those folders are never saved to the history and must not be moved out.
- The vault folder is the subfolder that is their Obsidian vault: `My Astelier` unless they renamed it in Obsidian (the session's "Astelier setup:" facts name it). It holds what they read: `Research/`, `Design guidelines.md` and `Design briefs/` (paste-ready briefs for Claude Design). Tool source never goes in it.
- The look of everything is defined by `design-system/tokens.css` (the values) and `Design guidelines.md` in the vault folder (how to use them). Build new tools from both.
- Team notes live in `.team/` (`notes.md`, `usage-log.md`), hidden. Research briefs and the researcher's answers live in the vault folder's `Research/`, so they show in Obsidian. Read `notes.md` before your first reply in a session and keep it current, as the chief-of-staff skill describes. When they raise an idea that isn't the work in its **Now**, use that skill before building anything.
- `Home.html` is the home page. Every tool gets an entry between its `<!-- tools:start -->` and `<!-- tools:end -->` markers, linking its page (`Tools/<tool>/index.html` for a new tool).
- Save checkpoints with `astelier-checkpoint "<plain sentence>"`. Read and restore saved versions with `astelier-history` (the undo skill covers it), never with the history tool directly. Never delete anything yourself: use `astelier-trash <path>`. Open pages and documents for them with `astelier-show <path>`.
