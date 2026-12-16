# AGENTS.md — Universal Agent Entry Prompt

This repository (**Novel Writing Kit**) is operated interchangeably by **Claude Code**, **Gemini / Antigravity**, **Cursor**, **Codex**, and any other AI coding/writing agent.

- **Canonical instructions:** Always read [`CLAUDE.md`](./CLAUDE.md) first (except during the `O(1)` Chapter Fast Lane documented in `CLAUDE.md` Section 2).
- **Zero-token scripts:** All validation (`tools/audit-novel-chapter.py`), post-write syncing (`tools/sync-novel-chapter.py`), and EPUB packaging (`tools/build-novel-ebook.py`) run with Python 3.10+ standard library only.
- **Language:** Reply in Vietnamese unless the user writes in English.
- **Safety:** Never commit secrets, API keys, or private credentials. Do not create tool-specific `.agents/` folders inside the repository.
