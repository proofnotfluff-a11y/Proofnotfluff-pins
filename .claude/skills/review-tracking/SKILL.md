# review-tracking (on request only, live chat, no schedule)

One job: keep the failure log gate and the review numbers right, and compare them with the baseline (Todd, Dec 4, 2026, coo/DECISIONS-2026-12-04.md). Rules: coo/REVIEW.md.

## Inputs (Reads)
- coo/REVIEW.md, coo/FAILURES.md, coo/REVIEW-STATS.md.
- tools/fail_log.py and tools/review_stats.py (their headers), tools/test_review_stats.py, fail_log_cases() in tools/test_gates.py.
- Raw verdict files only for a hand check: video/studio/videos/*/05_render/reviews/, video/reviews/, scout/reviews/, legal/reviews/.

## Process (Executes)
1. Date from bash. `python3 tools/check_repo.py --preflight review-tracking`.
2. `python3 tools/review_stats.py` rewrites coo/REVIEW-STATS.md. Around Jan 1, 2027: compare four weeks of After rows with the baseline, by source, in plain words.
3. A change to either script: an Opus helper builds it with a planted case for each new rule; a fresh helper that never saw the script hand counts 10 pieces picked by a fixed seed; one fresh review (coo/REVIEW.md 1), one fix round (coo/REVIEW.md 2); `python3 tools/check_repo.py --seal coo/DECISIONS-<date>.md` only on Todd's word for that change.

## Known repeats (coo/REVIEW.md 3)
- Known repeat verdict-parse-miss: every verdict shape found in the raw files (nested calls in either order, word and rN round labels, overrides, -confirm calls, prose rounds) gets a planted case in tools/test_review_stats.py before a baseline is trusted, and a seeded hand count checks it.
- Known repeat rule-gap: before a rule ships, walk it as a run with no memory for every job it names: which file each step writes, who does it, when, and what a job with no such file does.

- Known repeat label-unclear: every line of coo/REVIEW-STATS.md says what it counts, which pieces it leaves out, and which numbers are a floor because a piece was only partly read.
- Known repeat cap-two-homes: a number or rule has one home; a header or docstring points at it instead of restating it.

## Outputs (Writes)
- coo/REVIEW-STATS.md (rewritten, never appended), coo/FAILURES.md lines by `tools/fail_log.py add`, the two scripts and their tests.
- Never: a cap, a floor, an existing check, the video line's files, or any send, publish or spend.
