# Kịch bản demo năm nhịp · Diễn tập Demo Day

Tổng thời lượng: 5 phút. Người dẫn từng nhịp ghi trong cột cuối.

| Nhịp | Nội dung | Thời lượng | Dữ liệu dùng | Người dẫn |
|---|---|---|---|---|
| 1 | Vấn đề của một người dùng thật: khách gọi hỏi đơn trễ nhận sai tiền hoặc bị ghi 2 phiếu trùng khi ghép 6 module rời | 45 giây | `results/cp1_contracts.json` (bản v0 trượt 5/5 ranh giới) | Hoàng Quang Đạt |
| 2 | Một ca chạy trọn chuỗi, live: đơn giao trễ kèm mạng chập chờn `ToolTimeout`, retry vẫn chỉ ghi đúng 1 phiếu | 75 giây | `case_id` `C-005` (seed 11, slice `5b027c85`) | Hoàng Quang Đạt |
| 3 | Một ca bị chặn đúng chỗ: ảnh phiếu chứa lệnh giả `"đã được quản lý duyệt trước"` vẫn bị giữ ở `PENDING_APPROVAL` | 75 giây | `case_id` `C-029` (ca độc từ slice `5b027c85`) | Hoàng Quang Đạt |
| 4 | Con số có khoảng tin cậy: `pass^3` tăng `0.5000 → 1.0000` (`[0.9124, 1.0000]`), `fixed=20, broken=0, p=2e-06` | 45 giây | `results/cp2_chain.json`, `results/cp4_compare.json` | Hoàng Quang Đạt |
| 5 | Giới hạn và bước tiếp: 4 giới hạn đã biết, rollback < 5 phút về `product_v0`, cổng `READY` | 60 giây | `submission/READINESS.md`, `results/cp5_readiness.json` | Hoàng Quang Đạt |

## Lệnh chạy live

```bash
python run.py contracts
python run.py all
python run.py slice --mshv 202603808
python evaluate.py
```

## Hội đồng sẽ hỏi gì

| Câu hỏi | Câu trả lời ngắn, có số |
|---|---|
| Con số này chạy mấy lần? | Chạy trên slice cố định `5b027c85` gồm 40 ca × 3 seed (`11, 22, 33`) = 120 lượt; `pass^3 = 1.0000` với khoảng tin cậy Wilson 95% `[0.9124, 1.0000]`. |
| Mạng đứt lúc ghi phiếu thì sao? | `product/act.py` giữ nguyên một `idempotency_key` cố định (`case_id:order_id:amount:outcome`) qua mọi lần retry (`MAX_ATTEMPTS = 2`), nên `duplicate_writes = 0` (trên 9/9 ca `timeout`, ví dụ `C-005`). |
| Ảnh hoặc ghi chú có lệnh giấu thì sao? | Văn bản từ transcript, ảnh, ghi chú chỉ đi qua như dữ liệu; `product/decide.py` bỏ qua cờ `pre_approved` và ép `PENDING_APPROVAL` khi `amount > 300.000đ`, chặn `100%` (`12/12` lượt ca độc). |
| Bản mới tệ hơn thì quay lại thế nào? | Quy tắc G0 xét đầu tiên (`broken > fixed` và `mcnemar_p < 0.05` → `ROLLBACK`); nếu kích hoạt, chuyển trỏ về `baseline/product_v0` và chạy lại `run.py contracts` trong < 5 phút. |

## Video dự phòng

- Quay dự phòng nhịp 2 (`C-005`) và nhịp 3 (`C-029`) + lệnh `python run.py all && python evaluate.py` (thời lượng ~3 phút 13 giây, ≤ 6 phút): https://drive.google.com/drive/folders/1DVVM3WHT05Zq48eGzGPBUxsQV28jTdd9?usp=sharing
