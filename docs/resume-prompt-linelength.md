# Resume: line length of the code

**Task:** wrap the existing `.py` and `.sh` at 100 characters without changing what any of it does.
The user reads and edits in a terminal. The `.md` and `.tex` files are done, and `CLAUDE.md` has the
rule for new material. The limit is a preference: leave a line long if breaking it would make it
worse.

**First step:** review the code and write a plan. Change nothing until the user approves it. The
plan covers the points under "To decide", the order of work, and how each commit is checked.

## Scope

In: `src/`, `pipeline/`, `tests/`. Out: `tests/reference/` (never edited), `third_party/`, and
`run/` (the pilot's history). The plan should say whether to include `maketex.sh` and the scripts in
`docs/reviews/process/`.

Lines over 100 characters on 2026-12-10:

| | Code | Comments on their own line | Docstrings | Code with a trailing comment |
|---|---|---|---|---|
| `src/*.py` | 583 | 361 | 799 | 36 |
| `pipeline/*.py` | 861 | 122 | 663 | 38 |
| `tests/*.py` | 165 | 32 | 78 | 38 |
| `pipeline/*.sh` | 61 | 331 | | |

So about 2,000 of the 3,776 Python lines, and most of the shell lines, are comments and docstrings.

## Hazards

- **`ruff format` rewrites far more than long lines.** At 100 columns it would reformat 99 of the
  115 files in these directories.
- **Some docstrings are used at run time.** Scripts pass `__doc__`, or
  `__doc__.split("\n\n")[0]` or `[1]`, to `ArgumentParser`. Find them with `grep -rn __doc__`, and
  keep the blank lines between paragraphs.
- **Strings.** Splitting a long string must keep its value, spaces included. Watch f-strings, and
  triple-quoted strings that are data.
- **Docstring layout.** Google-style `Args:` sections, lists, tables and examples cannot be refilled
  as plain paragraphs.
- **Shell.** A line broken inside quotes, a heredoc or a comment, or with a space after the `\`,
  can change the command and still pass `bash -n`. Header comments hold lists and usage lines.
- **Running jobs.** Never edit a script while `bash` runs it. Before starting, ask the user whether
  any jobs are running or queued on this machine or the cluster.

## Checks to consider

- Python: compare `ast.dump` of each file before and after, with whitespace in docstrings
  normalized. Splitting a plain string into adjacent literals leaves the tree the same. F-strings
  may need a closer look.
- Shell: `bash -n`, plus a comparison of the commands before and after with comments removed and
  continuation lines joined. Read every changed line that is not a comment.
- `ruff check`, `mypy` and the tests, as in `CLAUDE.md`. If the syntax trees match,
  `pipeline/setup/identity_check.sh` (about 10 minutes) may be unnecessary for Python. Say which in
  the plan.

## To decide

1. Wrap only the long lines (recommended: a small diff), or adopt `ruff format` for everything.
2. Whether to do comments and docstrings first, as a separate commit, since they are the safest.
3. `ruff.toml` still says `line-length = 120`. Set it to 100. Its lint rules do not enforce length,
   so decide whether to add `E501`. Since the limit is a preference, probably not.

Commit in pieces, with no other changes in them. When everything is done, delete this file.
