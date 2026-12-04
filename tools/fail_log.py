#!/usr/bin/env python3
"""The failure log gate (Todd, Dec 4, 2026: implement "log the repeat failures", foundational rules practice 18).

coo/FAILURES.md holds one line per reviewer finding (a score under 4.5, a FAIL criterion, or a blocker or note in a
draft review):
    date | job | piece | criterion | score | spot | root cause | fix | kind
Lines starting with "#" and blank lines are the header. No field may hold a "|". A spot of -, --, ..., none, n/a, na,
tbd, unknown or ? (any case) is refused: it names no place. score is a number from 1 to 5 or one
of blocker, note, fail. kind is a slug (tap-target-small) so code can count repeats. When the log passes CAP bytes,
the oldest lines (file order: the log is append-only) move word for word to archive/coo-FAILURES.md.

A kind seen twice or more (log and archive together; code reads the archive, no model does) must be in a builder's
contract: the exact text "Known repeat <kind>" in a file under .claude/skills/, video/studio/ or coo/constitution/
(.md, .txt, .py and .js files; the bare slug does not count). Each one that is not prints a FLAG line. A FLAG fails
the run only with --strict, so the preflight never stalls a timed run on it.

Usage: python3 tools/fail_log.py check [--strict]
       python3 tools/fail_log.py add --date D --job J --piece P --criterion C --score S --spot X --cause R --fix F --kind K
       python3 tools/fail_log.py archive
       python3 tools/fail_log.py repeats
Every subcommand takes --log, --archive and --contracts DIR [DIR ...] (paths from the repo root unless absolute).
check_repo.py imports this file for its fail-log check (in every --preflight); tools/test_gates.py plants its failures.
"""
import argparse, datetime, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = 12288
LOG = os.path.join("coo", "FAILURES.md")
ARCHIVE = os.path.join("archive", "coo-FAILURES.md")
CONTRACTS = [os.path.join(".claude", "skills"), os.path.join("video", "studio"), os.path.join("coo", "constitution")]
FIELDS = ["date", "job", "piece", "criterion", "score", "spot", "cause", "fix", "kind"]
WORDS = {"blocker", "note", "fail"}
VAGUE_SPOTS = {"-", "--", "...", "none", "n/a", "na", "tbd", "unknown", "?"}  # not a place anyone can open
KIND = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DASHES = ("\u2014", "\u2013")  # em dash, en dash
MARK = "Known repeat "
TEXT = (".md", ".txt", ".py", ".js")
HEADER = ("# Failure log (Todd, Dec 4, 2026: log the repeat failures). One line per reviewer finding; tools/fail_log.py checks it.\n"
          "# date | job | piece | criterion | score | spot | root cause | fix | kind\n"
          "# score: 1 to 5, or blocker, note, fail. spot: the exact file:line, timestamp, screen or element. kind: a slug, e.g. tap-target-small.\n"
          f"# Add a line with python3 tools/fail_log.py add. Over {CAP:,} bytes, the oldest lines move to archive/coo-FAILURES.md.\n"
          "# A kind seen twice goes into its builder's contract as the text \"Known repeat <kind>\".\n")


def path(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def data_lines(text):
    """(line number, line) for every data line."""
    return [(i, l) for i, l in enumerate(text.splitlines(), 1) if l.strip() and not l.lstrip().startswith("#")]


def line_problems(line):
    """The problem classes one data line has: fields, empty, date, score, kind."""
    parts = [p.strip() for p in line.split("|")]
    if len(parts) != len(FIELDS):
        return ["fields"]
    f = dict(zip(FIELDS, parts))
    out = []
    if any(not p for p in parts):
        out.append("empty")
    if f["spot"].lower() in VAGUE_SPOTS:
        out.append("spot")
    try:
        ok_date = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", f["date"])) and bool(datetime.date.fromisoformat(f["date"]))
    except ValueError:
        ok_date = False
    if not ok_date:
        out.append("date")
    s = f["score"]
    if not (s in WORDS or (re.fullmatch(r"\d+(\.\d+)?", s) and 1 <= float(s) <= 5)):
        out.append("score")
    if not KIND.match(f["kind"]):
        out.append("kind")
    return out


def kinds(text):
    out = []
    for _, l in data_lines(text):
        parts = [p.strip() for p in l.split("|")]
        if len(parts) == len(FIELDS) and KIND.match(parts[-1]):
            out.append(parts[-1])
    return out


def read(p):
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def repeats(log=LOG, archive=ARCHIVE, contracts=CONTRACTS):
    """[(kind, count, in_contract)] for every kind seen 2 or more times across the log and the archive."""
    counts = {}
    for k in kinds(read(path(log))) + kinds(read(path(archive))):
        counts[k] = counts.get(k, 0) + 1
    twice = sorted((k for k, n in counts.items() if n >= 2), key=lambda k: (-counts[k], k))
    if not twice:
        return []
    skip = {os.path.realpath(path(log)), os.path.realpath(path(archive))}
    found = set()
    for d in contracts:
        for base, dirs, names in os.walk(path(d)):
            dirs[:] = [x for x in dirs if x not in (".git", "node_modules")]
            for n in names:
                fp = os.path.join(base, n)
                if not n.endswith(TEXT) or os.path.realpath(fp) in skip:
                    continue
                try:
                    t = open(fp, encoding="utf-8").read()
                except (UnicodeDecodeError, OSError):
                    continue
                found.update(k for k in twice if MARK + k in t)
    return [(k, counts[k], k in found) for k in twice]


def run_check(log=LOG, archive=ARCHIVE, contracts=CONTRACTS, strict=False):
    """(printed lines, exit code, number of FAIL lines, number of FLAG lines)."""
    p = path(log)
    if not os.path.exists(p):
        return [f"FAIL file: {log} is missing"], 1, 1, 0
    raw = open(p, "rb").read()
    text = raw.decode("utf-8", errors="replace")
    out, fails = [], 0
    size = len(raw)
    if size > CAP:
        out.append(f"FAIL size: {size} bytes, over the cap of {CAP} (run python3 tools/fail_log.py archive)"); fails += 1
    else:
        out.append(f"PASS size: {size} of {CAP} bytes")
    dash = [i for i, l in enumerate(text.splitlines(), 1) if any(d in l for d in DASHES)]
    if dash:
        out.append(f"FAIL dash: {len(dash)} line(s) with an em or en dash (lines {', '.join(map(str, dash))})"); fails += 1
    else:
        out.append("PASS dash: 0 em or en dashes")
    rows = data_lines(text)
    found = {c: [] for c in ("fields", "empty", "spot", "date", "score", "kind")}
    for i, l in rows:
        for c in line_problems(l):
            found[c].append(i)
    say = {"fields": "not 9 fields", "empty": "an empty field", "spot": "a spot that names no place (-, none, n/a, tbd, ?)", "date": "a bad date (YYYY-MM-DD)",
           "score": "a bad score (1 to 5, blocker, note or fail)", "kind": "a kind that is not a slug"}
    for c, lines in found.items():
        if lines:
            out.append(f"FAIL {c}: {len(lines)} line(s) with {say[c]} (lines {', '.join(map(str, lines))})"); fails += 1
        else:
            out.append(f"PASS {c}: {len(rows)} data lines, none with {say[c]}")
    flags = 0
    for k, n, inc in repeats(log, archive, contracts):
        if not inc:
            out.append(f"FLAG kind {k} seen {n} times, not in any contract"); flags += 1
    out.append(f"fail_log: {fails} FAIL, {flags} FLAG, {len(rows)} data lines" + (" (strict: a FLAG fails)" if strict else ""))
    return out, 1 if fails or (strict and flags) else 0, fails, flags


def do_archive(log=LOG, archive=ARCHIVE):
    """Move the oldest data lines, byte for byte and in order, to the archive until the log is at or under 75% of CAP.
    Returns the number of lines moved."""
    p = path(log)
    raw = open(p, "rb").read()
    if len(raw) <= CAP:
        return 0
    lines = raw.decode("utf-8").splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    keep, moved, size = [], [], sum(len(l.encode("utf-8")) for l in lines)
    for l in lines:
        data = l.strip() and not l.lstrip().startswith("#")
        if data and size > CAP * 0.75:
            moved.append(l); size -= len(l.encode("utf-8"))
        else:
            keep.append(l)
    a = path(archive)
    os.makedirs(os.path.dirname(a), exist_ok=True)
    old = open(a, encoding="utf-8").read() if os.path.exists(a) else HEADER
    if old and not old.endswith("\n"):
        old += "\n"
    open(a, "w", encoding="utf-8", newline="").write(old + "".join(moved))
    open(p, "w", encoding="utf-8", newline="").write("".join(keep))
    return len(moved)


def do_add(a):
    vals = [a.date, a.job, a.piece, a.criterion, a.score, a.spot, a.cause, a.fix, a.kind]
    if any("|" in v or "\n" in v for v in vals):
        return ["FAIL add: no field may hold a | or a line break"], 1
    line = " | ".join(v.strip() for v in vals)
    bad = line_problems(line) + (["dash"] if any(d in line for d in DASHES) else [])
    if bad:
        return [f"FAIL add: line refused ({', '.join(bad)}), nothing written"], 1
    p = path(a.log)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else HEADER
    if old and not old.endswith("\n"):
        old += "\n"
    open(p, "w", encoding="utf-8", newline="").write(old + line + "\n")
    n = do_archive(a.log, a.archive)
    return [f"PASS add: 1 line added" + (f"; {n} oldest lines moved to {a.archive}" if n else "")], 0


def header_sync(log=LOG):
    """Rewrite only the log's header lines to HEADER; every data line stays byte for byte. Returns True if changed."""
    p = path(log)
    raw = open(p, encoding="utf-8").read()
    lines = raw.splitlines(keepends=True)
    data = [l for l in lines if l.strip() and not l.lstrip().startswith("#")]
    new = HEADER + "".join(data)
    if new != raw:
        open(p, "w", encoding="utf-8", newline="").write(new)
        return True
    return False


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--log", default=LOG)
    common.add_argument("--archive", default=ARCHIVE)
    common.add_argument("--contracts", nargs="+", default=CONTRACTS)
    ap = argparse.ArgumentParser(description="Failure log gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", parents=[common])
    c.add_argument("--strict", action="store_true")
    ad = sub.add_parser("add", parents=[common])
    for f in FIELDS:
        ad.add_argument("--" + f, required=True)
    sub.add_parser("archive", parents=[common])
    sub.add_parser("repeats", parents=[common])
    a = ap.parse_args(argv)
    if a.cmd == "check":
        out, code, _, _ = run_check(a.log, a.archive, a.contracts, a.strict)
    elif a.cmd == "add":
        out, code = do_add(a)
    elif a.cmd == "archive":
        n = do_archive(a.log, a.archive) if os.path.exists(path(a.log)) else 0
        out, code = [f"archive: {n} lines moved to {a.archive}; log now {os.path.getsize(path(a.log)) if os.path.exists(path(a.log)) else 0} bytes"], 0
    else:
        rows = repeats(a.log, a.archive, a.contracts)
        out = ["kind | count | in contract"] + [f"{k} | {n} | {'yes' if inc else 'no'}" for k, n, inc in rows]
        out.append(f"repeats: {len(rows)} kind(s) seen 2 or more times, {sum(1 for r in rows if not r[2])} not in any contract")
        code = 0
    print("\n".join(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
