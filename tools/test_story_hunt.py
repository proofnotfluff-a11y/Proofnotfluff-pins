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
state, rep = sh.merge(state={}, stories_text="| x | https://www.roofingcontractor.com/articles/3-already-told |")
check("only the one provable article kept", [u for u in state if not u.startswith("_")] == [sh.norm(A1)], str(state))
check("each drop reason counted", rep["dropped"] == {"host not allowed": 2, "other site than the feed": 1,
                                                     "listing page, not an article": 2, "already known": 1,
                                                     "contact details": 1, "not an item": 1}, str(rep))
state2, rep2 = sh.merge(state=state, stories_text="")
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
state, rep = sh.merge(state=state, stories_text="")
check("the passing read becomes read-pass", state[sh.norm(A1)]["status"] == "read-pass" and rep["passed"] == 1, str(rep))
t = sh.top(state)
check("next gives the read-pass candidate with its answers", t and t[0] == sh.norm(A1) and t[1]["test"]["dollars"] == ["$11,500"])
check("a candidate on a host the bank marks blocked waits", sh.top(state, "| x | open: blocked: roofingcontractor.com |") is None)
check("a forum is never a host, even if ALLOWED lists it",
      not sh.host_ok("https://www.contractortalk.com/threads/5-x", ("contractortalk.com",)))
st = {"_seen": {}, "https://www.roofingcontractor.com/articles/9-bad": {"status": "sent-read", "read": "hunt-night-read-2026-12-01-r1"}}
write("hunt-night-read-2026-12-01-r1", {"status": "ok", "pages": [{"status": "ok"}], "output": {"act": "x", "claims": "oops",
                                        "worse": None, "sides": 3, "dollars": {"a": 1}, "ending": ["y"]}})
try:
    st, r = sh.merge(state=st, stories_text="")
    check("a malformed read is a failed read, not a crash", st["https://www.roofingcontractor.com/articles/9-bad"]["status"] == "box-failed")
except Exception as e:
    check("a malformed read is a failed read, not a crash", False, repr(e))
conf2 = json.load(open(sh.CONF, encoding="utf-8"))
check("hunt.json lists only feeds, none a forum", conf2["lists"] and all(
    ("/rss" in u or u.endswith(".xml")) and not sh.on((sh.urllib.parse.urlparse(u).hostname or ""), sh.FORUMS)
    for u in conf2["lists"]), str(conf2["lists"]))
check("an empty lane gives no hosts, so nothing is sent", sh.allowed_hosts(tempfile.mkdtemp()) == ())
src = open(sh.__file__, encoding="utf-8").read() + open(__file__, encoding="utf-8").read()
check("no em or en dash in the tool", chr(0x2014) not in src and chr(0x2013) not in src)
print(f"test_story_hunt: {len(fails)} failed")
sys.exit(1 if fails else 0)
