# Review stats (tools/review_stats.py; rewritten each run, cutoff 2026-12-04)

A piece counts in the week (Mon to Sun, Chicago) of its first verdict. A verdict passes only if every call in it passes.
Fix rounds = verdicts after the first, including a re-check after a pass (Todd's wording, coo/DECISIONS-2026-12-04.md). Legal CLEARED WITH FIXES counts as a pass (9 of the 18 baseline first-try passes are legal, 7 with that wording). A call with no at or date takes the git date its file was added.
Kinds seen twice (fail_log.py repeats, log and archive): verdict-parse-miss 4x, label-unclear 3x, rule-gap 3x, cap-two-homes 2x

## Baseline: before 2026-12-04

| week (Mon) | pieces | first-try pass | avg fix rounds | second fails | usage per piece | vague findings sent back |
|---|---|---|---|---|---|---|
| 2026-10-05 | 7 | 0 of 7 (0%) | 0.43 | 0 | not measured (7 pieces) | not recorded before Dec 4 |
| 2026-10-19 | 13 | 7 of 13 (54%) | 0.23 | 2 | not measured (13 pieces) | not recorded before Dec 4 |
| 2026-10-26 | 24 | 10 of 24 (42%) | 0.96 | 4 | not measured (24 pieces) | not recorded before Dec 4 |
| 2026-11-02 | 13 | 0 of 13 (0%) | 3.46 | 9 | not measured (13 pieces) | not recorded before Dec 4 |
| 2026-11-09 | 7 | 1 of 7 (14%) | 2.43 | 6 | not measured (7 pieces) | not recorded before Dec 4 |
| 2026-11-16 | 3 | 0 of 3 (0%) | 2.33 | 1 | not measured (3 pieces) | not recorded before Dec 4 |
| 2026-11-23 | 5 | 0 of 5 (0%) | 2.00 | 4 | not measured (5 pieces) | not recorded before Dec 4 |
| 2026-11-30 | 2 | 0 of 2 (0%) | 2.50 | 1 | not measured (2 pieces) | not recorded before Dec 4 |
| total | 74 | 18 of 74 (24%) | 1.53 | 27 | not measured (74 pieces) | not recorded before Dec 4 |

## After: from 2026-12-04

| week (Mon) | pieces | first-try pass | avg fix rounds | second fails | usage per piece | vague findings sent back |
|---|---|---|---|---|---|---|
| total | 0 | none | none | 0 | none | 0 |

## By source (totals)

| source | pieces | first-try pass | avg fix rounds | second fails | usage per piece | vague findings sent back |
|---|---|---|---|---|---|---|
| baseline: video lessons | 45 | 9 of 45 (20%) | 2.20 | 21 | not measured (45 pieces) | not recorded before Dec 4 |
| baseline: video trials and video/reviews | 3 | 0 of 3 (0%) | 2.00 | 3 | not measured (3 pieces) | not recorded before Dec 4 |
| baseline: scout | 8 | 0 of 8 (0%) | 0.12 | 1 | not measured (8 pieces) | not recorded before Dec 4 |
| baseline: legal | 18 | 9 of 18 (50%) | 0.39 | 2 | not measured (18 pieces) | not recorded before Dec 4 |
| after: every source | 0 | none | none | 0 | none | 0 |

## Sources (<lesson>:<file> is video/studio/videos/<lesson>/05_render/reviews/<file>)

- video lessons: 469 files, 45 pieces, 144 verdicts, 2026-10-28 to 2026-12-01
- video trials and video/reviews: 20 files, 3 pieces, 9 verdicts, 2026-10-27 to 2026-11-15
- scout: 8 files, 8 pieces, 9 verdicts, 2026-10-23 to 2026-10-26
- legal: 21 files, 18 pieces, 25 verdicts, 2026-10-06 to 2026-11-24
- Not a fresh model reviewer, left out: 9 no reviewer, not a prompts/ gate (code). Same call stored twice, counted once: 35
- Outside model (Kimi) reviewer calls counted: 4
- Overruled by Todd (each stays a FAIL): 4: 2026-10-28-first-reply:facts-captions.json; 2026-11-01-same-visit-close:render-critic.json; 2026-11-17-after-hours-robot:compare.json; 2026-12-05-wrong-house:viewer.json
- Not checked (12): 2026-11-16-price-list-quote:{buyer.json, facts-captions.json, facts.json, golden.json, render-critic.json, send.json} (round fields contradict each other); 2026-11-18-lsa-max-bid:{facts-captions.json, send.json, story.json} (round fields contradict each other); legal/reviews/{2026-10-22-b2b-contact-storage.md, 2026-10-24-cold-email-ad-label.md, 2026-10-24-owner-rung-libraries.md} (no verdict word read as pass or fail)
- Counted from part of their files, so their fix rounds are a floor: 2026-11-16-price-list-quote (3 of 9 files); 2026-11-18-lsa-max-bid (4 of 7 files)
- Not verdict files: coo/reviews/ (business reviews); qa/ (leads QA by code); verify/ (flow checks by code); seo/RESULTS.md, coo/DECISIONS-*.md (prose about verdicts)
- Usage: no file holds Claude tokens per review (coo/USAGE.md counts runs; kimi/, video/watch/ hold other vendors')
