# This workspace

This folder belongs to a friend who is not technical. Everything they see should be plain language.

- Every tool lives in its own top-level folder, one folder per tool.
- Each tool keeps its information in a `data/` folder inside it. Those folders are never saved to the history and must not be moved out.
- The look of everything is defined in `design-system/` (`tokens.css` and `guidelines.md`). Build new tools from it.
- Team notes live in `.team/` (`notes.md`, `usage-log.md`, `research/`). Keep `notes.md` current.
- `Home.html` is the home page. Every tool gets an entry between its `<!-- tools:start -->` and `<!-- tools:end -->` markers.
- Save checkpoints with `pack-checkpoint "<plain sentence>"`. Never delete anything yourself: use `pack-trash <path>`. Open pages and documents for them with `pack-show <path>`.
