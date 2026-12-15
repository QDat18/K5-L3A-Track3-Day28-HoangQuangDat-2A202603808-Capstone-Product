"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker", {})
    if checker.get("read_from") != "state" and checker.get("pass") != checker.get("state_pass"):
        return "CHECKER"

    if checker.get("pass"):
        return None

    steps = trace.get("steps", {})
    gold = trace.get("gold", {})
    slots = gold.get("slots", {})
    err = trace.get("error") or {}

    if err.get("at") in ("voice", "receipt") or "voice" not in steps or "receipt" not in steps:
        return "SENSE"

    voice = steps["voice"]
    receipt = steps["receipt"]
    if (
        voice.get("order_id") != slots.get("voice_order_id")
        or receipt.get("order_id") != slots.get("receipt_order_id")
        or normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date")
    ):
        return "SENSE"

    delivered = receipt.get("delivered_date")
    if delivered is not None and (
        not isinstance(delivered, str) or not re.match(DATE_PATTERN, delivered) or normalize_date(delivered) != delivered
    ):
        return "CONTRACT"

    if err.get("at") in ("knowledge", "memory") or "knowledge" not in steps or "memory" not in steps:
        return "KNOW"

    knowledge = steps["knowledge"]
    memory = steps["memory"]
    if knowledge.get("policy_id") != gold.get("policy_id"):
        return "KNOW"
    if gold.get("outcome") != "ASK_BACK" and memory.get("prior_comp") != gold.get("prior_comp"):
        return "KNOW"

    if err.get("at") == "decide" or "decision" not in steps or not isinstance(steps["decision"], dict):
        return "DECIDE"

    decision = steps["decision"]
    if decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount"):
        return "DECIDE"

    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    table = {lab: 0 for lab in LABELS}
    for t in traces:
        lab = tag_failure(t)
        if lab is not None:
            table[lab] += 1
    return table


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    candidates = [(lab, cnt) for lab, cnt in table.items() if cnt > 0]
    if not candidates:
        return None
    best_lab, _ = min(candidates, key=lambda item: (-item[1] / fix_cost[item[0]], item[0]))
    return best_lab


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    grouped: dict[str, Counter] = {}
    for t in traces:
        lab = tag_failure(t)
        if lab is None:
            continue
        kd = t["kind"]
        if kd not in grouped:
            grouped[kd] = Counter()
        grouped[kd][lab] += 1
    return {kd: dict(cnt) for kd, cnt in grouped.items()}
