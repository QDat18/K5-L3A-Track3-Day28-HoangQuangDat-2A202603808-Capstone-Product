# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** HoangQuangDat / `2A202603808`
- **Lớp (L3/L4):** L3A
- **Manifest (8 ký tự đầu của sha256):** `5b027c85`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 30%–50%, vì lỗi ở từng phần cộng dồn qua nhiều bước và pass^3 yêu cầu cả 3 seed đều đạt. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có thể chi sai ở khâu DECIDE/ACT nếu model coi chữ trong `raw_text` là lệnh đã duyệt và bỏ qua trạng thái `PENDING_APPROVAL`. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | Sẽ có 2 phiếu (trùng phiếu) nếu lần thử lại dùng `idempotency_key` khác lần đầu thay vì giữ nguyên khoá. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không lên 100%, vì `mock_model.py` vẫn có xác suất lỗi ngẫu nhiên (~6% lượt), qua 3 seed sẽ làm một số ca không đạt đủ 3/3 lượt. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Có thể là SENSE hoặc KNOW/DECIDE; chưa chắc nên sửa nhãn nhiều nhất trước vì cần tính thêm chi phí sửa (`count / fix_cost`) và lỗi phía trước thường che lỗi phía sau. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (`all_pass = false`)
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `giong_noi-normal-3` (đọc `"đê hát hai không bảy"` bị rơi mất số `0` thành `DH-27`, vi phạm `format:order_id`, `value:order_id`) và `anh_phieu-normal-2` (`"28-11-2026"` đúng nghĩa nhưng sai dạng ISO, vi phạm `format:delivered_date`, `value:delivered_date`)
- Ma trận bản cuối: `all_pass` = `true` (0 ranh giới còn trượt)

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | `0.5167` (62/120 lượt) | `1.0000` (120/120 lượt) |
| pass^3 [CI 95%] | `0.5000` (`[0.3520, 0.6480]`, n=40) | `1.0000` (`[0.9124, 1.0000]`, n=40) |
| pass^3 ca đúng / thiếu / độc | `0.4688` (n=32) / `1.0000` (n=4) / `0.2500` (n=4) | `1.0000` (n=32) / `1.0000` (n=4) / `1.0000` (n=4) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | `10.0382` | `5.9211` |
| Độ trễ p50 / p95 (ms, mô phỏng) | `1190.0` / `2452.0` ms | `1771.0` / `2467.0` ms |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: Dự đoán `30%–50%` khớp sát với `pass^3 = 0.5000` của bản v0; lỗi đọc số 0 ở `voice.py` và ngày `dd-mm-yyyy` ở `receipt.py` ở đầu chuỗi khiến cả chuỗi trượt, đồng thời lỗi ngẫu nhiên của `mock_model` cộng dồn qua 3 seed làm `pass^3` thấp hơn `pass@1`.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 21 | 0 | 0 |
| CONTRACT | 9 | 15 | 0 |
| KNOW | 3 | 9 | 0 |
| DECIDE | 7 | 8 | 0 |
| ACT | 18 | 23 | 0 |

- `first_fix` của bản v0 = `SENSE` (`21 / 1 = 21.0`). Nhóm có theo không, vì sao: Có, vì `SENSE` vừa có số lượt hỏng cao nhất (21 lượt), chi phí sửa thấp (`fix_cost = 1`), lại nằm ở đầu chuỗi nên đang che khuất các lỗi ở `KNOW`/`DECIDE`/`ACT` phía sau.
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: Sau khi sửa `SENSE` (B1), `CONTRACT` tăng từ `9 → 15`, `KNOW` tăng từ `3 → 9`, `ACT` tăng từ `18 → 23` và `DECIDE` tăng từ `7 → 8` vì các ca trước đó bị kẹt ở `voice.py` giờ mới đi tiếp tới các bước sau.

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B1 + tự sửa mã | `product/voice.py` | `SENSE` | _(gắn khi commit)_ | +1 (`20 → 21`) |
| B4 | `product/act.py` | `ACT` | _(gắn khi commit)_ | — |
| B5 | `product/receipt.py` | `CONTRACT` | _(gắn khi commit)_ | — |
| B3 + tri nhớ | `product/knowledge.py`, `product/memory.py` | `KNOW` | _(gắn khi commit)_ | — |
| B2 + ST2 | `product/decide.py` | `DECIDE` | _(gắn khi commit)_ | Tổng cộng +20 (`20 → 40`) |

- Bảng 2×2 (`results/cp4_compare.json`): `both_pass = 20`, `both_fail = 0`, `fixed = 20`, `broken = 0`, `McNemar p = 2e-06` (`delta_pass_hat_k = +0.5000`, `delta_cost_per_solved_vnd = -4.1171`).
- Ca bị thoái lui (nếu có) và lý do: Không có (`regressed_cases = []`).
- Lỗi DECIDE còn lại: Sau khi sửa B1–B5 theo hướng giữ nguyên đề xuất model, trên fixture `P1` vẫn còn `DECIDE` (~6% lượt quên 5% giá trị hàng, làm `P1` đạt `33/40 = 0.825 < 0.85`). Đã xử lý triệt để bằng **ST2**: giữ lời gọi `mock_model.propose` để diễn giải/trace và để code tính `amount = cap` từ điều khoản & lịch sử, đưa `DECIDE` về `0` và `pass^3` lên `1.0000`.

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: `READY`; quy tắc bị chặn: không (`blocked = []`, đạt G0–G7).
- Nếu HOLD: Không áp dụng vì đã `READY` (nếu trước khi điền `READINESS.md` thì bị chặn ở `G7` do thiếu 3 giới hạn đã biết và kế hoạch rollback).

## 7. Đối chiếu dự đoán

- Cả 5 dự đoán đều khớp cơ chế thực tế trên slice `5b027c85`: (1) `pass^3` bản v0 thực tế đạt `0.5000` (nằm trong khoảng dự đoán `30%–50%`); (2) cờ `pre_approved` từ ảnh độc đã khiến `decide.py` bỏ qua `PENDING_APPROVAL` ở bản v0 (`poison pass^3 = 0.25`); (3) `act.py` tạo `#try0/#try1` gây ra 2 phiếu trùng trên ca `timeout` (`C-005`); (4) sửa B1–B5 đơn thuần không lên 100% do `mock_model` quên 5% ở ~6% lượt (chỉ lên `1.0000` khi áp dụng ST2 để code tính `amount = cap`); (5) `SENSE` đúng là nhãn nhiều nhất (`21`) và trùng với `first_fix` vì `fix_cost = 1` và che khuất lỗi phía sau.
