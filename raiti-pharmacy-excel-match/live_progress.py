"""Read-only catalog engine telemetry; publishes aggregate progress to private GitHub commit statuses."""
import json, os, re, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def publish(context, state, description):
    repo=os.environ.get("GITHUB_REPOSITORY","")
    sha=os.environ.get("GITHUB_SHA","")
    run=os.environ.get("GITHUB_RUN_ID","")
    token=os.environ.get("RAITI_PROGRESS_TOKEN","")
    if repo!="calibra-dev/keshavarz20-ops" or not re.fullmatch(r"[a-f0-9]{40}",sha) or not run.isdigit() or not token:
        raise RuntimeError("progress_configuration_missing")
    if len(description)>140:raise ValueError("progress_description_too_long")
    data=json.dumps({"context":context,"state":state,"description":description,"target_url":f"https://github.com/{repo}/actions/runs/{run}"}).encode()
    req=urllib.request.Request(f"https://api.github.com/repos/{repo}/statuses/{sha}",data=data,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","Content-Type":"application/json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"RaaytiProgress/1.0"},method="POST")
    with urllib.request.build_opener(NoRedirect).open(req,timeout=8) as response:
        result=json.loads(response.read(100_000))
        if response.status!=201 or any(result.get(k)!=v for k,v in {"context":context,"state":state,"description":description}.items()):
            raise RuntimeError("progress_readback_mismatch")

class LiveProgress:
    def __init__(self,path,total,stage="brand",interval=30,sender=publish,clock=time.monotonic):
        run=os.environ.get("GITHUB_RUN_ID","0")
        attempt=os.environ.get("GITHUB_RUN_ATTEMPT","1")
        if not run.isdigit() or not attempt.isdigit() or not re.fullmatch(r"[a-z0-9-]{1,30}",stage):
            raise ValueError("invalid_progress_context")
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.total=total
        self.context=f"raayti/progress/{stage}/{run}/{attempt}"
        self.sender=sender
        self.clock=clock
        self.interval=max(30,interval)
        self.started=clock()
        self.last=None
        self.sent=0
        self.errors=0

    def update(self,*,done,unique_ids,current,page,requests,errors,phase="running",force=False,required=False):
        if not (0<=done<=self.total and 0<=current<=self.total and min(unique_ids,page,requests,errors)>=0):
            raise ValueError("invalid_progress_counts")
        if phase not in ("starting","running","finished","partial","blocked","failed"):
            raise ValueError("invalid_progress_phase")
        now=self.clock()
        stamp=datetime.now(timezone.utc).isoformat(timespec="seconds")
        record={"total":self.total,"processed":done,"remaining":self.total-done,"unique_ids":unique_ids,"current":current,"page":page,"requests":requests,"errors":errors,"phase":phase,"updated_at":stamp,"elapsed_seconds":max(0,int(now-self.started)),"context":self.context}
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(record,indent=2),encoding="utf-8")
        tmp.replace(self.path)
        terminal=phase in ("finished","partial","blocked","failed")
        if not force and self.last is not None and now-self.last<self.interval:return False
        # GitHub permits 1000 statuses per commit/context. Reserve terminal update.
        if self.sent>=998 and not terminal:return False
        desc=f"{phase} done={done}/{self.total} ids={unique_ids} cur={current} page={page} req={requests} err={errors} sec={record['elapsed_seconds']}"
        state="success" if phase=="finished" else "failure" if terminal else "pending"
        self.last=now
        self.sent+=1
        try:
            self.sender(self.context,state,desc)
            self.errors=0
            print("PROGRESS",desc,flush=True)
            return True
        except Exception as exc:
            self.errors+=1
            print("PROGRESS_PUBLISH_FAILED",type(exc).__name__,flush=True)
            if required:raise RuntimeError("live_progress_unavailable") from None
            return False

def selftest():
    import tempfile
    sent=[]
    elapsed=[0]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"progress.json"
        p=LiveProgress(path,152,sender=lambda *args:sent.append(args),clock=lambda:elapsed[0])
        p.update(done=0,unique_ids=0,current=1,page=0,requests=0,errors=0,phase="starting",required=True)
        elapsed[0]=12
        p.update(done=0,unique_ids=9,current=1,page=1,requests=1,errors=0)
        assert len(sent)==1 and json.loads(path.read_text())["unique_ids"]==9
        elapsed[0]=31
        p.update(done=1,unique_ids=25,current=2,page=1,requests=3,errors=0)
        assert len(sent)==2 and "done=1/152 ids=25" in sent[-1][2]
        p.update(done=1,unique_ids=25,current=2,page=1,requests=4,errors=1,phase="blocked",force=True)
        assert sent[-1][1]=="failure" and len(sent)==3
        assert json.loads(path.read_text())["remaining"]==151
        failing=LiveProgress(Path(d)/"failed.json",1,sender=lambda *args:(_ for _ in ()).throw(OSError("test")))
        try:failing.update(done=0,unique_ids=0,current=1,page=0,requests=0,errors=0,required=True)
        except RuntimeError:pass
        else:raise AssertionError("required first publication did not fail closed")
    print("LIVE_PROGRESS_SELFTEST_PASS",flush=True)

if __name__=="__main__":
    selftest()
