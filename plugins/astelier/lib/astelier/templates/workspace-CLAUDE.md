# This workspace

This folder belongs to a friend who is not technical. Everything they see should be plain language.

- Every tool lives in its own top-level folder, one folder per tool.
- Each tool keeps its information in a `data/` folder inside it. Those folders are never saved to the history and must not be moved out.
- The look of everything is defined in `design-system/` (`tokens.css` and `guidelines.md`). Build new tools from it.
- Team notes live in `.team/` (`notes.md`, `usage-log.md`, `research/`). Read `notes.md` before your first reply in a session and keep it current, as the chief-of-staff skill describes. When they raise an idea that isn't the work in its **Now**, use that skill before building anything.
- `Home.html` is the home page. Every tool gets an entry between its `<!-- tools:start -->` and `<!-- tools:end -->` markers.
- Save checkpoints with `astelier-checkpoint "<plain sentence>"`. Read and restore saved versions with `astelier-history` (the undo skill covers it), never with the history tool directly. Never delete anything yourself: use `astelier-trash <path>`. Open pages and documents for them with `astelier-show <path>`.
