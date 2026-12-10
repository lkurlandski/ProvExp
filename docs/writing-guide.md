# Writing guide

Read the accepted passages, then write like them. This page describes taste and is not a checklist:
a draft can satisfy every line and still be bad. Keep it to one page. Replace lines rather than
adding them.

## Accepted passages

- **3.1 and 3.2** (`_d_framework.tex`): formal writing. Objects are defined in order, each symbol in
  the clause that introduces it.
- **Section 4** (`_d2_detectors.tex`): short and continuous; each paragraph picks up from the last.
- **Section 5's lead and 5.1** (`_e_instances.tex`): domain background, told by what things are for.
- **Section 7** (`_g_related_work.tex`): each cited work's role is visible in its own sentence.
- The user's own papers, `papers/kurlandski2027dont.pdf` and `papers/kurlandski2022impact.pdf`.

Two examples:

> In other words, no sequence of edits in the threat model, however long, lowers the detector's
> score on an input of the population, whatever the attacker knows about the detector. The corollary
> follows from Proposition 2, and Appendix C gives the full proof. (Section 4)

> The task we consider is static malware detection on Windows, where a classifier decides whether an
> executable file is malicious without running it. Windows executables use the Portable Executable
> (PE) format. A PE file starts with headers, which describe the rest of the file and hold what the
> operating system needs to load the program. (Section 5)

## What they have in common

- **The point is settled before the prose.** Know what the passage gives the reader and why they
  need it there. When rewording keeps failing, this is usually the problem.
- **Explanation goes where a careful reader would stop**, and nowhere else. A conclusion comes with
  its reason.
- **Plain and literal.** "We" do things, with ordinary verbs. One name per thing. Names of methods
  rather than authors.
- **It flows.** Short claims are folded into the sentences they belong to. Paragraphs are full, and
  colons are few.
- **It is for the paper's reader**, not an answer to a comment, a reviewer, or our own past
  protocol.
- **Our contribution is stated with conviction**, and cited work in its authors' own terms, checked
  against `papers/`.

## Revising with the user

- Start from the sentences on the page and change what each comment names. Check that every comment
  is answered.
- Fix an instance because it reads badly there, not because it matches a pattern flagged elsewhere.
- Show old and new, after reading the rendered PDF text.
