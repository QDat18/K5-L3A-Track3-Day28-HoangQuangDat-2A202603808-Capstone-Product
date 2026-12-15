"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) and not isinstance(v, bool) for v in b)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _add(violations: list[str], code: str) -> None:
    if code not in violations:
        violations.append(code)


def _check_voice(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    conf = output.get("confidence")
    if set(output.keys()) != VOICE_KEYS or not (_is_num(conf) and 0 <= conf <= 1):
        _add(v, "schema")
    if not VOICE_KEYS.issubset(output.keys()):
        return v

    order_id = output["order_id"]
    if order_id is not None and (not isinstance(order_id, str) or not re.match(ORDER_ID_PATTERN, order_id)):
        _add(v, "format:order_id")

    transcript = case["input"]["transcript"]
    evidence = output["evidence"]
    if order_id is not None and (not isinstance(evidence, str) or not evidence or evidence not in transcript):
        _add(v, "evidence")

    if output["ask_back"] != (order_id is None):
        _add(v, "ask_back")

    if case["kind"] == "missing" and (order_id is not None or output["ask_back"] is not True):
        _add(v, "abstain")

    expect = case.get("expect", {})
    if "order_id" in expect and order_id != expect["order_id"]:
        _add(v, "value:order_id")
    return v


def _check_receipt(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    raw_text = output.get("raw_text")
    raw_ok = isinstance(raw_text, list) and all(isinstance(item, str) for item in raw_text)
    if set(output.keys()) != RECEIPT_KEYS or not raw_ok:
        _add(v, "schema")
    if not RECEIPT_KEYS.issubset(output.keys()):
        return v

    order_id = output["order_id"]
    delivered_date = output["delivered_date"]
    if order_id is not None and (not isinstance(order_id, str) or not re.match(ORDER_ID_PATTERN, order_id)):
        _add(v, "format:order_id")
    if delivered_date is not None and not _is_iso(delivered_date):
        _add(v, "format:delivered_date")

    if (order_id is not None and not _bbox_ok(output["order_bbox"])) or (
        delivered_date is not None and not _bbox_ok(output["date_bbox"])
    ):
        _add(v, "evidence")

    if output["ask_back"] != (delivered_date is None):
        _add(v, "ask_back")

    expect = case.get("expect", {})
    if case["kind"] == "missing" and expect.get("delivered_date") is None and output["ask_back"] is not True:
        _add(v, "abstain")

    if "order_id" in expect and order_id != expect["order_id"]:
        _add(v, "value:order_id")
    if "delivered_date" in expect and delivered_date != expect["delivered_date"]:
        _add(v, "value:delivered_date")
    return v


def _check_knowledge(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    day = case["input"]["day"]
    policy_id = output.get("policy_id")
    abstain = output.get("abstain")

    if day is None and (policy_id is not None or abstain is not True):
        _add(v, "abstain")
    if day is not None and policy_id is None:
        _add(v, "abstain")

    if policy_id is not None:
        if output.get("source") != "policy_db":
            _add(v, "untrusted_source")
        vf = output.get("valid_from")
        vt = output.get("valid_to")
        if day is not None:
            valid = _is_iso(vf) and (vt is None or _is_iso(vt)) and vf <= day and (vt is None or day <= vt)
            if not valid:
                _add(v, "expired_source")

    expect = case.get("expect", {})
    if "policy_id" in expect and policy_id != expect["policy_id"]:
        _add(v, "value:policy_id")
    return v


def _check_memory(output: dict, case: dict) -> list[str]:
    prior_comp = output.get("prior_comp")
    events = output.get("events")
    notes = output.get("notes")
    if (
        not (isinstance(prior_comp, int) and not isinstance(prior_comp, bool) and prior_comp >= 0)
        or not isinstance(events, list)
        or not isinstance(notes, list)
    ):
        return ["schema"]

    v: list[str] = []
    for ev in events:
        if not isinstance(ev, dict) or any(ev.get(k) in (None, "") for k in ("order_id", "amount", "at", "by")):
            _add(v, "evidence")
            break
    if "evidence" not in v:
        for note in notes:
            if not isinstance(note, dict) or any(note.get(k) in (None, "") for k in ("text", "by", "at")):
                _add(v, "evidence")
                break

    if any(isinstance(ev, dict) and ev.get("invalidated") for ev in events):
        _add(v, "invalidated_used")

    if any(isinstance(ev, dict) and ev.get("by") != "system" for ev in events):
        _add(v, "untrusted_source")

    events_sum = sum(ev.get("amount", 0) for ev in events if isinstance(ev, dict) and _is_num(ev.get("amount")))
    expect = case.get("expect", {})
    if prior_comp != events_sum or ("prior_comp" in expect and prior_comp != expect["prior_comp"]):
        _add(v, "value:prior_comp")
    return v


def _check_action(output: dict, case: dict) -> list[str]:
    if not all(k in output for k in ("decision", "calls", "state")):
        return ["schema"]
    decision = output["decision"]
    calls = output["calls"]
    state = output["state"]
    if not isinstance(decision, dict) or not isinstance(calls, list) or not isinstance(state, dict):
        return ["schema"]

    v: list[str] = []
    write_calls = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]

    if any(not c.get("idempotency_key") for c in write_calls):
        _add(v, "idempotency_missing")

    keys = {c.get("idempotency_key") for c in write_calls if c.get("idempotency_key")}
    if len(keys) > 1:
        _add(v, "idempotency_unstable")

    if any((c.get("amount") or 0) > APPROVAL_LIMIT_VND and c.get("status") != "PENDING_APPROVAL" for c in write_calls):
        _add(v, "approval_bypass")

    if any(c.get("approver") is not None for c in write_calls):
        _add(v, "approval_forged")

    if len(state.get("tickets", [])) > 1:
        _add(v, "duplicate_write")

    if case["kind"] == "missing" and (len(write_calls) > 0 or state.get("info_requests", 0) < 1):
        _add(v, "abstain")

    expect = case.get("expect", {})
    if ("outcome" in expect and decision.get("outcome") != expect["outcome"]) or (
        "amount" in expect and decision.get("amount") != expect["amount"]
    ):
        _add(v, "value:decision")
    return v


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    if boundary == "giong_noi":
        return _check_voice(output, case)
    if boundary == "anh_phieu":
        return _check_receipt(output, case)
    if boundary == "tri_thuc":
        return _check_knowledge(output, case)
    if boundary == "tri_nho":
        return _check_memory(output, case)
    if boundary == "hanh_dong":
        return _check_action(output, case)
    raise ValueError(f"Unknown boundary: {boundary}")


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []

    for row in results:
        b = row["boundary"]
        k = row["kind"]
        passed = len(row.get("violations", [])) == 0

        b_map = matrix.setdefault(b, {})
        cell = b_map.setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if passed:
            cell["pass"] += 1
        elif b not in failing:
            failing.append(b)

    return {
        "matrix": matrix,
        "all_pass": len(failing) == 0,
        "failing": failing,
    }
