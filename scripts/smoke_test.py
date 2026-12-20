import json
import re
import sys
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8080"

REVIEW_REASON = "Simulated independent identity verification."


def request(path, payload=None, method="GET"):
    body = None
    headers = {}

    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = Request(
        f"{BASE_URL}{path}",
        data=body,
        headers=headers,
        method=method,
    )

    with urlopen(req, timeout=15) as response:
        assert response.status == 200
        return response.read()


def api(path, payload=None, method="GET"):
    return json.loads(
        request(f"/api{path}", payload, method)
    )


def test_frontend():
    html = request("/").decode("utf-8")

    assert "<html" in html.lower()

    script = re.search(
        r'<script\b[^>]*\bsrc="(/assets/[^"]+\.js)"',
        html,
    )

    assert script is not None, "Frontend bundle not found."

    bundle = request(script.group(1))

    assert len(bundle) > 0

    print("PASS: Frontend HTML and JavaScript bundle served.")


def test_initial():
    test_frontend()

    health = api("/health")
    assert health["status"] == "healthy"

    print("PASS: API health check.")

    members = api("/members")
    waivers = api("/waivers")
    summary = api("/synchronizations/summary")

    assert len(members) == 6
    assert len(waivers) == 7
    assert summary["total_attempts"] == 0

    print("PASS: Synthetic datasets and fresh database.")

    match = api("/waivers/W001/reconciliation")

    assert match["status"] == "matched"
    assert match["member_id"] == "M001"

    print("PASS: Member reconciliation.")

    synchronization = api(
        "/waivers/W001/synchronize",
        method="POST",
    )

    assert synchronization["status"] == "synced"
    assert synchronization["member_id"] == "M001"

    print("PASS: Waiver synchronization.")

    duplicate = api(
        "/waivers/W001/synchronize",
        method="POST",
    )

    assert duplicate["status"] == "duplicate"

    print("PASS: Duplicate protection.")

    resolution = api(
        "/reviews/W002/resolve",
        payload={
            "member_id": "M002",
            "identity_verified": True,
            "reason": REVIEW_REASON,
        },
        method="POST",
    )

    assert resolution["status"] == "synced"
    assert resolution["member_id"] == "M002"

    print("PASS: Manual review resolution.")

    test_persisted()


def test_persisted():
    health = api("/health")
    assert health["status"] == "healthy"

    summary = api("/synchronizations/summary")

    assert summary["total_attempts"] == 3
    assert summary["synced"] == 2
    assert summary["duplicate"] == 1

    print("PASS: Synchronization history retained.")

    members = {
        member["member_id"]: member
        for member in api("/members")
    }

    assert members["M001"]["waiver_signed"]
    assert members["M002"]["waiver_signed"]

    print("PASS: Effective member waiver status retained.")

    decisions = api("/reviews/decisions")

    assert len(decisions) == 1
    assert decisions[0]["waiver_id"] == "W002"
    assert decisions[0]["member_id"] == "M002"
    assert decisions[0]["reason"] == REVIEW_REASON

    print("PASS: Manual review audit history retained.")

    open_reviews = {
        item["waiver"]["waiver_id"]
        for item in api("/reviews")
    }

    assert "W002" not in open_reviews

    print("PASS: Resolved waiver removed from review queue.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python scripts/smoke_test.py initial|persisted"
        )

    if sys.argv[1] == "initial":
        test_initial()
    elif sys.argv[1] == "persisted":
        test_persisted()
    else:
        raise SystemExit("Unknown test mode.")

    print("All smoke tests passed.")