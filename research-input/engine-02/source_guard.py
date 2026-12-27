"""Shared source admission check. Run only while holding the repository source lock."""
import json,os,urllib.request,urllib.error,sys
from urllib.parse import urlencode
REPO="calibra-dev/keshavarz20-ops"
ENGINE="engine-02"
PEER="03"
HOST="https://api.github.com/repos/"+REPO
def api(path,query=None,missing=False):
    assert os.environ["GITHUB_REPOSITORY"]==REPO
    url=HOST+path+("?" + urlencode(query) if query else "")
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+os.environ["RAITI_PROGRESS_TOKEN"],"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.urlopen(req,timeout=20) as f:return json.load(f)
    except urllib.error.HTTPError as ex:
        if missing and ex.code==404:return None
        raise

def check_report(report):
    if not report:return
    if report.get("phase") in ("blocked","error","diagnostic_hold","navigation_hold"):
        raise SystemExit("Source admission held: previous engine has an unresolved access or execution restriction")
    if report.get("stop_reason") or report.get("error"):
        raise SystemExit("Source admission held: previous engine stopped; review evidence before new requests")
    if report.get("phase") in ("starting","extracting","packaged_pending_upload"):
        raise SystemExit("Source admission held: previous engine did not publish a completed checkpoint")

def get_progress(branch,path):
    import base64
    response=api("/contents/"+path,{"ref":branch},missing=True)
    return json.loads(base64.b64decode(response["content"])) if response else None

if sys.argv[1:]==["selftest"]:
    for phase in ("blocked","error","extracting","packaged_pending_upload"):
        try:check_report({"phase":phase})
        except SystemExit:pass
        else:raise AssertionError("Unsafe phase admitted")
    try:check_report({"phase":"stopped","stop_reason":"restricted"})
    except SystemExit:pass
    else:raise AssertionError("Stopped source admitted")
    check_report({"phase":"batch_uploaded"})
    check_report({"phase":"finished"})
    check_report({"phase":"stopped","stop_reason":None})
    print("SOURCE_GUARD SELFTEST PASS")
    sys.exit(0)

assert sys.argv[1:]==["admit"]
first=api("/actions/runs/52100373028")
if first["status"]!="completed":
    raise SystemExit("Source admission held: original engine is still running")
report=get_progress("raiti-hosseini-6028-export-20261227","research-input/progress/hosseini-52100373028.json")
if not report:raise SystemExit("Source admission held: original engine report unavailable")
check_report(report)
# A peer with only offline setup may have no report; the shared concurrency
# lock prohibits overlapping live batches. Do not retry an access restriction
# using a different runner.
peer_branch="raiti-export-engine-"+PEER
runs=api("/actions/runs",{"branch":peer_branch,"per_page":20})["workflow_runs"]
for run in runs:
    if run["name"]!="Raayti engine-"+PEER+" export":continue
    report=get_progress(peer_branch,"research-input/engine-"+PEER+"/progress/"+str(run["id"])+".json")
    if report:check_report(report)
    elif run["status"]=="completed" and run["conclusion"] not in ("success","cancelled"):
        raise SystemExit("Source admission held: peer failed without a progress record")
    break
print("SOURCE_ADMISSION_OK",ENGINE,flush=True)
