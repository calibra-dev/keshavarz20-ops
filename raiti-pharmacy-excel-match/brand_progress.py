"""Live progress and recoverable ID snapshot for the private Raayti brand engine."""
import base64, datetime, json, os, re, threading, time, urllib.error, urllib.request
from pathlib import Path

class ReportingError(RuntimeError):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

class GitHubSink:
    """One bounded private-repo Contents API write per heartbeat; no NestAPI calls."""
    def __init__(self):
        self.repo = os.environ["GITHUB_REPOSITORY"]
        self.run_id = os.environ["GITHUB_RUN_ID"]
        self.attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
        self.token = os.environ["PROGRESS_TOKEN"]
        self.branch = "raiti-nestapi-progress"
        if self.repo != "calibra-dev/keshavarz20-ops" or not all(
            re.fullmatch(r"[0-9]+", v) for v in (self.run_id, self.attempt)
        ):
            raise ReportingError("unexpected progress destination")
        self.path = f"progress/brands-{self.run_id}-{self.attempt}.json"
        self.url = f"https://api.github.com/repos/{self.repo}/contents/{self.path}"
        self.sha = None
        self.opener = urllib.request.build_opener(NoRedirect)
    def request(self, method, url, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + self.token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Raayti-Progress/2.0",
            "Content-Type": "application/json",
        })
        try:
            with self.opener.open(req, timeout=12) as res:
                return json.loads(res.read(2_000_001))
        except urllib.error.HTTPError as e:
            raise ReportingError("github_http_" + str(e.code)) from None
        except (OSError, ValueError):
            raise ReportingError("github_transport_error") from None
    def __call__(self, snapshot):
        raw = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode()
        if len(raw) > 900_000:
            raise ReportingError("checkpoint_size_limit")
        body = {"message": f"Report brand engine {self.run_id}/{self.attempt} #{snapshot['sequence']}",
                "content": base64.b64encode(raw).decode(), "branch": self.branch}
        if self.sha:
            body["sha"] = self.sha
        try:
            reply = self.request("PUT", self.url, body)
        except ReportingError as e:
            # One conflict recovery, never retry a permission or rate-limit failure.
            if str(e) not in ("github_http_409", "github_http_422"):
                raise
            existing = self.request("GET", self.url + "?ref=" + self.branch)
            body["sha"] = existing["sha"]
            reply = self.request("PUT", self.url, body)
        self.sha = reply["content"]["sha"]
        print("LIVE_CHECKPOINT", self.path, snapshot["sequence"],
              snapshot["status"], snapshot["unique_ids"], flush=True)

class Reporter:
    def __init__(self, total, out, sink, *, interval=30, mode="extract"):
        self.total = total
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.sink = sink
        self.interval = interval
        self.mode = mode
        self.started = time.monotonic()
        self.started_at = utc_now()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.seq = 0
        self.error = None
        self.ids = set()
        self.seed_ids = 0
        self.prior_finished_indices = None
        self.skipped_brands = []
        self.records = []
        self.current = None
        self.pages = 0
        self.requests = 0
        self.status = "running"
        self.blocked = ""
    def observe(self, *, index, brand, query="", page=0, requests=0, new_ids=(), page_done=False):
        with self.lock:
            self.current = {"index": index, "brand": brand, "query": query, "page": page}
            self.requests = requests
            self.pages += int(page_done)
            self.ids.update(new_ids)
        self.check()
    def complete_brand(self, index, record, requests):
        with self.lock:
            self.ids.update(record["ids"])
            self.records.append({"index": index, "brand": record["brand"], "status": record["status"],
                                 "count": len(record["ids"])})
            self.requests = requests
            if record["status"] == "blocked":
                self.blocked = record.get("reason", "blocked")
    def snapshot(self):
        with self.lock:
            self.seq += 1
            elapsed = max(0, time.monotonic() - self.started)
            finished = sum(r["status"] != "blocked" for r in self.records)
            uncertain = sum(r["status"] not in ("searched", "blocked") for r in self.records)
            remaining = self.total - finished
            prior = self.prior_finished_indices
            if prior is None:
                prior = set(range(1,65)) if self.skipped_brands == [64] else set()
            newly_finished = sum(r["index"] not in prior for r in self.records if r["status"] != "blocked")
            return {"schema": 2, "mode": self.mode, "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
                    "attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "1"),
                    "sequence": self.seq, "status": self.status, "started_at": self.started_at,
                    "updated_at": utc_now(), "elapsed_seconds": round(elapsed),
                    "total_brands": self.total, "finished_brands": finished,
                    "remaining_brands": remaining, "uncertain_brands": uncertain,
                    "newly_finished_brands": newly_finished,
                    "zero_id_brands": sum(r["status"] != "blocked" and r["count"] == 0 for r in self.records),
                    "progress_percent": round(100 * finished / max(self.total, 1), 2),
                    "unique_ids": len(self.ids), "prior_unique_ids": self.seed_ids, "new_unique_ids": len(self.ids)-self.seed_ids, "skipped_brands": self.skipped_brands, "ids": sorted(self.ids, key=int),
                    "pages_completed": self.pages, "requests": self.requests,
                    "ids_per_minute": round(60 * (len(self.ids)-self.seed_ids) / max(elapsed, 1), 1),
                    "estimated_remaining_seconds": round(elapsed * (remaining-len(self.skipped_brands)) / newly_finished)
                        if newly_finished >= 3 and self.status == "running" else None,
                    "current": self.current.copy() if self.current else None,
                    "errors": int(bool(self.blocked)), "blocker": self.blocked,
                    "brands": [r.copy() for r in self.records],
                    "coverage_note": "Search-derived matches; finished brand queries do not prove complete catalog coverage."}
    def publish(self):
        snap = self.snapshot()
        target = self.out / "progress.json"
        tmp = self.out / "progress.json.tmp"
        tmp.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        tmp.replace(target)
        self.sink(snap)
    def start(self):
        # If live reporting is inaccessible, fail before any real lookup.
        self.publish()
        self.thread = threading.Thread(target=self.loop, name="live-progress", daemon=True)
        self.thread.start()
    def loop(self):
        while not self.stop_event.wait(self.interval):
            try:
                self.publish()
            except Exception as e:
                with self.lock:
                    self.error = "live_reporting_failed:" + type(e).__name__ + ":" + str(e)[:100]
                print("LIVE_REPORT_ERROR", self.error, flush=True)
                return
    def check(self):
        with self.lock:
            error = self.error
        if error:
            raise ReportingError(error)
    def finish(self, status, blocker=""):
        self.stop_event.set()
        if self.thread:
            self.thread.join()
        with self.lock:
            self.status = status
            self.blocked = blocker
            error = self.error
            if error:
                self.status = "blocked"
                self.blocked = error
        # Always preserve final local snapshot. Do not retry a rejected reporting endpoint.
        if error:
            snap = self.snapshot()
            (self.out / "progress.json").write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
            raise ReportingError(error)
        self.publish()
