import csv
import json
import time
from decimal import Decimal
from settings import ROOT, CONFIG

import httpx


def calculate(row):
    code = row["kode"]
    rule = CONFIG["metrics"][code]
    sources = ["indikator.csv", *rule["sources"]]

    def result(status, value=None, score=None):
        return dict(kode=code, nama=rule["name"], status=status, nilai_dasar=value, satuan=row["satuan"],
                    capaian=score, sumber=sources)

    if not row["pembilang"] or not row["penyebut"]:
        return result("belum ada data")
    denominator = Decimal(row["penyebut"])
    if not denominator:
        return result("tidak valid")
    ratio = Decimal(row["pembilang"]) / denominator
    if rule.get("pending"):
        value = ratio * Decimal(str(rule["scale"]))
        return result("rumus belum disahkan", float(value))
    target = Decimal(str(rule.get("target", row["target_persen"])))
    if target <= 0:
        raise ValueError("Target harus positif")
    value = ratio * 100
    score = value * 100 / target
    return result("tercapai" if score >= 100 else "belum tercapai",
                  float(round(value, 2)), float(round(score, 2)))


def rows():
    with (ROOT / "indikator.csv").open(encoding="utf-8-sig") as f:
        return [calculate(row) for row in csv.DictReader(f)]


def deliver(client, row, pause=time.sleep):
    body = {k: row[k] for k in ("kode", "status", "capaian", "sumber")}
    # One record per reporting period and revision, while the receiving API retains its keys.
    headers = {"Idempotency-Key": CONFIG["batch"] + "-" + row["kode"]}
    for attempt in range(5):
        try:
            response = client.post("/hasil", headers=headers, json=body)
            if response.status_code not in (429, 502, 503, 504):
                response.raise_for_status()
                if response.json() != body:
                    raise ValueError("Konflik revisi untuk " + row["kode"])
                return {"http": response.status_code, "attempts": attempt + 1}
        except httpx.TransportError:
            if attempt == 4:
                raise
        if attempt == 4:
            response.raise_for_status()
        pause(0.25 * 2**attempt)


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8099", trust_env=False, timeout=4) as client:
        for row in rows():
            print(json.dumps(row), deliver(client, row))
        print("GET /hasil", client.get("/hasil").json())
