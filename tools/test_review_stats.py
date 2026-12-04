#!/usr/bin/env python3
"""Planted cases for tools/review_stats.py (Todd, Dec 4, 2026: track whether the review rules change anything).
Every case runs on fixtures in a temp folder, never the real verdict files. check_repo.py runs this file as its
review-stats check. A wrong case exits 1: tell Todd, never edit the script or this file to clear it.

Usage: python3 tools/test_review_stats.py
"""
import contextlib, io, json, os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_stats as R  # noqa: E402

results = []


def case(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def put(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(obj if isinstance(obj, str) else json.dumps(obj))


def call(gate, ok, at, **kw):
    return dict(gate=gate, reviewer=kw.pop("reviewer", "fresh opus agent"), round=0, at=at, **{"pass": ok}, **kw)


def lesson(root, slug, files):
    for rel, obj in files.items():
        put(root, f"video/studio/videos/{slug}/05_render/reviews/{rel}", obj)


def build(root):
    for g in ("facts", "design", "render-critic"):
        put(root, f"video/studio/prompts/{g}.md", "fresh opus agent\n")
    t = "2026-11-10T{}:00:00-06:00"
    lesson(root, "first-try", {"facts.json": call("facts", True, t.format(10)), "design.json": call("design", True, t.format(10)),
                               "copy.json": {"gate": "copy", "pass": False, "at": t.format(9), "stats": {}}})
    lesson(root, "one-fix", {"r0/facts.json": call("facts", False, t.format(9)), "facts.json": call("facts", True, t.format(12)),
                             "design.json": call("design", True, t.format(9))})
    lesson(root, "two-fails", {"facts-round0.json": call("facts", False, t.format(9)), "r1/facts.json": call("facts", False, t.format(11)),
                               "facts.json": call("facts", True, t.format(13))})
    lesson(root, "one-gate-fails", {"facts.json": call("facts", True, t.format(9)), "design.json": call("design", False, t.format(9))})
    lesson(root, "nested", {"facts.json": dict(call("facts", True, t.format(12)), earlier=call("facts", False, None))})
    lesson(root, "code-only-fail", {"facts.json": call("facts", True, t.format(9)),
                                    "story.json": call("story", False, t.format(9), reviewer="anim.py storycarry: carry true")})
    lesson(root, "override-confirm", {
        "facts-captions-round0.json": call("facts-captions", False, "2026-10-28T18:35:00-05:00"),
        "facts.json": call("facts", True, "2026-10-28T23:15:44-05:00"),
        "render-critic.json": dict(call("render-critic", False, "2026-10-28T23:20:00-05:00"), round=1,
                                   override={"by": "Todd", "said": "go", "at": "2026-10-29T10:32:09-05:00"}),
        "render-critic-confirm.json": dict(call("render-critic", True, "2026-10-28T23:51:00-05:00"), round="confirm"),
        "facts-captions.json": dict(call("facts-captions", True, "2026-10-29T10:57:13-05:00"), round="delta-ai-line",
                                    prior=dict(call("facts-captions", True, "2026-10-28T23:15:26-05:00"), round=1))})
    lesson(root, "lone-round", {"design.json": dict(call("design", True, t.format(9)), round=1), "facts.json": call("facts", True, t.format(9))})
    lesson(root, "code-on-top", {"story.json": dict(call("story", True, t.format(15), reviewer="anim.py storycarry"), round=2,
                                                    earlier=dict(call("story", False, t.format(9)), round=1))})
    lesson(root, "kimi", {"facts.json": call("facts", True, t.format(9), reviewer="kimi k3.1-pro")})
    lesson(root, "no-pass", {"facts.json": {"gate": "facts", "at": t.format(9), "reviewer": "fresh opus agent"}})
    lesson(root, "sunday-11pm", {"facts.json": call("facts", True, "2026-11-29T23:00:00-06:00")})
    lesson(root, "monday-1am", {"facts.json": call("facts", True, "2026-11-30T01:00:00-06:00")})
    lesson(root, "sunday-utc", {"facts.json": call("facts", True, "2026-11-30T05:30:00Z")})
    lesson(root, "after-sent-back", {"facts.json": call("facts", False, "2026-12-04T09:00:00-06:00",
                                                        reasons=["Sent back for specifics: 2 (no spot given)"]),
                                     "r0/facts.json": call("facts", False, "2026-12-04T08:00:00-06:00")})
    lesson(root, "before-cutoff", {"facts.json": call("facts", True, "2026-12-03T23:30:00-06:00")})
    lesson(root, "after-no-number", {"facts.json": call("facts", True, "2026-12-05T09:00:00-06:00",
                                                        reasons=["Sent back for specifics: none given"])})
    put(root, "scout/reviews/after-note.json", {"slug": "after-note", "reviews": [
        {"reviewer": "a", "verdict": "PASS", "round": 1, "date": "2026-12-05",
         "note": "Round 1 vague on pacing. Sent back for specifics: 3, all answered."}]})
    # Newest-first previous lists (the reviewer's case): facts r2 P [r1 F, r0 P]; design r2 P [r1 F, r0 F].
    lesson(root, "newest-first", {
        "facts.json": dict(call("facts", True, t.format(15)), round=2,
                           previous=[dict(call("facts", False, None), round=1), dict(call("facts", True, None), round=0)]),
        "design.json": dict(call("design", True, t.format(15)), round=2,
                            previous=[dict(call("design", False, None), round=1), dict(call("design", False, None), round=0)])})
    lesson(root, "r-labels", {"facts.json": dict(call("facts", True, t.format(15)), round="r12",
                                                 earlier=dict(call("facts", False, None), round="r11")),
                              "design.json": dict(call("design", True, t.format(15)), round=12,
                                                  earlier=dict(call("design", True, None), round=11))})
    lesson(root, "contradict", {"facts.json": dict(call("facts", True, t.format(15)), round=0,
                                                   earlier=[dict(call("facts", True, None), round=1), dict(call("facts", True, None), round=0)]),
                                "design.json": call("design", True, t.format(15))})
    put(root, "scout/reviews/draft-notes.json", {"slug": "draft-notes", "reviews": [
        {"reviewer": "a", "verdict": "PASS WITH NOTES", "round": 1, "date": "2026-11-11", "usage": {"total_tokens": 1200}}]})
    put(root, "scout/reviews/no-usage.json", {"slug": "no-usage", "reviews": [
        {"reviewer": "a", "verdict": "PASS", "round": 1, "date": "2026-11-11"}, {"reviewer": "b", "verdict": "FAIL", "round": 1, "date": "2026-11-11"}]})
    put(root, "scout/reviews/broken.json", "{not json")
    put(root, "legal/reviews/no-verdict.md", "# Install audit\n\nEvery file checked.\n")
    put(root, "video/studio/research/trials/t1/reviews/r0.json", {"round": 0, "at": "2026-11-13", "reviewers": "fresh Opus agents",
                                                                  "code": {"length": "PASS"}, "viewer": {"pass": False}, "facts": {"pass": True}})
    put(root, "video/studio/research/trials/t1/reviews/r1.json", {"round": 1, "at": "2026-11-13", "reviewers": "fresh Opus agents",
                                                                  "viewer": {"pass": True}, "facts": {"pass": True}})
    put(root, "coo/FAILURES.md", "# header\n2026-11-10 | video | x | c | 3 | a.md:1 | r | f | tap-target-small\n"
                                 "2026-11-11 | video | y | c | 3 | a.md:2 | r | f | tap-target-small\n")


def main():
    tmp = tempfile.mkdtemp(prefix="pnf-stats-")
    try:
        build(tmp)
        run, pieces = R.collect(tmp)
        by = {p.id.split(":", 1)[1]: p for p in pieces}
        seq = lambda pid: [v[1] for v in by[pid].verdicts] if pid in by else None
        case("a piece passing first try", seq("first-try") == [True], seq("first-try"))
        oc = "video/studio/videos/override-confirm/05_render/reviews/render-critic.json"
        case("newest-first previous lists read in round order: FAIL, FAIL, PASS", seq("newest-first") == [False, False, True],
             seq("newest-first"))
        case("round labels rN read as round N, not a separate verdict", seq("r-labels") == [False, True], seq("r-labels"))
        case("contradicting round fields put the file under not checked",
             ("video/studio/videos/contradict/05_render/reviews/facts.json", "round fields contradict each other") in run.not_checked
             and seq("contradict") == [True], run.not_checked)
        case("legal: CLEARED WITH FIXES wording is found", bool(R.WITH_FIXES.search(R.legal_line("**Verdict: CLEARED WITH FIXES.**")))
             and bool(R.WITH_FIXES.search(R.legal_line("legal.status: cleared (with fixes, every fix applied)")))
             and not R.WITH_FIXES.search(R.legal_line("legal.status: cleared on the Oct 24 findings")))
        case("a FAIL Todd later overrode stays a FAIL", seq("override-confirm")[:2] == [False, False], seq("override-confirm"))
        case("an override is listed as overruled by Todd", run.overruled == [oc], run.overruled)
        case("a -confirm call is a later, separate verdict", seq("override-confirm") == [False, False, True, True]
             and by["override-confirm"].verdicts[2][2] == [oc.replace(".json", "-confirm.json")], by["override-confirm"].verdicts)
        case("a gate's lone call with round 1 does not add a verdict", seq("lone-round") == [True], seq("lone-round"))
        case("a fresh call nested under a code call still counts", seq("code-on-top") == [False], seq("code-on-top"))
        case("a code check (copy.json) is left out", seq("first-try") == [True] and run.excluded, run.excluded)
        case("a piece with 1 fix round", seq("one-fix") == [False, True], seq("one-fix"))
        case("a piece failing twice counts as a second fail", R.stats([by["two-fails"]], "0")[3] == "1", seq("two-fails"))
        case("a verdict fails when one gate in it fails", seq("one-gate-fails") == [False], seq("one-gate-fails"))
        case("an earlier call nested in a file counts first", seq("nested") == [False, True], seq("nested"))
        case("a reviewer that is a code tool is left out", seq("code-only-fail") == [True], seq("code-only-fail"))
        case("a Kimi call is counted and tallied", seq("kimi") == [True] and run.kimi == 1, run.kimi)
        case("a draft PASS WITH NOTES counts as pass", seq("draft-notes") == [True], seq("draft-notes"))
        case("a round passes only if every reviewer passes", seq("no-usage") == [False], seq("no-usage"))
        u = R.stats([by["draft-notes"], by["no-usage"]], "0")[4]
        case("usage: a missing record shows as not measured, counted, never estimated", u == "1200 tokens (1 of 2 measured)", u)
        u = R.stats([by["no-usage"], by["first-try"]], "0")[4]
        case("usage: none measured prints not measured and the count", u == "not measured (2 pieces)", u)
        nc = {p for p, _ in run.not_checked}
        case("an unparseable verdict-looking file is listed as not checked",
             {"scout/reviews/broken.json", "legal/reviews/no-verdict.md",
              "video/studio/videos/no-pass/05_render/reviews/facts.json"} <= nc, sorted(nc))
        case("a trial round passes only if every reviewer section passes", seq("t1") == [False, True], seq("t1"))
        w = {k: str(R.week_of(by[k].first)) for k in ("sunday-11pm", "monday-1am", "sunday-utc")}
        case("week boundary: Sunday 11 pm Central is the week before", w["sunday-11pm"] == "2026-11-23", w)
        case("week boundary: Monday 1 am Central starts the new week", w["monday-1am"] == "2026-11-30", w)
        case("week boundary: a UTC time is read in Central", w["sunday-utc"] == "2026-11-23", w)
        text, _ = R.render(run, pieces, [("tap-target-small", 2, False)])
        base, after = text.split("## After")[0], text.split("## After")[1].split("## By source")[0]
        case("cutoff: Dec 3, 11:30 pm is baseline, Dec 4 is after",
             "| 2026-11-30 | 2 | 2 of 2" in base and "| 2026-11-30 | 3 | 2 of 3" in after
             and by["before-cutoff"].first.date() < R.CUTOFF <= by["after-sent-back"].first.date(), after[:300])
        case("baseline weeks say not recorded, never 0", "| not recorded before Dec 4 |" in base and "0 (not recorded" not in text)
        case("after weeks sum the numbers after Sent back for specifics (2 in a file, 3 inside a JSON note)",
             after.rstrip().splitlines()[-1].endswith("| 5 |"), after[-200:])
        case("a Sent back line with no number is listed, not counted",
             run.sent_blank == ["video/studio/videos/after-no-number/05_render/reviews/facts.json"], run.sent_blank)
        case("the definitions line carries numbers from code", "Fix rounds = verdicts after the first, including a re-check "
             "after a pass" in text and "(0 of the " in text and "baseline first-try passes are legal, 0 with that wording)" in text)
        case("kinds seen twice come from the failure log", "tap-target-small 2x (not in a contract)" in text)
        case("a lesson counted from part of its files is named as a floor",
             "Counted from part of their files, so their fix rounds are a floor: " in text and "contradict (1 of 2 files)" in text)
        case("the Sources block counts overrides with their paths", f"Overruled by Todd (each stays a FAIL): 1: {R.short(oc)}" in text and R.short(oc) == "override-confirm:render-critic.json")
        case("the Sources block lists not checked files", "scout/reviews/broken.json" in text and "Not checked (" in text)
        out = os.path.join(tmp, "stats.md")
        for _ in range(2):
            with contextlib.redirect_stdout(io.StringIO()):
                R.main(["--root", tmp, "--out", out])
        case("the results file is rewritten, never appended", open(out, encoding="utf-8").read().count("# Review stats") == 1)
        lr = R.legal_rounds("## Round 1: FIX\nx\n## v2 (round 2: PASS)\n")
        case("legal: round lines read in order", [R.ROUND_PASSES(lr[n]) for n in sorted(lr)] == [False, True], lr)
        lr = R.legal_rounds("- Round 1: A FAIL 4.17 (Claims 3), B FAIL 4.33\n- Round 2: C PASS 4.7, D PASS 4.8\n"
                            "## Round 3 (Todd's pick: fix the shared items)\n- E PASS 4.67 (fine). F FAIL 4.33\n")
        case("legal: lettered reviewer calls, one FAIL fails the round",
             [R.ROUND_PASSES(lr[n]) for n in sorted(lr)] == [False, True, False], lr)
        case("legal: checker score bullets are not legal verdicts", R.legal_rounds("- Round 1: window 3 and 4 of 10\n") == {})
        ov = [R.legal_overall(t) for t in ("## Overall verdict: FIX", "**Verdict: CLEARED WITH FIXES.**", "Status: NOT CLEARED, held",
                                            "legal.status: cleared with fixes", "**Verdict: FIXED.**")]
        case("legal: CLEARED passes, FIX and NOT CLEARED fail, FIXED is not read", ov == [False, True, False, True, None], ov)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [(n, d) for n, ok, d in results if not ok]
    for n, d in bad:
        print(f"FAIL {n}: {str(d)[:200]}")
    if bad:
        print(f"test_review_stats: {len(bad)} of {len(results)} planted cases wrong")
        return 1
    print(f"test_review_stats: {len(results)} planted cases right")
    return 0


if __name__ == "__main__":
    sys.exit(main())
