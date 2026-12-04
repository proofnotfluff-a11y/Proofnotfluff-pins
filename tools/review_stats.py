#!/usr/bin/env python3
"""Weekly review metrics (Todd, live chat, Dec 4, 2026: "Let's track to see if this actually makes a difference in
usage and throughout the overall review process."). Code only: it reads verdict files, never judges them.

A piece is one built thing with at least one fresh-reviewer verdict. A piece belongs to the week (Monday to Sunday,
America/Chicago) of its first verdict. A verdict is one round of review on the piece; it passes only if every reviewer
call in it passes. Per source:
  video lessons    video/studio/videos/<lesson>/05_render/reviews/**/*.json. A file is one reviewer call on one gate
                   (a list file holds several calls, in order). The gate is the file's "gate" field, else its name less
                   a round suffix (-round0, -r3, -first, -confirm, -fix). A gate's calls are ordered by "at" when every
                   call of that gate has one with a time of day, else by place (r0/ before r1/ before suffixed names before the plain
                   top-level file, which is the latest; -confirm and -fix after it), then order inside the file. Calls of
                   one gate with the same order key were made side by side (one render per voice) and form one call.
                   Earlier calls nested in a call ("earlier", "prior", "previous") count as that gate's earlier
                   calls; a nested list is ordered by each call's whole-number round when every call has one, else as
                   stored; a nested call with a higher round than the call holding it puts the file under not checked
                   ("round fields contradict each other"); a nested call with no date takes its file's date. The same call stored twice counts once.
                   Each call of a gate gets a round index: when the gate has more than one call, its whole-number
                   "round" field (a label "rN" reads as round N) if that is not below the next free index (a lost earlier round leaves a gap), else
                   the next free index; a gate's lone call is round 0. Verdict k is every
                   call with index k (empty indices are skipped). A call whose round is a label ("confirm",
                   "delta-ai-line") or whose file ends -confirm or -fix is a later, separate verdict of its own, after
                   the numbered rounds, in date order. A reviewer FAIL stays a FAIL when Todd later overrides it
                   ("override" by Todd); those are listed in Sources as overruled by Todd.
                   Not a fresh model reviewer, so left out: a call whose "reviewer" names no model (a code check such
                   as anim.py storycarry), and a call with no reviewer, no model word in reviewer, note or model, and
                   a gate that is not one of video/studio/prompts/*.md (prompts/README.md: each of those gates is a
                   fresh Opus agent), e.g. copy.json (anim.py's copy check) and qa-render*.json (pnf.studio.qa code QA).
  video trials and video/reviews
                   video/reviews/<lesson>/*.json: the same rule as video lessons (every file has "at" and "model").
                   video/studio/research/trials/<trial>/reviews/r<N>.json: one file is one verdict; every section
                   with a true or false "pass" is one reviewer (the "code" section has none and is left out).
  scout            scout/reviews/<slug>.json: verdict N is every review with round N; it passes if every one is PASS.
  legal            legal/reviews/*.md (prose). Round lines ("## Round 1: FIX", "(round 2: PASS)", "- Round 1: A FAIL
                   4.17, B FAIL 4.33", "- E PASS 4.67 ... F FAIL 4.33" under a round heading) give one verdict each;
                   else the first "legal.status:", "Status:" or "Verdict:" line gives one. CLEAR, CLEARED (with fixes),
                   PASS, PASS WITH NOTES and NO BLOCKER pass; FIX, FAIL, BLOCK, BLOCKER and NOT CLEARED fail
                   (legal/README.md: CLEAR is every line PASS). Anything else is not checked.
Date of a call: its "at" or "date" field, else the git date the file was added, in America/Chicago. A call with
neither is not checked. Usage: only from records holding real token counts ("usage": {"total_tokens": n} or
"tokens": n on every counted call of the piece); never estimated.

Usage: python3 tools/review_stats.py [--pieces] [--dry] [--out coo/REVIEW-STATS.md] [--root DIR]
It rewrites the results file (never appends) and prints the same table. tools/test_review_stats.py plants its cases.
"""
import argparse, datetime, glob, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TZ = ZoneInfo("America/Chicago")
CUTOFF = datetime.date(2026, 12, 4)
OUT = os.path.join("coo", "REVIEW-STATS.md")
FILE_CAP = 4096
ROUND_PASSES = all  # a verdict passes only if every reviewer call in it passes
SENT_BACK = "Sent back for specifics:"
SOURCES = ["video lessons", "video trials and video/reviews", "scout", "legal"]
MODEL = re.compile(r"opus|claude|sonnet|haiku|fable|kimi|gemini|gpt|agent|fresh", re.I)
KIMI = re.compile(r"kimi", re.I)
SUFFIX = re.compile(r"-(?:round(\d+)|r(\d+)(-fix)?|first|confirm|fix)$")
NOT_VERDICT = [("coo/reviews/", "business reviews"),
               ("qa/", "leads QA by code"),
               ("verify/", "flow checks by code"),
               ("seo/RESULTS.md, coo/DECISIONS-*.md", "prose about verdicts")]


class Run:
    def __init__(self, root):
        self.root = root
        self.not_checked = []   # (path, why)
        self.excluded = {}      # why -> count
        self.files = {s: [] for s in SOURCES}
        self.kimi = 0
        self.sent_blank = []    # verdict files with a "Sent back for specifics:" line that holds no number
        self.overruled = []     # paths of reviewer FAILs Todd later overrode (each stays a FAIL)
        self.prompts = {os.path.basename(p)[:-3] for p in glob.glob(os.path.join(root, "video", "studio", "prompts", "*.md"))} - {"README"}
        self._git = None

    def rel(self, p):
        return os.path.relpath(p, self.root)

    def git_added(self, p):
        if self._git is None:
            self._git = {}
            r = subprocess.run(["git", "log", "--no-renames", "--diff-filter=A", "--format=@%aI", "--name-only", "--",
                                "video", "scout", "legal"], cwd=self.root, capture_output=True, text=True)
            when = None
            for line in (r.stdout if r.returncode == 0 else "").splitlines():
                if line.startswith("@"):
                    when = line[1:]
                elif line.strip() and when:
                    self._git[line.strip()] = when  # newest first, so the oldest add wins
        w = self._git.get(self.rel(p))
        return datetime.datetime.fromisoformat(w).astimezone(TZ) if w else None

    def skip(self, p, why):
        if self.rel(p) not in {x for x, _ in self.not_checked}:
            self.not_checked.append((self.rel(p), why))


def when_of(value):
    """An explicit date or time as a Chicago datetime, or None."""
    if not isinstance(value, str):
        return None
    m = re.match(r"(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?)?", value.strip())
    if not m:
        return None
    try:
        if m.group(2):
            d = datetime.datetime.fromisoformat((m.group(1) + m.group(2)).replace("Z", "+00:00"))
            return (d if d.tzinfo else d.replace(tzinfo=TZ)).astimezone(TZ)
        return datetime.datetime.combine(datetime.date.fromisoformat(m.group(1)), datetime.time(0), TZ)
    except ValueError:
        return None


def tokens(rec):
    u = rec.get("usage")
    n = u.get("total_tokens") if isinstance(u, dict) else rec.get("tokens")
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else None


def word_pass(text):
    """True, False or None for a verdict phrase."""
    t = (text or "").strip().strip("*").strip().upper()
    for w, v in (("NOT CLEARED", False), ("PASS WITH NOTES", True), ("NO BLOCKER", True), ("CLEARED", True), ("CLEAR", True),
                 ("PASS", True), ("FAIL", False), ("BLOCKER", False), ("BLOCK", False), ("FIX", False)):
        if re.match(re.escape(w) + r"\b", t):
            return v
    return None


def sent_back(p):
    """(findings sent back, True if a "Sent back for specifics:" marker has no number) for one verdict file. The
    marker counts anywhere in the text, not only at a line start."""
    try:
        text = open(p, encoding="utf-8").read()
    except OSError:
        return 0, False
    texts = [text]
    if p.endswith(".json"):   # the marker may sit inside a JSON string (a scout review's "note"): search decoded strings
        try:
            stack, texts = [json.loads(text)], []
            while stack:
                x = stack.pop()
                if isinstance(x, dict):
                    stack.extend(x.values())
                elif isinstance(x, list):
                    stack.extend(x)
                elif isinstance(x, str):
                    texts.append(x)
        except ValueError:
            return 0, False
    total, blank = 0, False
    for t in texts:
        for m in re.finditer(re.escape(SENT_BACK) + r"[ \t]*(\d+)?", t):
            if m.group(1):
                total += int(m.group(1))
            else:
                blank = True
    return total, blank


class Piece:
    def __init__(self, pid, source):
        self.id, self.source, self.verdicts, self.with_fixes = pid, source, [], False   # verdict: (when, passed, [files], tokens or None)

    @property
    def first(self):
        return self.verdicts[0][0]

    @property
    def usage(self):
        t = [v[3] for v in self.verdicts]
        return sum(t) if t and all(x is not None for x in t) else None


def place(run, piece_dir, p):
    """Order of a file among its gate's calls when there is no time on every call: r<N>/ folders, then suffixed names."""
    rel = os.path.relpath(p, piece_dir).split(os.sep)
    stem = os.path.basename(p)[:-5]
    m = SUFFIX.search(stem)
    if len(rel) > 1 and re.fullmatch(r"r(\d+)", rel[0]):
        return int(rel[0][1:])
    if m:
        if m.group(1) or m.group(2):
            return int(m.group(1) or m.group(2)) + (0.5 if m.group(3) else 0)
        return {"-first": -1, "-confirm": 1001, "-fix": 1001}[m.group(0)]
    return 1000


NESTED = ("earlier", "prior", "previous")
DUP = "the same call stored twice"


def round_num(rnd):
    """A round as a whole number: an int, a digit string, or a label "rN" (r12 is round 12); else None."""
    if isinstance(rnd, int) and not isinstance(rnd, bool):
        return rnd
    m = re.fullmatch(r"r?(\d+)", rnd.strip(), re.I) if isinstance(rnd, str) else None
    return int(m.group(1)) if m else None


class Contradiction(Exception):
    pass


def chain(r):
    """A call and the earlier calls nested in it ("earlier", "prior" or "previous", a call or a list of calls), oldest
    first. A list is ordered by each call's whole-number round when every call in it has one, else kept as stored.
    A nested call with a higher round than the call that holds it contradicts that order: Contradiction."""
    out = []
    for k in NESTED:
        v = r.get(k)
        xs = [x for x in (v if isinstance(v, list) else [v]) if isinstance(x, dict) and isinstance(x.get("pass"), bool)]
        if xs and all(round_num(x.get("round")) is not None for x in xs):
            xs.sort(key=lambda x: round_num(x.get("round")))
        top = round_num(r.get("round"))
        for x in xs:
            n = round_num(x.get("round"))
            if top is not None and n is not None and top < n:
                raise Contradiction
            out += chain(x)
    return out + [r]


def bump(run, why):
    run.excluded[why] = run.excluded.get(why, 0) + 1


def gate_calls(run, piece, piece_dir, files, source):
    """Video review JSONs to a piece's verdicts (the rule in the docstring)."""
    calls, seen = {}, set()  # gate -> [[timed, key, when, pass, file, tokens]]
    for p in files:
        try:
            data = json.load(open(p, encoding="utf-8"))
        except (ValueError, OSError):
            run.skip(p, "not valid JSON"); continue
        recs = data if isinstance(data, list) else [data]
        if not recs or not all(isinstance(r, dict) for r in recs):
            run.skip(p, "not a review record"); continue
        stem = SUFFIX.sub("", os.path.basename(p)[:-5])
        for i, top in enumerate(recs):
            if not isinstance(top.get("pass"), bool):
                run.skip(p, "no true or false pass field"); continue
            try:
                calls_in = chain(top)
            except Contradiction:
                run.skip(p, "round fields contradict each other"); continue
            for j, r in enumerate(calls_in):
                gate = r.get("gate") if isinstance(r.get("gate"), str) else (top.get("gate") if isinstance(top.get("gate"), str) else stem)
                who = " ".join(str(r.get(k) or "") for k in ("reviewer", "note", "model"))
                if r.get("reviewer") and not MODEL.search(str(r["reviewer"])):
                    bump(run, "reviewer names no model (code)"); continue
                if not MODEL.search(who) and not (gate in run.prompts or any(gate.startswith(g + "-") for g in run.prompts)):
                    bump(run, "no reviewer, not a prompts/ gate (code)"); continue
                mark = json.dumps({k: v for k, v in r.items() if k not in NESTED}, sort_keys=True, default=str)
                if (gate, mark) in seen:   # the same call kept twice (an r0/ copy and a nested "earlier")
                    bump(run, DUP); continue
                seen.add((gate, mark))
                at = when_of(r.get("at")) or when_of(r.get("date"))
                when = at or when_of(top.get("at")) or run.git_added(p)
                if when is None:
                    run.skip(p, "no date field and no git date"); continue
                if KIMI.search(str(r.get("reviewer") or "")):
                    run.kimi += 1
                timed = at is not None and "T" in str(r.get("at") or r.get("date"))  # a date alone cannot order same-day calls
                rnd = r.get("round")
                num = round_num(rnd)
                label = ((isinstance(rnd, str) and rnd.strip() and num is None)
                         or os.path.basename(p)[:-5].endswith(("-confirm", "-fix")))
                ov = r.get("override")
                if r["pass"] is False and isinstance(ov, dict) and "todd" in str(ov.get("by", "")).lower():
                    run.overruled.append(run.rel(p))   # the reviewer's FAIL stays a FAIL; Todd's go is counted apart
                calls.setdefault(gate, []).append([timed, (place(run, piece_dir, p), i, j), when, r["pass"], p, tokens(r), num, label])
    numbered, labelled = {}, []   # round index -> calls; calls of their own (confirm, delta-ai-line, -fix)
    for gate, cs in calls.items():
        timed = all(c[0] for c in cs)
        for c in cs:
            if timed:
                c[1] = (c[2],)
        cs.sort(key=lambda c: c[1])
        nxt, last_key, last_idx = 0, None, None
        several = len(cs) > 1   # a gate's lone call goes to round 0: its round field alone cannot place it
        for c in cs:
            if c[7]:
                labelled.append(c); continue
            if last_key is not None and c[1] == last_key:
                idx = last_idx   # made side by side with the call before (one render per voice)
            else:
                idx = c[6] if several and c[6] is not None and c[6] >= nxt else nxt
            numbered.setdefault(idx, []).append(c)
            nxt, last_key, last_idx = idx + 1, c[1], idx
    groups = [numbered[k] for k in sorted(numbered)] + [[c] for c in sorted(labelled, key=lambda c: c[2])]
    for cs in groups:
        t = [c[5] for c in cs]
        piece.verdicts.append((min(c[2] for c in cs), ROUND_PASSES(c[3] for c in cs), sorted({run.rel(c[4]) for c in cs}),
                               sum(t) if all(x is not None for x in t) else None))


def video_lessons(run, pieces):
    for d in sorted(glob.glob(os.path.join(run.root, "video", "studio", "videos", "*", "05_render", "reviews"))):
        files = sorted(glob.glob(os.path.join(d, "**", "*.json"), recursive=True))
        if not files:
            continue
        run.files["video lessons"] += files
        piece = Piece("lesson:" + d.split(os.sep)[-3], "video lessons")
        gate_calls(run, piece, d, files, "video lessons")
        if piece.verdicts:
            pieces.append(piece)


def video_other(run, pieces):
    src = "video trials and video/reviews"
    for d in sorted(glob.glob(os.path.join(run.root, "video", "reviews", "*"))):
        files = sorted(glob.glob(os.path.join(d, "*.json")))
        if not os.path.isdir(d) or not files:
            continue
        run.files[src] += files
        piece = Piece("video-review:" + os.path.basename(d), src)
        gate_calls(run, piece, d, files, src)
        if piece.verdicts:
            pieces.append(piece)
    for d in sorted(glob.glob(os.path.join(run.root, "video", "studio", "research", "trials", "*", "reviews"))):
        files = sorted(glob.glob(os.path.join(d, "*.json")))
        run.files[src] += files
        piece, rows = Piece("trial:" + d.split(os.sep)[-2], src), []
        for p in files:
            try:
                r = json.load(open(p, encoding="utf-8"))
            except (ValueError, OSError):
                run.skip(p, "not valid JSON"); continue
            secs = [v for v in r.values() if isinstance(v, dict) and isinstance(v.get("pass"), bool)] if isinstance(r, dict) else []
            when = (when_of(r.get("at")) if isinstance(r, dict) else None) or run.git_added(p)
            if not secs or when is None or not isinstance(r.get("round"), int):
                run.skip(p, "no reviewer section with a pass field, no round or no date"); continue
            if KIMI.search(str(r.get("reviewers") or "")):
                run.kimi += len(secs)
            t = [tokens(s) for s in secs]
            rows.append((r["round"], when, ROUND_PASSES(s["pass"] for s in secs), [run.rel(p)], sum(t) if all(x is not None for x in t) else None))
        for rnd, when, ok, f, tk in sorted(rows, key=lambda x: x[0]):
            piece.verdicts.append((when, ok, f, tk))
        if piece.verdicts:
            pieces.append(piece)


def scout(run, pieces):
    for p in sorted(glob.glob(os.path.join(run.root, "scout", "reviews", "*.json"))):
        run.files["scout"].append(p)
        try:
            d = json.load(open(p, encoding="utf-8"))
            revs = d["reviews"]
            assert isinstance(revs, list) and revs
        except Exception:
            run.skip(p, "not valid JSON with a reviews list"); continue
        by, bad = {}, False
        for r in revs:
            ok = word_pass(str(r.get("verdict", ""))) if isinstance(r, dict) else None
            rnd = r.get("round") if isinstance(r, dict) else None
            when = (when_of(r.get("date")) or when_of(r.get("at"))) if isinstance(r, dict) else None
            when = when or run.git_added(p)
            if ok is None or not isinstance(rnd, int) or when is None:
                bad = True; break
            if KIMI.search(str(r.get("reviewer", ""))):
                run.kimi += 1
            by.setdefault(rnd, []).append((when, ok, tokens(r)))
        if bad:
            run.skip(p, "a review with no PASS or FAIL verdict, round or date"); continue
        piece = Piece("scout:" + str(d.get("slug") or os.path.basename(p)[:-5]), "scout")
        for rnd in sorted(by):
            cs = by[rnd]
            t = [c[2] for c in cs]
            piece.verdicts.append((min(c[0] for c in cs), ROUND_PASSES(c[1] for c in cs), [run.rel(p)],
                                   sum(t) if all(x is not None for x in t) else None))
        pieces.append(piece)


ROUND_HEAD = re.compile(r"^#+\s*Round (\d+)\b(.*)$", re.I)
ROUND_BULLET = re.compile(r"^[-*]\s*Round (\d+):(.*)$", re.I)
ROUND_PAREN = re.compile(r"\(round (\d+):([^)]*)\)", re.I)
LETTERED = re.compile(r"(?:^|[\s,;:])([A-Z]) (PASS|FAIL)\b")
VERDICT_WORDS = re.compile(r"\b(not cleared|pass with notes|no blocker|cleared|clear|pass|fail|blocker|block|fix)\b", re.I)


def legal_rounds(text):
    """{round: [True/False calls]} from round lines; a round with no verdict word maps to []. A "- Round N:" bullet
    counts only with lettered reviewer calls ("A FAIL 4.17"); other round bullets (e.g. trade checker scores) are not
    the legal verdict and are skipped."""
    rounds, cur = {}, None

    def last_word(s):
        w = VERDICT_WORDS.findall(s)
        return word_pass(w[-1]) if w else None

    for line in text.splitlines():
        s = line.strip()
        h, b = ROUND_HEAD.match(s), ROUND_BULLET.match(s)
        if h:
            cur = int(h.group(1))
            rounds.setdefault(cur, [])
            rest = re.sub(r"\([^)]*\)", "", h.group(2)).strip()
            w = last_word(rest[1:]) if rest.startswith(":") else None
            if w is not None:
                rounds[cur].append(w)
            continue
        if b:
            calls = LETTERED.findall(b.group(2))
            if calls:
                cur = int(b.group(1))
                rounds.setdefault(cur, []).extend(v == "PASS" for _, v in calls)
            continue
        for n, rest in ROUND_PAREN.findall(s):
            w = last_word(rest)
            rounds.setdefault(int(n), [])
            if w is not None:
                rounds[int(n)].append(w)
        body = s.lstrip("-* ")
        if cur is not None and s.startswith(("-", "*")) and re.match(r"[A-Z] (PASS|FAIL)\b", body):
            rounds[cur].extend(v == "PASS" for _, v in LETTERED.findall(body))
        if s.startswith("#"):
            cur = None
    return rounds


LEGAL_PATS = (r"legal\.status:\s*(.*)", r"\bStatus:\s*\**\s*(.*)", r"(?i)\bverdict:?\**:?\s*\**\s*(.*)")
WITH_FIXES = re.compile(r"cleared\W+(?:\(\s*)?with\s+(?:the\s+)?fixes", re.I)


def legal_line(text):
    """The line legal_overall reads its verdict from."""
    for pat in LEGAL_PATS:
        for line in text.splitlines():
            m = re.search(pat, line)
            if m:
                return m.group(1)
    return None


def legal_overall(text):
    line = legal_line(text)
    return word_pass(line) if line is not None else None


def legal(run, pieces):
    for p in sorted(glob.glob(os.path.join(run.root, "legal", "reviews", "*.md"))):
        run.files["legal"].append(p)
        text = open(p, encoding="utf-8").read()
        when = run.git_added(p)
        rounds, with_fixes = legal_rounds(text), False
        if rounds:
            if any(not v for v in rounds.values()):
                run.skip(p, "a round line with no verdict word"); continue
            calls = [ROUND_PASSES(rounds[n]) for n in sorted(rounds)]
        else:
            ov = legal_overall(text)
            if ov is None:
                run.skip(p, "no verdict word read as pass or fail"); continue
            calls = [ov]
            with_fixes = ov is True and bool(WITH_FIXES.search(legal_line(text) or ""))
        if when is None:
            run.skip(p, "no git date"); continue
        piece = Piece("legal:" + os.path.basename(p)[:-3], "legal")
        piece.verdicts = [(when, ok, [run.rel(p)], None) for ok in calls]
        piece.with_fixes = with_fixes
        pieces.append(piece)


def collect(root=ROOT):
    run, pieces = Run(root), []
    for fn in (video_lessons, video_other, scout, legal):
        fn(run, pieces)
    for pc in pieces:
        pc.verdicts.sort(key=lambda v: v[0]) if pc.source in ("scout",) else None
    return run, pieces


def week_of(dt):
    d = dt.astimezone(TZ).date()
    return d - datetime.timedelta(days=d.weekday())


def stats(ps, sent):
    n = len(ps)
    if not n:
        return None
    first = sum(1 for p in ps if p.verdicts[0][1])
    fix = sum(len(p.verdicts) - 1 for p in ps) / n
    second = sum(1 for p in ps if len(p.verdicts) >= 2 and not p.verdicts[0][1] and not p.verdicts[1][1])
    have = [p.usage for p in ps if p.usage is not None]
    usage = (f"not measured ({n} piece{'s' if n != 1 else ''})" if not have else
             f"{round(sum(have) / len(have))} tokens ({len(have)} of {n} measured)")
    return [str(n), f"{first} of {n} ({round(100 * first / n)}%)", f"{fix:.2f}", str(second), usage, sent]


def sent_count(run, ps, before):
    """Findings sent back for specifics: the sum of the numbers after "Sent back for specifics:"; a line with no
    number is listed in Sources, never counted."""
    if before:
        return "not recorded before Dec 4"
    files = {f for p in ps for v in p.verdicts for f in v[2]}
    total = 0
    for f in sorted(files):
        n, blank = sent_back(os.path.join(run.root, f))
        total += n
        if blank and f not in run.sent_blank:
            run.sent_blank.append(f)
    return str(total)


HEAD = "| week (Mon) | pieces | first-try pass | avg fix rounds | second fails | usage per piece | vague findings sent back |\n|---|---|---|---|---|---|---|"


def block(run, pieces, before, label, weekly=True):
    ps = [p for p in pieces if (p.first.date() < CUTOFF) == before]
    rows = [label, "", HEAD]
    weeks = sorted({week_of(p.first) for p in ps})
    if weekly:
        for w in weeks:
            wp = [p for p in ps if week_of(p.first) == w]
            rows.append("| " + w.isoformat() + " | " + " | ".join(stats(wp, sent_count(run, wp, before))) + " |")
    s = stats(ps, sent_count(run, ps, before))
    rows.append("| total | " + (" | ".join(s) if s else "0 | none | none | 0 | none | 0") + " |")
    return rows


def source_rows(run, pieces, before):
    out = []
    for src in SOURCES:
        ps = [p for p in pieces if p.source == src and (p.first.date() < CUTOFF) == before]
        s = stats(ps, sent_count(run, ps, before))
        out.append(f"| {src} | " + (" | ".join(s) if s else "0 | none | none | 0 | none | 0") + " |")
    return out


def source_weekly(run, pieces):
    out = []
    for src in SOURCES:
        sp = [p for p in pieces if p.source == src]
        out += ["", f"### {src}", ""] + block(run, sp, True, "Baseline") + [""] + block(run, sp, False, "After")
    return out


LESSON = re.compile(r"^video/studio/videos/([^/]+)/05_render/reviews/(.+)$")


def short(p):
    """video/studio/videos/<lesson>/05_render/reviews/<file> as <lesson>:<file>, to keep the results file small."""
    m = LESSON.match(p)
    return f"{m.group(1)}:{m.group(2)}" if m else p


def sources_block(run, pieces):
    out = ["## Sources (<lesson>:<file> is video/studio/videos/<lesson>/05_render/reviews/<file>)", ""]
    for src in SOURCES:
        ps = [p for p in pieces if p.source == src]
        dates = sorted(v[0].date() for p in ps for v in p.verdicts)
        rng = f"{dates[0]} to {dates[-1]}" if dates else "no dates"
        out.append(f"- {src}: {len(run.files[src])} files, {len(ps)} piece{'s' if len(ps) != 1 else ''}, {sum(len(p.verdicts) for p in ps)} verdicts, {rng}")
    dup = run.excluded.get(DUP, 0)
    ex = "; ".join(f"{n} {why}" for why, n in sorted(run.excluded.items()) if why != DUP)
    out.append(f"- Not a fresh model reviewer, left out: {ex or 'none'}. Same call stored twice, counted once: {dup}")
    out.append(f"- Outside model (Kimi) reviewer calls counted: {run.kimi}")
    if run.sent_blank:
        out.append(f"- Sent back lines with no number (not counted): {'; '.join(map(short, run.sent_blank))}")
    out.append(f"- Overruled by Todd (each stays a FAIL): {len(run.overruled)}" + (": " + "; ".join(map(short, run.overruled)) if run.overruled else ""))
    groups = {}   # (folder, why) -> file names, so every path stays listed in few bytes
    for p, w in run.not_checked:
        d = os.path.dirname(p)
        groups.setdefault((short(d + "/x")[:-1] if LESSON.match(d + "/x") else d + "/", w), []).append(os.path.basename(p))
    out.append(f"- Not checked ({len(run.not_checked)}): " + ("; ".join(
        f"{d}{n[0] if len(n) == 1 else '{' + ', '.join(n) + '}'} ({w})" for (d, w), n in groups.items()) or "none"))
    part = []   # lessons counted from only some of their files: fix rounds there are a floor
    for pc in pieces:
        if pc.id.startswith("lesson:"):
            d = f"video/studio/videos/{pc.id[7:]}/"
            b = sum(1 for f in run.files["video lessons"] if run.rel(f).startswith(d))
            miss = sum(1 for f, _ in run.not_checked if f.startswith(d))
            if miss:
                part.append(f"{pc.id[7:]} ({b - miss} of {b} files)")
    if part:
        out.append("- Counted from part of their files, so their fix rounds are a floor: " + "; ".join(part))
    out.append("- Not verdict files: " + "; ".join(f"{p} ({w})" for p, w in NOT_VERDICT))
    out.append("- Usage: no file holds Claude tokens per review (coo/USAGE.md counts runs; kimi/, video/watch/ hold other vendors')")
    return out


def render(run, pieces, repeats):
    top = [f"# Review stats (tools/review_stats.py; rewritten each run, cutoff {CUTOFF})", "",
           "A piece counts in the week (Mon to Sun, Chicago) of its first verdict. A verdict passes only if every call in it passes.",
           "Kinds seen twice (fail_log.py repeats, log and archive): " +
           (", ".join(f"{k} {n}x{'' if inc else ' (not in a contract)'}" for k, n, inc in repeats) or "none"), ""]
    base_pass = [p for p in pieces if p.first.date() < CUTOFF and p.verdicts[0][1]]
    leg = [p for p in base_pass if p.source == "legal"]
    top.insert(3, f"Fix rounds = verdicts after the first, including a re-check after a pass (Todd's wording, "
               f"coo/DECISIONS-2026-12-04.md). Legal CLEARED WITH FIXES counts as a pass ({len(leg)} of the {len(base_pass)} "
               f"baseline first-try passes are legal, {sum(1 for p in leg if p.with_fixes)} with that wording). A call with no "
               f"at or date takes the git date its file was added.")
    tail = [""] + sources_block(run, pieces)
    split = ["", "## By source (totals)", "", "| source | pieces | first-try pass | avg fix rounds | second fails | usage per piece | vague findings sent back |",
             "|---|---|---|---|---|---|---|"]
    split += [r.replace("| ", "| baseline: ", 1) for r in source_rows(run, pieces, True)]
    after = [r.replace("| ", "| after: ", 1) for r in source_rows(run, pieces, False) if " | 0 | none |" not in r]
    split += after or ["| after: every source | 0 | none | none | 0 | none | 0 |"]   # a source's row shows once it has a piece
    full = top + block(run, pieces, True, "## Baseline: before 2026-12-04") + [""] + block(run, pieces, False, "## After: from 2026-12-04")
    weekly_split = source_weekly(run, pieces)
    text = "\n".join(full + ["", "## By source (weekly)"] + weekly_split + tail) + "\n"
    stdout_extra = ""
    if len(text.encode("utf-8")) > FILE_CAP:
        text = "\n".join(full + split + tail) + "\n"
        stdout_extra = "\n".join(["", "## By source (weekly; stdout only, the file keeps totals to stay under 4 KB)"] + weekly_split) + "\n"
    return text, stdout_extra


def piece_lines(pieces):
    out = []
    for p in sorted(pieces, key=lambda p: (p.first, p.id)):
        vs = "; ".join(f"{'PASS' if ok else 'FAIL'} ({', '.join(f)})" for _, ok, f, _ in p.verdicts)
        out.append(f"{p.id} | week {week_of(p.first)} | {len(p.verdicts)} verdicts | {vs} | "
                   f"{p.usage if p.usage is not None else 'not measured'}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args(argv)
    run, pieces = collect(a.root)
    if a.pieces:
        print("\n".join(piece_lines(pieces)))
        return 0
    sys.path.insert(0, HERE)
    import fail_log
    reps = fail_log.repeats(os.path.join(a.root, fail_log.LOG), os.path.join(a.root, fail_log.ARCHIVE),
                            [os.path.join(a.root, c) for c in fail_log.CONTRACTS])
    text, extra = render(run, pieces, reps)
    if not a.dry:
        out = a.out if os.path.isabs(a.out) else os.path.join(a.root, a.out)
        open(out, "w", encoding="utf-8").write(text)
    print(text + extra, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
