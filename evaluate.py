import json
import secrets
import statistics
import time
from pathlib import Path

import httpx
import psutil
from fastapi.testclient import TestClient
from server import app, BACKEND

from settings import CONFIG

cases = CONFIG["questions"]
app.state.key = secrets.token_hex()
start = time.perf_counter()
with TestClient(app) as client:
    cold = round(time.perf_counter() - start, 2)
    with httpx.Client(trust_env=False) as raw:
        assert raw.post(BACKEND + "/v1/chat/completions", json={}).status_code == 401
    assert client.post("/ask", json={}).status_code == 401
    client.headers["x-api-key"] = app.state.key
    records = []
    for question, source, expected in cases:
        data = client.post("/ask", json={"question": question}).raise_for_status().json()
        passed = data["sources"] == ([source] if source else []) and expected in data["answer"]
        records.append(dict(question=question, expected=[source, expected], passed=passed, **data))
        print(passed, question, data["answer"], flush=True)
    p = psutil.Process()
    report = dict(cold_start_s=cold, passed=sum(i["passed"] for i in records), total=len(records),
                  median_s=statistics.median(i["seconds"] for i in records),
                  rss_after_MiB=round(sum(x.memory_info().rss for x in [p]+p.children()) / 2**20),
                  unauthorized_gateway_and_backend=401, results=records)
    Path("results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print({k:v for k,v in report.items() if k != "results"})
