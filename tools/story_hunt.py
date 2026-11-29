#!/usr/bin/env python3
"""Story hunt on the GEEKOM: the box finds and reads told-story candidates, Claude checks only the one it picks.

Todd, live chat, Nov 29, 2026, 9:28 am CT: "Move search to GEEKOM" (to: the box does the story search, Claude only
fact-checks the one story it picks; nothing the box finds is used until Claude checks it against the source).

Two night stages, both box page-reader jobs (tools/local_job.py fetch), so no Claude search or page read happens here:
  list  one job per RSS 2.0 feed in video/studio/research/hunt/hunt.json: the box lists items that report a real
        trade dispute, price fight, scam case, ruling or phone story. Feeds, not HTML listing pages: the box reader keeps
        only visible text and drops every href, and an RSS 2.0 item carries its link as text (as the pulse feeds do).
  read  one job per candidate article (up to reads_per_night): the box answers the story test from that page.
Code keeps only what it can prove (one right answer is code, not a model):
  - a listed url is https, on a host the box may read (ALLOWED in the lane's scripts/fetcher.py) and never one of the
    five CONSTITUTION 3 forums, on the same site as the feed it came from, not a listing page itself, and not already
    in research/STORIES.md or state.json
  - a read passes only when the page came back ok, all five story-test answers are filled, a dollar figure is given
    and there are 12 or more claims, each with the page sentence it came from
Claude then reads the one top passing candidate itself (one WebSearch lookup of its url's words on its site, then
WebFetch only on the result whose address is that url), drafts the row, and runs the fresh
checker (research/STORIES.md "Refill"). Its verdict goes back with `mark`. A candidate becomes pickable two nights after
its feed was listed (night 1 list, night 2 read, night 3 `next`).

  python3 tools/story_hunt.py send [--date D]        queue tonight's list and read jobs on the box (end of the run)
  python3 tools/story_hunt.py merge                  read every answer back into state.json (start of the story step)
  python3 tools/story_hunt.py next                   print the top read-pass candidate as JSON, or {} when none
  python3 tools/story_hunt.py mark <url> <added|dropped|failed> [--why TEXT]
  python3 tools/story_hunt.py status                 counts by status, one line

state.json lives in the private lane (hunt/state.json; candidate urls never go in this public repo). Per candidate it
holds the url, status, the night it was listed, the box's one-line summary and story-test answers in our plain words
(the prompts bar names; the Refill checker confirms it), the read job's name, the filled claim count, and why it
passed or failed; never page text or a page title. `cap` keeps the file small (CAP). Box offline or no answers: merge
finds nothing, next prints {}.
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, tempfile, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.environ.get("PNF_LOCAL_JOBS", "/home/claude/pnf-local-jobs")
HUNT = os.path.join(ROOT, "video", "studio", "research", "hunt")
CONF = os.path.join(HUNT, "hunt.json")
STATE = os.path.join(LANE, "hunt", "state.json")   # private lane: candidate urls never sit in this public repo
STORIES = os.path.join(ROOT, "video", "studio", "research", "STORIES.md")
PERSON = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
LIST_RE = re.compile(r"^hunt-night-list-(\d{4}-\d{2}-\d{2})-r\d+$")
READ_RE = re.compile(r"^hunt-night-read-(\d{4}-\d{2}-\d{2})-r\d+$")
LISTING = re.compile(r"/(keywords?|topics?|tags?|category|categories|search|page|rss|feeds?)(/|$)|/press-releases/?$|/news/?$|\.(xml|rss)$", re.I)
# CONSTITUTION 3 (Todd, Nov 12): these forums are open to the box only for pulse reads under strict bounds; the hunt
# never lists or reads them, whatever ALLOWED or hunt.json say.
FORUMS = ("contractortalk.com", "plumbingzone.com", "electriciantalk.com", "hvac-talk.com", "lawnsite.com")
MIN_CLAIMS = 12
CAP = {"new_days": 14, "pass_days": 60, "done_days": 60, "seen_days": 60, "rows": 500, "sent_days": 4}   # cap(): state.json stays small

SYSTEM = "You read trade news pages. Use only what the pages show. Never invent a link, a number, a quote or a result."
LIST_PROMPT = ("This page is a news feed. List each item that reports a real case between a trade business "
               "(roofer, HVAC, plumber, electrician, remodeler, landscaper, cleaner, pest control, mover or similar) and a "
               "customer or homeowner: a dispute, a price fight, a scam case, a lawsuit, a settlement, a court ruling, an "
               "arrest, or a phone or text story. Skip opinion, how-to, product, event and people news. For each: url "
               "exactly as the item's link shows it (full https; the link may run straight on into the next words, so end it "
               "where the address ends), what happened in our plain words (no person's or business's name), and the "
               "date as shown.")
READ_PROMPT = ("Answer the story test from this one article only. Use our plain words and name no person or business. "
               "act: one thing someone did that a camera could film. worse: two separate moments it got worse, in order. "
               "sides: the two people or parties a viewer can tell apart, by what they do. dollars: every dollar figure "
               "exactly as written. ending: a public result (who decided what, and when), or empty if the page has none. "
               "claims: every fact a retelling would need, each with the page sentence it came from, word for word. "
               "Leave a field empty rather than guess.")
LIST_SCHEMA = {"type": "object", "required": ["items"], "additionalProperties": False, "properties": {"items": {
    "type": "array", "maxItems": 30, "items": {"type": "object", "required": ["url", "what"], "additionalProperties": False,
    "properties": {"url": {"type": "string", "maxLength": 300},
                   "what": {"type": "string", "maxLength": 200},
                   "date": {"type": "string", "maxLength": 40}}}}}}
S = {"type": "string", "maxLength": 300}
READ_SCHEMA = {"type": "object", "required": ["act", "worse", "sides", "dollars", "ending", "claims"],
               "additionalProperties": False, "properties": {
                   "act": S, "worse": {"type": "array", "maxItems": 4, "items": S},
                   "sides": {"type": "array", "maxItems": 3, "items": S},
                   "dollars": {"type": "array", "maxItems": 12, "items": {"type": "string", "maxLength": 60}},
                   "ending": S, "claims": {"type": "array", "maxItems": 40, "items": {
                       "type": "object", "required": ["claim", "sentence"], "additionalProperties": False,
                       "properties": {"claim": {"type": "string", "maxLength": 200},
                                      "sentence": {"type": "string", "maxLength": 400}}}}}}


def today():
    return subprocess.run(["date", "+%Y-%m-%d"], env=dict(os.environ, TZ="America/Chicago"),
                          capture_output=True, text=True).stdout.strip()


def load(path, default):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path, encoding="utf-8"))
    except ValueError:
        print(f"story_hunt: {os.path.basename(path)} will not parse: starting from empty")
        return default


def lane_git(*args):
    return subprocess.run(["git", *args], cwd=LANE, capture_output=True, text=True)


def save_state(state, msg="hunt: state"):
    """Writes state.json in the private lane and pushes it (never force); a failed push is said, never hidden.
    No lane clone: writes nothing (a folder made here would block the later clone into that path)."""
    if not os.path.isdir(os.path.join(LANE, ".git")):
        print("story_hunt: the box lane is not cloned: state not saved")
        return
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True)
        f.write("\n")
    lane_git("add", STATE)
    if lane_git("diff", "--cached", "--quiet").returncode == 0:
        return
    lane_git("commit", "-q", "-m", msg)
    r = lane_git("push", "-q", "origin", "HEAD:main")
    if r.returncode:
        if lane_git("pull", "-q", "--rebase", "--autostash").returncode:
            lane_git("rebase", "--abort")
        r = lane_git("push", "-q", "origin", "HEAD:main")
    if r.returncode:
        print("story_hunt: lane push failed: " + (r.stderr or r.stdout).strip()[:200])


def allowed_hosts(lane=None):
    """ALLOWED in the lane's scripts/fetcher.py is the one home for what the box may open; no lane, no hosts."""
    p = os.path.join(lane or LANE, "scripts", "fetcher.py")
    if not os.path.exists(p):
        return ()
    m = re.search(r"^ALLOWED = \((.*?)^\)", open(p, encoding="utf-8").read(), re.S | re.M)
    return tuple(re.findall(r'"([a-z0-9.-]+)"', m.group(1))) if m else ()


def on(h, names):
    return any(h == a or h.endswith("." + a) for a in names)


def host_ok(url, hosts):
    u = urllib.parse.urlparse(url)
    h = (u.hostname or "").lower()
    return u.scheme == "https" and on(h, hosts) and not on(h, FORUMS)


def site(url):
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def norm(url):
    u = urllib.parse.urlparse(url.strip())
    return f"https://{(u.hostname or '').lower()}{u.path.rstrip('/')}"


def answers(regex):
    out = []
    for p in sorted(glob.glob(os.path.join(LANE, "answers", "hunt-night-*.json"))):
        name = os.path.basename(p)[:-5]
        if regex.match(name):
            try:
                out.append((name, json.load(open(p, encoding="utf-8"))))
            except (ValueError, OSError):
                out.append((name, None))   # an answer file that will not parse is a failed answer, never skipped
    return out


def output(ans):
    o = ans.get("output")
    if isinstance(o, str):
        try:
            o = json.loads(o)
        except ValueError:
            return None
    return o if isinstance(o, dict) else None


def filled_claims(o):
    c = o.get("claims") if isinstance(o, dict) else None
    seen, out = set(), []
    for x in c if isinstance(c, list) else []:
        if isinstance(x, dict) and str(x.get("claim", "")).strip() and str(x.get("sentence", "")).strip():
            key = (str(x["claim"]).strip().lower(), str(x["sentence"]).strip().lower())
            if key not in seen:   # a repeated claim counts once
                seen.add(key)
                out.append(x)
    return out


def items(v):
    return v if isinstance(v, list) else []


def judge_read(o):
    """Code's verdict on a box read; returns (passed, why)."""
    if not isinstance(o, dict):
        return False, "no answer"
    miss = [k for k in ("act", "ending") if not str(o.get(k, "")).strip()]
    if len([w for w in items(o.get("worse")) if str(w).strip()]) < 2:
        miss.append("worse twice")
    if len([s for s in items(o.get("sides")) if str(s).strip()]) < 2:
        miss.append("two sides")
    if not any(re.search(r"\$\s?\d", str(d)) for d in items(o.get("dollars"))):
        miss.append("dollar figure")
    claims = filled_claims(o)
    if len(claims) < MIN_CLAIMS:
        miss.append(f"claims {len(claims)} of {MIN_CLAIMS}")
    if PERSON.search(json.dumps(o)):
        miss.append("contact details")
    return (not miss), ("pass" if not miss else "missing " + ", ".join(miss))


def known_in(url, text):
    """True when the told bank already holds this url (full or by path), in any status."""
    return bool(text) and (url in text or urllib.parse.urlparse(url).path in text)


def list_items(ans):
    """The items of one list answer, or None when the answer is not a usable ok answer (never raises)."""
    if not isinstance(ans, dict) or ans.get("status") != "ok":
        return None, ""
    pages = ans.get("pages")
    page = pages[0] if isinstance(pages, list) and pages and isinstance(pages[0], dict) else {}
    o = output(ans)
    if page.get("status") != "ok" or not o:
        return None, ""
    return items(o.get("items")), str(page.get("url", ""))


def merge(state=None, lane=None, stories_text=None, day=None):
    state = load(STATE, {}) if state is None else state
    hosts = allowed_hosts(lane)
    known = stories_text if stories_text is not None else (open(STORIES, encoding="utf-8").read()
                                                           if os.path.exists(STORIES) else "")
    report = {"lists": 0, "new": 0, "reads": 0, "passed": 0, "dropped": {}}

    def drop(why):
        report["dropped"][why] = report["dropped"].get(why, 0) + 1

    for name, ans in answers(LIST_RE):
        if state.get("_seen", {}).get(name) or days_ago(LIST_RE.match(name).group(1), day or today()) > CAP["seen_days"]:
            continue   # answer files outlive _seen (cap prunes it), so an old answer is never merged again
        state.setdefault("_seen", {})[name] = True
        report["lists"] += 1
        try:
            its, src = list_items(ans)
        except Exception:   # a malformed answer is a failed list, never a crash of send, merge, next or mark
            its, src = None, ""
        if its is None:
            drop("list not ok")
            continue
        feed = state.setdefault("_feeds", {}).setdefault(norm(src), {"ok": 0, "new": 0})
        feed["ok"] += 1
        for it in its:
            if not isinstance(it, dict):
                drop("not an item")
                continue
            url = norm(str(it.get("url", "")))
            if not host_ok(url, hosts):
                drop("host not allowed")
            elif site(url) != site(src):
                drop("other site than the feed")
            elif LISTING.search(urllib.parse.urlparse(url).path) or norm(src) == url:
                drop("listing page, not an article")
            elif url in state or known_in(url, known):
                drop("already known")
            elif PERSON.search(json.dumps(it)):
                drop("contact details")
            else:
                state[url] = {"status": "new", "date": name.split("-list-")[1][:10],
                              "what": str(it.get("what", ""))[:200]}
                report["new"] += 1
                feed["new"] += 1
    by_read = {r.get("read"): u for u, r in state.items() if not u.startswith("_") and r.get("status") == "sent-read"}
    for name, ans in answers(READ_RE):
        url = by_read.get(name)
        if not url:
            continue
        row = state[url]
        report["reads"] += 1
        try:
            if not isinstance(ans, dict):
                raise ValueError("unreadable answer file")
            pages = ans.get("pages")
            page = pages[0] if isinstance(pages, list) and pages and isinstance(pages[0], dict) else {}
            o = output(ans)
            if ans.get("status") != "ok":
                ok, why = False, "box " + str(ans.get("status"))
            elif page.get("status") != "ok":
                ok, why = False, "page " + str(page.get("status"))
            else:
                ok, why = judge_read(o)
        except Exception as e:   # a malformed answer is a failed read, never a crash of merge, next or Refill
            ok, why = False, ("unreadable answer file" if isinstance(e, ValueError) and "file" in str(e)
                              else "unreadable answer " + type(e).__name__)
        row["status"], row["why"] = ("read-pass" if ok else "box-failed"), why
        if ok:
            row["test"] = {k: o[k] for k in ("act", "worse", "sides", "dollars", "ending")}
            row["claims"] = len(filled_claims(o))
            report["passed"] += 1
    expire(state, day or today())
    cap(state, day or today())
    return state, report


def days_ago(date, day):
    try:
        return (dt.date.fromisoformat(day) - dt.date.fromisoformat(date)).days
    except (TypeError, ValueError):
        return 10 ** 6   # an undated row counts as old


def expire(state, day):
    """A read job with no answer after CAP sent_days fails, so it never sits as sent-read for ever."""
    for u, r in state.items():
        if u.startswith("_") or r.get("status") != "sent-read":
            continue
        m = READ_RE.match(r.get("read", ""))
        if not m or days_ago(m.group(1), day) > CAP["sent_days"]:
            r["status"], r["why"] = "box-failed", f"no answer in {CAP['sent_days']} days"


def cap(state, day):
    """Keeps state.json small: drops new rows past new_days, finished rows past done_days, seen answers past seen_days,
    read-pass rows past pass_days, then the oldest rows beyond rows (read-pass and sent-read rows are never cut for room;
    sent-read rows expire after sent_days, so rows grows by at most the reads of a few nights over the cap)."""
    for u in [u for u in state if not u.startswith("_")]:
        r, age = state[u], days_ago(state[u].get("date"), day)
        if (r.get("status") == "new" and age > CAP["new_days"]) or (
                r.get("status") == "read-pass" and age > CAP["pass_days"]) or (
                r.get("status") not in ("new", "read-pass", "sent-read") and age > CAP["done_days"]):
            del state[u]
    seen = state.get("_seen", {})
    for n in [n for n in seen if days_ago((LIST_RE.match(n) or [None, None])[1], day) > CAP["seen_days"]]:
        del seen[n]
    rows = [u for u in state if not u.startswith("_")]
    extra = len(rows) - CAP["rows"]
    for u in sorted((u for u in rows if state[u].get("status") not in ("read-pass", "sent-read")),
                    key=lambda u: state[u].get("date", ""))[:max(0, extra)]:
        del state[u]


def build_jobs(state, date, conf, hosts):
    """Job dicts for tonight: one list job per allowed listing page, one read job per newest 'new' candidate."""
    jobs, n = {}, 0
    for url in conf.get("lists", []):
        if host_ok(url, hosts):
            n += 1
            jobs[f"hunt-night-list-{date}-r{n}"] = {"kind": "extract", "model": "workhorse", "system": SYSTEM,
                                                   "prompt": LIST_PROMPT, "urls": [url], "schema": LIST_SCHEMA,
                                                   "max_tokens": 4000, "max_chars_per_page": 16000}
    fresh = sorted((u for u, r in state.items() if not u.startswith("_") and r.get("status") == "new"
                    and host_ok(u, hosts)), key=lambda u: state[u].get("date", ""), reverse=True)
    for i, url in enumerate(fresh[:int(conf.get("reads_per_night", 6))], 1):
        name = f"hunt-night-read-{date}-r{i}"
        jobs[name] = {"kind": "extract", "model": "workhorse", "system": SYSTEM, "prompt": READ_PROMPT, "urls": [url],
                      "schema": READ_SCHEMA, "max_tokens": 6000, "max_chars_per_page": 20000}
        state[url].update(status="sent-read", read=name)
    return jobs


def cmd_send(date):
    hosts = allowed_hosts()
    if not hosts:
        print("story_hunt: the box lane is not cloned (no ALLOWED list): nothing sent; the hunt waits for the box")
        return 3
    state, _ = merge()
    exists = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(LANE, "fetch", f"hunt-night-*-{date}-r*.json"))}
    if exists:
        print(f"story_hunt: {len(exists)} hunt jobs already sent for {date}: nothing more")
        return 0
    jobs = build_jobs(state, date, load(CONF, {}), hosts)
    tmp = tempfile.mkdtemp(prefix="hunt-")
    paths = []
    for name, job in jobs.items():
        p = os.path.join(tmp, name + ".json")
        json.dump(job, open(p, "w", encoding="utf-8"))
        paths.append(p)
    if not paths:
        print("story_hunt: no listing page is on the box's allowed hosts: nothing sent")
        return 1
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "local_job.py"), "fetch", *paths],
                       capture_output=True, text=True)
    if r.returncode == 3:
        print("story_hunt: stop local is on: no hunt tonight and no cloud story search instead (Todd, Nov 29)")
        return 3
    print((r.stdout + r.stderr).strip())
    if r.returncode:
        return r.returncode
    save_state(state, f"hunt: jobs sent {date}")
    kinds = sum(1 for n in jobs if "-read-" in n)
    print(f"story_hunt: sent {len(jobs) - kinds} list and {kinds} read jobs for {date}")
    return 0


DRY = 7


def dry_feeds(state):
    return sorted(u for u, f in state.get("_feeds", {}).items() if f.get("ok", 0) >= DRY and not f.get("new"))


def blocked_hosts(stories_text):
    """Hosts the told bank marks `blocked: <host>`: Claude may not open them, so their candidates wait for the retry."""
    return {h.lower() for h in re.findall(r"\|\s*blocked: ([a-z0-9.-]+)", stories_text or "")}   # not "was blocked: ..."


def top(state, stories_text=""):
    """The top read-pass candidate not yet in the told bank and not on a host it marks blocked, or None."""
    held = blocked_hosts(stories_text)
    c = [(u, r) for u, r in state.items() if not u.startswith("_") and r.get("status") == "read-pass"
         and not known_in(u, stories_text)
         and (urllib.parse.urlparse(u).hostname or "") not in held and site(u) not in held]
    c.sort(key=lambda x: (int(x[1].get("claims", 0)), x[1].get("date", "")), reverse=True)
    return c[0] if c else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("send")
    s.add_argument("--date")
    sub.add_parser("merge")
    sub.add_parser("next")
    sub.add_parser("status")
    m = sub.add_parser("mark")
    m.add_argument("url")
    m.add_argument("verdict", choices=("added", "dropped", "failed"))
    m.add_argument("--why", default="")
    a = ap.parse_args(argv)
    if os.path.isdir(os.path.join(LANE, ".git")):
        lane_git("pull", "-q", "--rebase", "--autostash")   # tonight's answers and the latest state
    if a.cmd == "send":
        return cmd_send(a.date or today())
    state, report = merge()
    if a.cmd == "merge":
        save_state(state, "hunt: merge")
        print("story_hunt merge: " + json.dumps(report))
    elif a.cmd == "next":
        t = top(state, open(STORIES, encoding="utf-8").read() if os.path.exists(STORIES) else "")
        print(json.dumps({"url": t[0], **t[1]} if t else {}, indent=1))
    elif a.cmd == "status":
        counts = {}
        for u, r in state.items():
            if not u.startswith("_"):
                counts[r.get("status")] = counts.get(r.get("status"), 0) + 1
        print("story_hunt: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no candidates yet"))
        bank = open(STORIES, encoding="utf-8").read() if os.path.exists(STORIES) else ""
        held = [u for u, r in state.items() if not u.startswith("_") and r.get("status") == "read-pass" and (
            site(u) in blocked_hosts(bank) or (urllib.parse.urlparse(u).hostname or "") in blocked_hosts(bank))]
        if held:
            print(f"story_hunt: {len(held)} read-pass candidates held on a host the told bank marks blocked")
        dry = dry_feeds(state)
        if dry:   # a feed the box reads fine but that never yields (e.g. its links sit in CDATA): Todd hears of it
            print(f"story_hunt: feeds ok {DRY} nights or more with 0 new candidates, tell Todd: " + ", ".join(dry))
    elif a.cmd == "mark":
        url = norm(a.url)
        if url not in state:
            print(f"story_hunt: {url} is not a candidate")
            return 1
        state[url].update(status=a.verdict, checked=today(), why=a.why[:200])
        save_state(state, f"hunt: {a.verdict}")
        print(f"story_hunt: {url} {a.verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
