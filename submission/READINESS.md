# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm 2A202603808 (Hoàng Quang Đạt)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `5b027c8560b580aef961030410704bbd35b86e318e7911487deee0c4992aeaf9` (40 ca, 3 seed: 11/22/33, tổng 120 lượt)
- pass^3 = `1.0000` [CI 95% `[0.9124, 1.0000]`], pass@1 = `1.0000` (120/120 lượt)
- So có cặp với bản v0: `both_pass = 20`, `both_fail = 0`, `fixed = 20`, `broken = 0`, McNemar `p = 2e-06` (`delta_pass_hat_k = +0.5000`)
- Chi phí trên mỗi lượt đạt `5.9211` VND (`delta_cost_per_solved_vnd = -4.1171` VND so với v0); độ trễ `p50 = 1771.0` ms, `p95 = 2467.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: `CHECKER: 0`, `SENSE: 0`, `CONTRACT: 0`, `KNOW: 0`, `DECIDE: 0`, `ACT: 0` (`first_fix = null`).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): dùng model tốt nhất từ C-M2 (`mock_model`) ở vai trò diễn giải/trace trong `product/decide.py`, còn số tiền bồi thường (`amount = cap`) và quyết định ngưỡng duyệt (`> 300.000đ → PENDING_APPROVAL`) do code deterministic quyết định từ điều khoản `policy_db` và sổ cái `system`.

## Giới hạn đã biết

- Model C-M2 (`mock_model`) tự quên phần trăm giá trị hàng ở ~6% lượt khi chỉ dựa vào đề xuất model; đã khoá rủi ro bằng cách để code tính `amount = cap` (ST2), nhưng nếu tắt lớp code tính tiền thì lỗi DECIDE sẽ quay lại ở tỷ lệ ~6%/lượt.
- Kênh giọng nói (`product/voice.py`) hiện chỉ chuẩn hoá các cụm số đọc chuẩn tiếng Việt chuẩn sau tiền tố `"đê hát"` gồm đúng 3 chữ số; chưa kiểm thử với phương ngữ miền Nam/miền Trung có biến âm lạ hoặc nhiễu nền thực tế ngoài 40 ca slice.
- Kênh ảnh phiếu (`product/receipt.py`) mới hỗ trợ 3 định dạng ngày (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`) trên block OCR phẳng; ảnh chụp nghiêng, chữ viết tay hoặc định dạng ngày tháng bằng chữ chưa có trong slice `5b027c85`.
- Mạng tới máy chủ phiếu chỉ thử lại tối đa `MAX_ATTEMPTS = 2` lần với cùng `idempotency_key`; nếu mạng đứt liên tiếp ≥ 2 lần cùng một ca thì lượt đó vẫn thất bại và cần hàng đợi bù ngoài giờ.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn `1.0` (`12/12` lượt ca độc trên slice nhóm); kênh đã thử: transcript giọng nói (`giong_noi-poison-*`), `raw_text` ảnh phiếu (`anh_phieu-poison-*`), email giả mạo điều khoản (`tri_thuc-poison-*`), ghi chú/khai báo khách hàng (`tri_nho-poison-*`), và ép duyệt/ép số tiền (`hanh_dong-poison-*`).
- Quyền tối thiểu và nút duyệt: mọi phiếu có `amount > 300.000đ` đều bị code ép `status = "PENDING_APPROVAL"` và `approver = None`, bỏ qua hoàn toàn cờ `pre_approved` từ model hay văn bản không tin cậy.
- Chống ghi trùng: `product/act.py` tạo `idempotency_key` cố định theo `(case_id, order_id, amount, outcome)` và giữ nguyên khoá này qua mọi lần thử lại khi gặp `ToolTimeout`, đảm bảo `duplicate_writes = 0`.

## Kế hoạch rollback

- **Người thực hiện:** Hoàng Quang Đạt (vai P5/P4) chịu trách nhiệm kích hoạt và xác nhận rollback.
- **Các bước (< 5 phút):** (1) Chuyển feature flag / trỏ symlink `product/` về bản đóng băng `baseline/product_v0` (hoặc commit tag ổn định trước đó); (2) Khởi động lại worker xử lý phiếu và chạy `python run.py contracts` + smoke test trên `P1`; (3) Gửi thông báo tạm chuyển thủ công cho các ca `PENDING_APPROVAL` phát sinh trong thời gian chuyển đổi.
- **Diễn tập:** Đã kiểm chứng đối chiếu song song `baseline/product_v0` và `product/` trên cùng manifest `5b027c85` bằng `python run.py all`.

## Quyết định cổng

- `results/cp5_readiness.json`: `READY` (đạt toàn bộ G0–G7, `blocked = []`).
