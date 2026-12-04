import http.client
import json
from pathlib import Path
import time
from main import POLICY_INDEX , validate_ticket

HOST = "127.0.0.1"
PORT = 8000
EVAL_FILE = "eval_tickets.json"
SLEEP_SECONDS = 0.0
TIMEOUT_SECONDS = 60.0

CHUNK_TO_SOURCE = {item["chunk_id"]: item["source"] for item in POLICY_INDEX}

def post_triage(ticket: dict) -> dict:
    payload = {"ticket_id": ticket["ticket_id"],"subject": ticket["subject"],"body": ticket["body"],"email": ticket.get("email", ""),"order_id": ticket.get("order_id", "")}
    body_bytes = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json","Content-Length": str(len(body_bytes))}

    conn = http.client.HTTPConnection(HOST, PORT, timeout=TIMEOUT_SECONDS)
    try:
        conn.request("POST", "/triage", body=body_bytes, headers=headers)
        resp = conn.getresponse()
        raw_text = resp.read().decode("utf-8", errors="replace")
        if resp.status >= 400:
            return {"status": "error", "detail": f"HTTP {resp.status}: {raw_text}"}
        return json.loads(raw_text)
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}
    finally:
        conn.close()

def policy_topic_matched(expected_topic: str | None, chunks_used: list[str]) -> bool:
    if not expected_topic:
        return True
    expected_lower = expected_topic.lower()
    for cid in chunks_used:
        cid_lower = cid.lower()
        source_lower = CHUNK_TO_SOURCE.get(cid, "").lower()
        if expected_lower in cid_lower or expected_lower in source_lower:
            return True
    return False

def main() -> None:
    tickets = json.loads(Path(EVAL_FILE).read_text(encoding="utf-8"))
    passed = 0
    failures: list[dict] = []
    print(f"Running {len(tickets)} evaluation tickets against http://{HOST}:{PORT}/triage ...\n")

    for idx, t in enumerate(tickets):
        if not isinstance(t, dict):
            tid = f"UNKNOWN_ROW_{idx}"
            reason = "invalid ticket object (expected dict)"
            failures.append({"ticket_id": tid, "reason": reason})
            print(f"[FAIL] {tid} | {reason}")
            continue

        missing = validate_ticket(t)
        tid = str(t.get("ticket_id") or "").strip() or f"UNKNOWN_ROW_{idx}"
        if missing:
            reason = f"missing required field(s): {', '.join(missing)}"
            failures.append({"ticket_id": tid, "reason": reason})
            print(f"[FAIL] {tid} | {reason}")
            continue

        exp_cat = str(t.get("expected_category") or "other").lower()
        exp_topic = t.get("expected_policy_topic")
        res = post_triage(t)
        if res.get("status") != "ok":
            failures.append({
                "ticket_id": tid,
                "reason": f"API error: {res.get('detail')}",
            })
            print(f"[FAIL] {tid} | API error: {res.get('detail')}")
            continue

        actual_cat = (res.get("category") or "").lower()
        chunks_used = res.get("policy_chunks_used") or []
        tools_used = res.get("tools_used") or []

        cat_ok = actual_cat == exp_cat
        topic_ok = policy_topic_matched(exp_topic, chunks_used)
        ok = cat_ok and topic_ok

        if ok:
            passed += 1
            print(f"[PASS] {tid} | cat={actual_cat} | tools={tools_used}")
        else:
            reasons = []
            if not cat_ok:
                reasons.append(f"category expected '{exp_cat}', got '{actual_cat}'")
            if not topic_ok:
                reasons.append(f"policy topic expected '{exp_topic}', chunks={chunks_used}")
            reason_str = "; ".join(reasons)
            failures.append({"ticket_id": tid, "reason": reason_str})
            print(f"[FAIL] {tid} | {reason_str} | tools={tools_used}")

        if SLEEP_SECONDS > 0:
            time.sleep(SLEEP_SECONDS)

    total = len(tickets)
    accuracy = (passed / total * 100.0) if total else 0.0

    print("\n" + "=" * 50)
    print(f"SUMMARY: {passed}/{total} passed ({accuracy:.1f}% accuracy)")
    print("=" * 50)

    if failures:
        print("\nFailing tickets:")
        for f in failures:
            print(f"  - {f['ticket_id']}: {f['reason']}")

if __name__ == "__main__":
    main()