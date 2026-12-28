"""Bounded recovery of unresolved, previously public products. Never revisit access holds."""
import ast,base64,json,os,re,subprocess,sys,time,urllib.request
from pathlib import Path
from urllib.parse import urlencode

REPO="calibra-dev/keshavarz20-ops"
CONTROL_BRANCH="raiti-hosseini-6028-export-20261227"
ENGINES={
 "01":(52100373028,CONTROL_BRANCH,"research-input/progress/hosseini-52100373028.json","hosseini-checkpoint-","research-input/hosseini_optional_specs_resume.py","0342b56661bc775be8ca3cd7dd5d1b38b9781ba9"),
 "02":(52123474549,"raiti-export-engine-02","research-input/engine-02/progress/52123474549.json","engine-02-checkpoint-","research-input/engine-02/export.py","9213678134127c69065179fe483701dba13afb12"),
 "03":(52132250395,"raiti-export-engine-03","research-input/engine-03/progress/52132250395.json","engine-03-checkpoint-","research-input/engine-03/export.py","5cb978319ef9e947e21abd4666fb0dd9a4a1aca1"),
}
def api(path,query=None):
    assert os.environ["GITHUB_REPOSITORY"]==REPO
    url="https://api.github.com/repos/"+REPO+path+("?" + urlencode(query) if query else "")
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+os.environ["RECOVERY_TOKEN"],"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    with urllib.request.urlopen(req,timeout=20) as f:return json.load(f)
def read_original(n):
    run,branch,path,*_=ENGINES[n]
    status=api("/actions/runs/"+str(run))
    data=api("/contents/"+path,{"ref":branch})
    report=json.loads(base64.b64decode(data["content"]))
    assert str(report["run_id"])==str(run),"Report/run mismatch"
    return status,report
def admission():
    for n in ENGINES:
        run,r=read_original(n)
        assert r.get("phase") not in ("blocked","error","diagnostic_hold","navigation_hold") and r.get("current_status")!="BLOCKED","Source restriction reported by engine "+n
        assert not r.get("stop_reason") and not r.get("error"),"Unresolved source restriction or failure in engine "+n
        if run["status"]=="completed":
            assert r["phase"] in ("finished","stopped","batch_uploaded"),"No durable final checkpoint in engine "+n
    print("SOURCE_ADMISSION_OK",flush=True)
def output(k,v):
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:f.write(k+"="+str(v)+"\n")
def prepare(n):
    assert os.environ["GITHUB_REF_NAME"]==CONTROL_BRANCH
    deadline=time.monotonic()+90*60
    while True:
        admission()
        run,r=read_original(n)
        if run["status"]=="completed":break
        assert time.monotonic()<deadline,"Original engine not finished within bounded wait"
        print("Original engine",n,"still running; checked",r["checked_unique"],"/",r["total"],flush=True)
        time.sleep(60)
    assert r["remaining_unchecked"]==0 and r["durable_successful"]==r["successful"]==r["delivery_products"],"Original run has not fully scanned and packaged the input"
    assert r["phase"] in ("stopped","finished"),"Final checkpoint not published"
    name=ENGINES[n][3]+str(r["batch"])
    artifacts=api("/actions/runs/"+str(ENGINES[n][0])+"/artifacts",{"per_page":100})["artifacts"]
    matches=[a for a in artifacts if a["name"]==name and not a["expired"]]
    assert len(matches)==1,"Exact final checkpoint missing or ambiguous"
    output("artifact",name)
    output("batch",int(r["batch"])+1)
    output("baseline",r["successful"])
    print("Verified original checkpoint",n,name,matches[0]["id"],"successful",r["successful"],"unresolved",r["unresolved"],flush=True)

# The eligibility predicate is also inserted into the existing, verified exporter.
ELIGIBILITY = '''def recovery_eligible(row):
    if row.get("status") not in ("DEFERRED_MISSING_DESCRIPTION","FAILED"):return False
    trace=row.get("navigation_trace") or {}
    if trace.get("holds") or trace.get("global_block"):return False
    if row.get("http_status") in (401,403,429,503):return False
    if re.search(r"login|sso|authentication|access denied|access restrict|permission|robots|challenge|region|current location|HTTP (401|403|429|503)",str(row.get("error","")),re.I):return False
    return True
def pending_ids(state):
    attempted=set(state.get("deferred_recovery_attempted",[]))
    return [pid for pid in ids if pid in state["failed"] and pid not in attempted and recovery_eligible(state["failed"][pid])]

'''
def write_json(path,d):
    Path(path).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
def manifest(n,s,path):
    scope={"engine":"engine-"+n,"baseline_successful":sum(v=="PASS" for v in s["done"].values()),"remaining":[{"dkp":pid,"status":r["status"],"reason":r.get("error","")} for pid,r in sorted(s["failed"].items(),key=lambda x:int(x[0]))]}
    write_json(path,scope)
def patch(n):
    src=Path(ENGINES[n][4])
    assert subprocess.check_output(["git","hash-object",str(src)],text=True).strip()==ENGINES[n][5],"Exporter source changed"
    s=json.loads(Path("previous/checkpoint.json").read_text())
    assert not s["blocked"] and not s["carry_ids"] and s["delivered"]==len(s["seen"])
    assert int(os.environ["BASELINE"])==len(s["seen"])
    assert int(os.environ["NEXT_BATCH"])==s["last_batch"]+1
    assert len(s["done"])+len(s["failed"])==(6028 if n=="01" else 3729)
    assert not s.get("deferred_recovery_attempted"),"Recovery already attempted"
    code=src.read_text(encoding="utf-8")
    a=code.index("def pending_ids(state):")
    b=code.index("def snapshot(page):",a)
    code=code[:a]+ELIGIBILITY+code[b:]
    ns={"re":re,"ids":["1","2","3","4","5","6"]}
    exec(compile(ELIGIBILITY,"<eligibility>","exec"),ns)
    fixture={"failed":{"1":{"status":"DEFERRED_MISSING_DESCRIPTION"},"2":{"status":"DEFERRED_PUBLIC_ACCESS"},"3":{"status":"FAILED","error":"HTTP 403"},"4":{"status":"FAILED","error":"navigation timeout"},"5":{"status":"FAILED","navigation_trace":{"holds":[1]}},"6":{"status":"FAILED"}},"deferred_recovery_attempted":["6"]}
    assert ns["pending_ids"](fixture)==["1","4"],"Recovery selection regression"
    eligible=[pid for pid,r in s["failed"].items() if ns["recovery_eligible"](r)]
    write_json("recovery-selection.json",{"engine":"engine-"+n,"baseline_successful":len(s["seen"]),"eligible_ids":eligible,"access_holds_excluded_from_retry":[pid for pid,r in s["failed"].items() if not ns["recovery_eligible"](r)]})
    manifest(n,s,"recovery-remaining.json")
    marker='    if pid in retry_ids and pid not in state["retry_attempted"]:state["retry_attempted"].append(pid)'
    assert code.count(marker)==1
    code=code.replace(marker,marker+'\n    if pid not in state.setdefault("deferred_recovery_attempted",[]):state["deferred_recovery_attempted"].append(pid)')
    # Standard pages may also publish exact-SKU structured properties; only use
    # the existing title/image/identity-verified selector, never invent a field.
    marker='                allrows=[r for s in specs for r in s["rows"]]\n'
    assert code.count(marker)==1
    code=code.replace(marker,marker+'''                recovery_structured=False
                if not allrows and not alt:
                    evidence,candidates=public_product_evidence(page,pid)
                    exact_structured=choose_public_product(evidence,candidates)
                    if exact_structured and title_key(exact_structured["title"])==title_key(title):
                        specs=exact_structured["sections"]
                        allrows=[r for s in specs for r in s["rows"]]
                        recovery_structured=bool(allrows)
                        desc=desc or usable_description(exact_structured.get("description"),title)
''')
    marker='                if alt and alt.get("source_price_display"):data["source_price_display"]=alt["source_price_display"]'
    assert code.count(marker)==1
    code=code.replace(marker,marker+'\n                if recovery_structured:data["specifications_status"]="source_structured_properties_not_independently_verified"')
    if n!="01":
        marker='ENGINE_BRANCH="raiti-export-engine-'+n+'"'
        assert code.count(marker)==1
        code=code.replace(marker,'ENGINE_BRANCH="'+CONTROL_BRANCH+'"')
        marker='self.path=str(ENGINE_ROOT/"progress"/(run+".json"))'
    else:
        marker='self.path="research-input/progress/hosseini-"+run+".json"'
    assert code.count(marker)==1
    code=code.replace(marker,'self.path="research-input/deferred-recovery/progress/engine-'+n+'-"+run+".json"')
    compile(code,str(src),"exec")
    src.write_text(code,encoding="utf-8")
    output("eligible",len(eligible))
    print("RECOVERY_SELECTION",n,"eligible",len(eligible),"access_or_restriction_holds",len(s["failed"])-len(eligible),"selection selftest PASS",flush=True)

def result(n):
    old=json.loads(Path("previous/checkpoint.json").read_text())
    selection=json.loads(Path("recovery-selection.json").read_text())
    if not selection["eligible_ids"]:
        print("No eligible public-data recovery targets; access holds preserved",flush=True);return
    s=json.loads(Path("batch-output/checkpoint.json").read_text())
    report=json.loads(Path("batch-output/individual-report.json").read_text())
    assert all(s["done"].get(k)==v for k,v in old["done"].items()),"Existing product state changed"
    assert all(s["seen"].get(k)==v for k,v in old["seen"].items()),"Existing product identities changed"
    assert set(s["deferred_recovery_attempted"])<=set(selection["eligible_ids"]),"Out-of-scope retry"
    assert all(s["failed"].get(pid)==old["failed"][pid] for pid in selection["access_holds_excluded_from_retry"]),"Access hold changed"
    manifest(n,s,"recovery-remaining.json")
    write_json("recovery-result.json",{"engine":"engine-"+n,"recovered":len(s["seen"])-len(old["seen"]),"successful_total":len(s["seen"]),"durable_products":s["delivered"]+len(s["carry_ids"]),"supplement_packages":report["delivery_packages"],"remaining_unresolved":len(s["failed"]),"blocked":s["blocked"],"stop_reason":report.get("stop_reason"),"attempted":len(s["deferred_recovery_attempted"])})
    assert not s["blocked"] and not report.get("stop_reason"),"Source restriction or interrupted recovery; stop"
    assert set(s["deferred_recovery_attempted"])==set(selection["eligible_ids"]),"Not all eligible targets checked"
    assert s["delivered"]==len(s["seen"]) and not s["carry_ids"],"Supplement not fully packaged"
    print("RECOVERY_RESULT",Path("recovery-result.json").read_text(),flush=True)

if __name__=="__main__":
    command,n=sys.argv[1:]
    assert n in ENGINES
    {"prepare":prepare,"admit":lambda n:admission(),"patch":patch,"result":result}[command](n)
