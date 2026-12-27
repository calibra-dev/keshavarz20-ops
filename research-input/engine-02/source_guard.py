"""Shared source admission check. Allows independent workers; stops on explicit source restrictions."""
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

class SourceAdmissionHold(RuntimeError):
    """Stop rather than work around a source restriction or unverified access state."""

def check_report(report, active=False):
    if not report:
        return
    if report.get("phase") in ("blocked","error","diagnostic_hold","navigation_hold") or report.get("current_status")=="BLOCKED":
        raise SourceAdmissionHold("Source admission held: another engine reported an unresolved restriction")
    if report.get("stop_reason") or report.get("error"):
        raise SourceAdmissionHold("Source admission held: another engine stopped; review evidence before new requests")
    if not active and report.get("phase") in ("starting","extracting","packaged_pending_upload"):
        raise SourceAdmissionHold("Source admission held: previous engine did not publish a completed checkpoint")

def get_progress(branch,path):
    import base64
    response=api("/contents/"+path,{"ref":branch},missing=True)
    return json.loads(base64.b64decode(response["content"])) if response else None

def admit():
    first=api("/actions/runs/52100373028")
    report=get_progress("raiti-hosseini-6028-export-20261227","research-input/progress/hosseini-52100373028.json")
    if not report:
        raise SourceAdmissionHold("Source admission held: original engine report unavailable")
    check_report(report,active=first["status"]!="completed")
    peer_branch="raiti-export-engine-"+PEER
    runs=api("/actions/runs",{"branch":peer_branch,"per_page":20})["workflow_runs"]
    for run in runs:
        if run["name"]!="Raayti engine-"+PEER+" export":
            continue
        report=get_progress(peer_branch,"research-input/engine-"+PEER+"/progress/"+str(run["id"])+".json")
        if report:
            check_report(report,active=run["status"]!="completed")
        elif run["status"]=="completed" and run["conclusion"] not in ("success","cancelled"):
            raise SourceAdmissionHold("Source admission held: peer failed without a progress record")
        break
    print("SOURCE_ADMISSION_OK",ENGINE,flush=True)

def selftest():
    for phase in ("blocked","error","diagnostic_hold","navigation_hold"):
        for active in (False,True):
            try:check_report({"phase":phase},active=active)
            except SourceAdmissionHold:pass
            else:raise AssertionError("Unsafe phase admitted")
    for phase in ("starting","extracting","packaged_pending_upload"):
        check_report({"phase":phase},active=True)
        try:check_report({"phase":phase},active=False)
        except SourceAdmissionHold:pass
        else:raise AssertionError("Incomplete checkpoint admitted")
    for report in ({"phase":"stopped","stop_reason":"restricted"},{"phase":"extracting","current_status":"BLOCKED"}):
        try:check_report(report,active=True)
        except SourceAdmissionHold:pass
        else:raise AssertionError("Restricted source admitted")
    check_report({"phase":"batch_uploaded"})
    check_report({"phase":"finished"})
    check_report({"phase":"stopped","stop_reason":None})
    print("SOURCE_GUARD SELFTEST PASS")

if __name__=="__main__":
    if sys.argv[1:]==["selftest"]:
        selftest()
    else:
        assert sys.argv[1:]==["admit"]
        admit()
