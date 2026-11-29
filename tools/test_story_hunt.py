#!/usr/bin/env python3
"""Self-check for tools/story_hunt.py on a throwaway lane: code keeps only what it can prove. Prints PASS/FAIL lines;
exit 1 on any FAIL. No network, no git push (the throwaway lane has no .git)."""
import json, os, sys, tempfile

lane = tempfile.mkdtemp(prefix="lane-")
os.environ["PNF_LOCAL_JOBS"] = lane
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story_hunt as sh  # noqa: E402
import local_job  # noqa: E402

os.makedirs(os.path.join(lane, "scripts"))
os.makedirs(os.path.join(lane, "answers"))
open(os.path.join(lane, "scripts", "fetcher.py"), "w").write(
    'ALLOWED = (  # test\n    "roofingcontractor.com", "ftc.gov",\n)\n')
fails = []
D = "2026-12-01"   # fixed "today" so the caps never age the test rows


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def write(name, ans):
    json.dump(ans, open(os.path.join(lane, "answers", name + ".json"), "w"))


L = "https://www.roofingcontractor.com/rss/topic/2700-roofing-news"
A1 = "https://www.roofingcontractor.com/articles/1-roofer-took-deposits"
write("hunt-night-list-2026-11-29-r1", {"status": "ok", "pages": [{"url": L, "status": "ok"}], "output": {"items": [
    {"url": A1, "what": "a roofer took deposits and left"},
    {"url": "https://www.example.com/articles/2-x", "what": "host not allowed"},
    {"url": "https://www.ftc.gov/news-events/news/press-releases/2026/x", "what": "other site than the page"},
    {"url": "https://www.roofingcontractor.com/keywords/8441-crime", "what": "a listing page"},
    {"url": "https://www.roofingcontractor.com/articles/3-already-told", "what": "in STORIES"},
    {"url": "https://www.roofingcontractor.com/articles/4-call", "what": "call 555-123-4567"},
    {"url": "https://www.roofingcontractor.com/keyword/roofing-scams", "what": "a singular keyword listing"},
    "not a dict",
    {"url": "https://www.contractortalk.com/threads/5-x", "what": "a forum thread"}]}})

check("allowed hosts read from the lane's fetcher.py", sh.allowed_hosts() == ("roofingcontractor.com", "ftc.gov"))
state, rep = sh.merge(state={}, stories_text="| x | https://www.roofingcontractor.com/articles/3-already-told |", day=D)
check("only the one provable article kept", [u for u in state if not u.startswith("_")] == [sh.norm(A1)], str(state))
check("each drop reason counted", rep["dropped"] == {"host not allowed": 2, "other site than the feed": 1,
                                                     "listing page, not an article": 2, "already known": 1,
                                                     "contact details": 1, "not an item": 1}, str(rep))
state2, rep2 = sh.merge(state=state, stories_text="", day=D)
check("a list answer is merged once", rep2["lists"] == 0 and rep2["new"] == 0, str(rep2))

conf = {"lists": [L, "https://www.example.com/news"], "reads_per_night": 6}
jobs = sh.build_jobs(state, "2026-11-30", conf, sh.allowed_hosts())
names = sorted(jobs)
check("list job only for allowed listing pages, read job for the new candidate",
      names == ["hunt-night-list-2026-11-30-r1", "hunt-night-read-2026-11-30-r1"], str(names))
bad = [n for n, j in jobs.items() if local_job.problems(j, n)]
check("every job passes local_job's own checks", not bad, str([local_job.problems(jobs[n], n) for n in bad]))
check("the candidate is marked sent-read", state[sh.norm(A1)]["status"] == "sent-read")

good = {"act": "he strips the roof", "worse": ["rain comes in", "she is billed again"], "sides": ["roofer", "homeowner"],
        "dollars": ["$11,500"], "ending": "charged in April 2018",
        "claims": [{"claim": f"c{i}", "sentence": f"s{i}"} for i in range(12)]}
ok, why = sh.judge_read(good)
check("a full read passes", ok, why)
for field, val, expect in (("claims", good["claims"][:11], "claims 11 of 12"), ("dollars", ["about eleven grand"], "dollar figure"),
                           ("worse", ["only once"], "worse twice"), ("ending", "", "ending")):
    ok, why = sh.judge_read(dict(good, **{field: val}))
    check(f"a read missing {expect} fails", not ok and expect in why, why)

write("hunt-night-read-2026-11-30-r1", {"status": "ok", "pages": [{"url": A1, "status": "ok"}], "output": good})
state, rep = sh.merge(state=state, stories_text="", day=D)
check("the passing read becomes read-pass", state[sh.norm(A1)]["status"] == "read-pass" and rep["passed"] == 1, str(rep))
t = sh.top(state)
check("next gives the read-pass candidate with its answers", t and t[0] == sh.norm(A1) and t[1]["test"]["dollars"] == ["$11,500"])
check("a candidate on a host the bank marks blocked waits", sh.top(state, "| x | blocked: roofingcontractor.com, Nov 30 |") is None)
check("a forum is never a host, even if ALLOWED lists it",
      not sh.host_ok("https://www.contractortalk.com/threads/5-x", ("contractortalk.com",)))
st = {"_seen": {}, "https://www.roofingcontractor.com/articles/9-bad": {"status": "sent-read", "read": "hunt-night-read-2026-12-01-r1", "date": "2026-11-30"}}
write("hunt-night-read-2026-12-01-r1", {"status": "ok", "pages": [{"status": "ok"}], "output": {"act": "x", "claims": "oops",
                                        "worse": None, "sides": 3, "dollars": {"a": 1}, "ending": ["y"]}})
try:
    st, r = sh.merge(state=st, stories_text="", day=D)
    check("a malformed read is a failed read, not a crash", st["https://www.roofingcontractor.com/articles/9-bad"]["status"] == "box-failed")
except Exception as e:
    check("a malformed read is a failed read, not a crash", False, repr(e))
conf2 = json.load(open(sh.CONF, encoding="utf-8"))
check("hunt.json lists only feeds, none a forum", conf2["lists"] and all(
    ("/rss" in u or u.endswith(".xml")) and not sh.on((sh.urllib.parse.urlparse(u).hostname or ""), sh.FORUMS)
    for u in conf2["lists"]), str(conf2["lists"]))
check("an empty lane gives no hosts, so nothing is sent", sh.allowed_hosts(tempfile.mkdtemp()) == ())

# review 2 cases: told rows are never picked again, bad answers never crash, counts and caps hold
st = {"https://www.roofingcontractor.com/articles/1-roofer-took-deposits": {"status": "read-pass", "claims": 13, "date": D}}
check("next skips a candidate the told bank already holds",
      sh.top(st, "| Nov 30 | x | ... | https://www.roofingcontractor.com/articles/1-roofer-took-deposits | Ready |") is None)
write("hunt-night-list-2026-12-01-r1", ["not", "a", "dict"])
write("hunt-night-list-2026-12-01-r2", {"status": "ok", "pages": [None], "output": {"items": []}})
open(os.path.join(lane, "answers", "hunt-night-read-2026-12-01-r2.json"), "w").write("{not json")
st = {"https://www.roofingcontractor.com/articles/10-x": {"status": "sent-read", "read": "hunt-night-read-2026-12-01-r2",
                                                          "date": "2026-11-30"}}
try:
    st, r = sh.merge(state=st, stories_text="", day=D)
    check("a list answer that is an array or has a null page is a failed list, not a crash",
          r["dropped"].get("list not ok", 0) >= 2, str(r))
    check("a read answer file that will not parse fails its candidate",
          st["https://www.roofingcontractor.com/articles/10-x"]["status"] == "box-failed"
          and "unreadable" in st["https://www.roofingcontractor.com/articles/10-x"]["why"])
except Exception as e:
    check("a list answer that is an array or has a null page is a failed list, not a crash", False, repr(e))
padded = dict(good, claims=good["claims"] + [{"claim": "", "sentence": ""}] * 10)
write("hunt-night-read-2026-12-01-r3", {"status": "ok", "pages": [{"status": "ok"}], "output": padded})
st = {"https://www.roofingcontractor.com/articles/11-x": {"status": "sent-read", "read": "hunt-night-read-2026-12-01-r3",
                                                          "date": "2026-11-30"}}
st, r = sh.merge(state=st, stories_text="", day=D)
check("the stored claim count is the filled count, not the raw one",
      st["https://www.roofingcontractor.com/articles/11-x"]["claims"] == 12, str(st))
st = {"https://www.roofingcontractor.com/articles/12-x": {"status": "sent-read", "read": "hunt-night-read-2026-11-20-r1",
                                                          "date": "2026-11-19"}}
sh.expire(st, D)
check("a read with no answer after 4 days fails instead of waiting for ever",
      st["https://www.roofingcontractor.com/articles/12-x"]["status"] == "box-failed")
big = {f"https://www.roofingcontractor.com/articles/n{i}": {"status": "new", "date": "2026-11-30"} for i in range(600)}
big["https://www.roofingcontractor.com/articles/old"] = {"status": "new", "date": "2026-11-01"}
big["https://www.roofingcontractor.com/articles/done"] = {"status": "dropped", "date": "2026-09-01"}
big["https://www.roofingcontractor.com/articles/keep"] = {"status": "read-pass", "date": "2026-11-20"}
big["_seen"] = {"hunt-night-list-2026-09-01-r1": True, "hunt-night-list-2026-11-30-r1": True}
sh.cap(big, D)
rows = [u for u in big if not u.startswith("_")]
check("cap: at most 500 rows, old new and old finished rows gone, a read-pass row kept, old seen names pruned",
      len(rows) <= 500 and "https://www.roofingcontractor.com/articles/old" not in big
      and "https://www.roofingcontractor.com/articles/done" not in big
      and "https://www.roofingcontractor.com/articles/keep" in big and list(big["_seen"]) == ["hunt-night-list-2026-11-30-r1"],
      f"{len(rows)} rows, seen {list(big['_seen'])}")

st = {"_feeds": {"https://www.ftc.gov/feeds/press-release.xml": {"ok": 7, "new": 0},
                 "https://www.roofingcontractor.com/rss/topic/2700-roofing-news": {"ok": 9, "new": 2}}}
check("a feed ok 7 nights with 0 new is named for Todd, a yielding feed is not",
      sh.dry_feeds(st) == ["https://www.ftc.gov/feeds/press-release.xml"])
check("the first merge counted the feed answer and its two new candidates (no told bank given)",
      sh.merge(state={}, stories_text="", day=D)[0]["_feeds"].get(sh.norm(L)) == {"ok": 1, "new": 2}, str(sh.merge(state={}, stories_text="", day=D)[0].get("_feeds")))

write("hunt-night-list-2026-09-01-r1", {"status": "ok", "pages": [{"url": L, "status": "ok"}], "output": {"items": [
    {"url": "https://www.roofingcontractor.com/articles/99-old", "what": "an old item"}]}})
seen_now = {n: True for n, _ in sh.answers(sh.LIST_RE) if not n.endswith("2026-09-01-r1")}
st = {"_feeds": {sh.norm(L): {"ok": 3, "new": 0}}, "_seen": dict(seen_now)}
lists = []
for _ in range(2):
    st, r = sh.merge(state=st, stories_text="| x |", day=D)
    lists.append(r["lists"])
check("a list answer over 60 days old is never merged again, so the dry-feed count stays true",
      lists == [0, 0] and st["_feeds"][sh.norm(L)] == {"ok": 3, "new": 0}
      and "https://www.roofingcontractor.com/articles/99-old" not in st, f"{lists} {st.get('_feeds')}")
bank = "| Nov 18 | x | y | z | https://www.wafb.com/a | Ready (was blocked: www.wafb.com; host open on retry Nov 29) |\n| Nov 20 | x | y | z | https://www.kare11.com/b | blocked: www.kare11.com, Nov 28 |"
check("a reopened host is not held, a blocked one is", sh.blocked_hosts(bank) == {"www.kare11.com"}, str(sh.blocked_hosts(bank)))
dup = dict(good, claims=[{"claim": "same", "sentence": "same"}] * 12)
check("12 copies of one claim fail the 12-claim bar", not sh.judge_read(dup)[0])
st = {"https://www.roofingcontractor.com/articles/14-x": {"status": "read-pass", "date": "2026-09-01"}}
sh.cap(st, D)
check("a read-pass row over 60 days old is capped", not st)

# send, save_state, mark and main, with local_job stubbed (no network, no push to a real remote)
real_run, calls = sh.subprocess.run, []


def stub(code):
    def run(cmd, *a, **k):
        if len(cmd) > 1 and str(cmd[1]).endswith("local_job.py"):
            calls.append(cmd)
            return sh.subprocess.CompletedProcess(cmd, code, "queued", "")
        return real_run(cmd, *a, **k)
    return run


sh.subprocess.run = stub(3)
check("send with stop local on: exit 3, no cloud search", sh.cmd_send("2026-12-02") == 3 and len(calls) == 1)
sh.subprocess.run = stub(0)
os.makedirs(os.path.join(lane, "fetch"), exist_ok=True)
check("send queues once", sh.cmd_send("2026-12-03") == 0 and len(calls) == 2)
open(os.path.join(lane, "fetch", "hunt-night-list-2026-12-03-r1.json"), "w").write("{}")
check("send twice the same night queues nothing more", sh.cmd_send("2026-12-03") == 0 and len(calls) == 2)
check("save_state with no lane clone writes nothing", not os.path.exists(sh.STATE))
saved = sh.LANE
sh.LANE = tempfile.mkdtemp()
check("send with no lane: exit 3 and nothing queued", sh.cmd_send("2026-12-04") == 3 and len(calls) == 2)
sh.LANE = saved
real_run(["git", "init", "-q", lane])
real_run(["git", "-C", lane, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x"])
sh.save_state({"https://www.roofingcontractor.com/articles/13-x": {"status": "read-pass", "date": D}}, "test")
check("save_state with a lane writes state.json (its push fails here and is said)", os.path.exists(sh.STATE))
check("mark records a verdict", sh.main(["mark", "https://www.roofingcontractor.com/articles/13-x", "added", "--why", "ok"]) == 0
      and json.load(open(sh.STATE))["https://www.roofingcontractor.com/articles/13-x"]["status"] == "added")
check("mark refuses a url that is not a candidate", sh.main(["mark", "https://www.roofingcontractor.com/articles/zz", "dropped"]) == 1)
check("status runs", sh.main(["status"]) == 0)
open(sh.STATE, "w").write("{broken")
check("a state.json that will not parse does not crash next or status",
      sh.main(["next"]) == 0 and sh.main(["status"]) == 0)
sh.subprocess.run = real_run
src = open(sh.__file__, encoding="utf-8").read() + open(__file__, encoding="utf-8").read()
check("no em or en dash in the tool", chr(0x2014) not in src and chr(0x2013) not in src)
print(f"test_story_hunt: {len(fails)} failed")
sys.exit(1 if fails else 0)
