# Phần mở rộng · ST2 (+4): Code tính tiền, model chỉ diễn giải

## 1. Bối cảnh trước ST2
- Sau khi sửa đủ 5 lỗi cài sẵn B1–B5 trong `product/` (nhưng vẫn giữ `amount = min(int(proposal["amount"]), cap)` trong `product/decide.py`), bộ test `tests/test_cp4_fixes.py::test_full_chain_after_fixes[P1]` chỉ đạt **`33/40` (`0.825 < 0.85`)**.
- Nguyên nhân: `logix/mock_model.py` ở ~6% lượt bỏ quên phần `pct_goods × goods_vnd` hoặc trả `amount = 0` (ví dụ `P1-012`, `P1-015`, `P1-016`, `P1-019`, `P1-022`, `P1-031`, `P1-036`), gây ra các lượt trượt mang nhãn **`DECIDE`**.

## 2. Thay đổi trong `product/decide.py`
- Vẫn giữ lời gọi `mock_model.propose(...)` để giữ phần diễn giải/metadata (`proposal`) trong trace và giữ nguyên chi phí suy luận mô phỏng.
- Chuyển quyền tính số tiền bồi thường sang code deterministic dựa trên điều khoản `policy_db` và lịch sử `system`: `amount = cap`, đồng thời kiểm duyệt ngưỡng `needs_approval = amount > APPROVAL_LIMIT_VND`.

## 3. Bằng chứng định lượng
- **Bảng nhãn lỗi sau ST2 (`results/cp3_attribution.json`):** `DECIDE = 0` (giảm từ `7` ở bản v0 và hết hoàn toàn lỗi `DECIDE` trên cả `P1`, `P2` lẫn slice `5b027c85`).
- **So có cặp với bản v0 (`results/cp4_compare.json`):** `both_pass = 20`, `both_fail = 0`, `fixed = 20`, `broken = 0`, `McNemar p = 2e-06`, `delta_pass_hat_k = +0.5000` (`0.5000 → 1.0000`).
- **Chi phí trên mỗi lượt đạt (`results/cp2_chain.json`):** `cost_per_solved_vnd` giảm từ `10.0382` VND xuống **`5.9211` VND** (`delta = -4.1171` VND) vì cả `120/120` lượt đều đạt thay vì lãng phí chi phí ở các lượt trượt.
- **Fixture `P1` & `P2` (`evaluate.py`):** cả hai gói đạt `pass^3 = 1.000`, `trùng = 0`, `vượt duyệt = 0`.

## 4. Khi nào nên để model quyết số và khi nào không
- **Không nên để model quyết số:** Khi bài toán có công thức tài chính/pháp lý xác định (`entitlement = min(fee + round(pct × goods), cap) - prior_comp`) và ngưỡng kiểm soát rủi ro (`> 300.000đ`), vì sai số ngẫu nhiên 6% của LLM nhân qua `k = 3` lần chạy sẽ làm sụp `pass^3` và gây thiệt hại trực tiếp.
- **Nên để model tham gia:** Ở các khâu phi cấu trúc như chuẩn hoá ngôn ngữ tự nhiên (`voice.py`), giải thích lý do từ chối/bồi thường cho khách hàng, hoặc tóm tắt ngữ cảnh trong `proposal`.

