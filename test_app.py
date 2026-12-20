import secrets
import httpx
import pytest
from fastapi.testclient import TestClient
from indicators import deliver, rows
from server import app


def test_auth():
    app.state.key = secrets.token_hex()
    client = TestClient(app)
    for path in ["/ask", "/generate", "/indicators"]:
        for key in ["", "wrong"]:
            method = "GET" if path == "/indicators" else "POST"
            assert client.request(method, path, headers={"x-api-key": key}).status_code == 401
    assert client.get("/indicators", headers={"x-api-key": app.state.key}).status_code == 200


def test_sample():
    stock,service = rows()
    assert stock["capaian"] == 112.5
    assert service["capaian"] is None


def test_no_denominator():
    from indicators import calculate
    row = dict(kode="BK", satuan="persen", pembilang="1", penyebut="0")
    assert calculate(row)["status"] == "tidak valid"
    row["pembilang"] = ""
    assert calculate(row)["status"] == "belum ada data"


@pytest.mark.parametrize("status,count", [(503, 5), (422, 1)])
def test_stop(status, count):
    calls = []
    def handler(req):
        calls.append(req)
        return httpx.Response(status)
    with httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test") as c:
        with pytest.raises(httpx.HTTPError):
            deliver(c, rows()[0], lambda _: None)
    assert len(calls) == count


def test_timeout_after_commit():
    import json
    keys = []
    def handler(req):
        keys.append(req.headers["Idempotency-Key"])
        if len(keys) == 1:
            raise httpx.ReadTimeout("lost response")
        return httpx.Response(200, json=json.loads(req.content))
    with httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test") as c:
        assert deliver(c, rows()[0], lambda _: None)["attempts"] == 2
    assert len(set(keys)) == 1
