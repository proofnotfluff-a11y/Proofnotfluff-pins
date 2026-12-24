# Review findings and the failure log

Todd, Dec 4, 2026: implement "make the reviewer specific" and "log the repeat failures" (coo/DECISIONS-2026-12-04.md). This file is the one home for these rules; a SKILL links here and never copies it. Only Todd changes it. Who reviews, each gate's bar and each SKILL's fix-round limit stay as they are.

Scope: none of this binds the video line yet (video-studio, video-lab, story-desk, kimi-jobs, video/studio/), because Todd's call on video-line changes is open (coo/HANDOFF.md). That line keeps its own log, video/studio/LEARNINGS.md. Its past verdicts are still counted in coo/REVIEW-STATS.md, as a separate source.

## 0. Drafts, small edits, reading (Todd, Dec 23, 2026: coo/DECISIONS-2026-12-23.md)
- A draft only Todd will see for now: the code checks, one fresh reviewer where the SKILL asks for a review, one fix round, the code checks again, then it goes to him with the open notes listed and anything still wrong marked FAIL.
- The run makes a small edit itself (three files or fewer, nothing to design). A review its SKILL names still runs. It reads only the lines a step needs, except where the constitution or a SKILL says in full.
- Unchanged: a SKILL that names more reviewers (the radar's three), every gate a SKILL names for anything a buyer or reader sees, anything sent in Todd's name, any fact, the Legal desk and the video line.

## 1. Every finding is specific (the reviewer)
- Every score under 4.5, every FAIL and every fix a reviewer asks for gives four things: the spot (exact file and line, page and element, or timestamp), what is wrong there, what a 5 looks like, and the exact rewrite.
- The run puts this line in every reviewer's brief: "For anything under 4.5 or any FAIL give the exact spot, what is wrong there, what a 5 looks like, and the exact rewrite."
- A finding missing any of the four is vague. The run sends it back to the same reviewer once, for the missing parts only, and writes `Sent back for specifics: <number of findings sent back>` in that review's verdict file: scout/reviews/<slug>.json (as a "note" field in that review entry holding the same words), legal/reviews/<file>.md, or launches/<slug>.md. A job with no verdict file (question-pages, trades-news, permit-ingestion) writes it in its seo/RESULTS.md line; tools/review_stats.py does not count those jobs yet. Still vague after the send-back: the finding stands, and its log line says "vague" in the spot field.

## 2. Root cause before the fix round (the run that builds)
- Every finding gets one line in coo/FAILURES.md, by code: before the fix round when there is one, else when the verdict is saved:
  `python3 tools/fail_log.py add --date <YYYY-MM-DD> --job <skill> --piece "<slug or page>" --criterion "<gate or point>" --score <1 to 5, or lower-case fail, blocker or note> --spot "<spot>" --cause "<root cause>" --fix "<fix>" --kind <slug>`
- Root cause is one line on why it happened upstream (the template, the SKILL, the data, a missing check), not the patch. Kind is a short slug for the type of mistake, such as stale-source-date; reuse one that fits (`python3 tools/fail_log.py repeats` lists them). A spot of -, none or n/a is refused. Then fix.

## 3. A kind seen twice
- When `fail_log.py repeats` or the preflight's fail-log line shows a kind seen twice that no contract names, the run that wrote the second line adds, before its fix round, one line to that job's SKILL: "Known repeat <kind>: <the rule that prevents it>". If the SKILL would pass 5,120 bytes, the line goes in .claude/skills/<job>/REPEATS.md and the SKILL names that file.
- If the kind has one right answer it should become a code check, but gate files are sealed: the run does not edit a gate. It puts one line in its report for Todd asking for that check (Foundational 11).
- The check_repo.py fail-log check fails on a bad line, an em or en dash, or a log over its cap, and flags a kind seen twice that no file under .claude/skills/, video/studio/ or coo/constitution/ names with "Known repeat <kind>".

## 4. The log and the numbers
- The cap is CAP in tools/fail_log.py. `add` moves the oldest lines word for word to archive/coo-FAILURES.md when the log is over it. Only code reads the archive.
- Usage: a review record carries a real token count only where the run can read one (for example a "usage" block an outside model returns); never a guess. Today no run here can read Claude's own count, so usage per piece prints "not measured".
- `python3 tools/review_stats.py` rewrites coo/REVIEW-STATS.md: pieces reviewed, first-try passes, fix rounds, second fails and usage per piece, per week (Monday to Sunday, Central), against the baseline before Dec 4. A live chat runs it (.claude/skills/review-tracking/SKILL.md); no scheduled job does until Todd says so.
