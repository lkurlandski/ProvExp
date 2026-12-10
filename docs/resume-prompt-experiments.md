# Resume (experiments track): nothing running; the next experiment is the user's choice

Written 2026-12-10 (session 127; replaces session 126's prompt, archived as `docs/archive/resume-prompt-experiments-2026-12-10-s126.md`). Self-contained: only
`CLAUDE.md` (loaded automatically) needs reading first. Background, when needed: `pipeline/README.md` (which step
produces which result), `docs/scaleup-protocol.md`. The writing track (`docs/resume-prompt-writing.md`) is under way in
other sessions: check `git status` and the log first.

## Where things stand

Every experiment the paper reports has been run. Session 127 ran the last missing one, the toolkit attacks on the
expert set: 0 of 161 evaded; Appendix E and 6.2 have it. No job is pending.

That run was made on the local server (gcis-mkwics-rl), with a small file store built from the local EMBER binaries:
`FILE_STORE=$PWD/artifacts/scaleup/diag/s127/files.sqlite` holds the evaluation set's 1,000 malware and donor set 1,
which is enough to run any toolkit `main` job here. Its outputs (`5-attacks/toolkit/main/expert-set`,
`6-results/tables`) are not on tigris: copy them there before rebuilding the tables on tigris. Tigris's checkout was at
d36e7e9 (session 119); its `src/` and `pipeline/` scripts equaled local `main`'s in session 127. The cluster was going
under maintenance: ask the user whether it is back before connecting.

## What could come next (do not start either without the user)

- Reducing the price of the guarantee (`docs/experiments-to-reconsider.md`, 5.4).
- The next round of reruns (the list at the end of `docs/scaleup-protocol.md`).

Both, and the notes on known loose ends, are in `docs/archive/resume-prompt-experiments-2026-12-04-s115.md` (sections 3
and 5); the working rules for the cluster are in the archived session-126 prompt, section 5. The ERDALT port appendix is
deferred; do not raise it.
