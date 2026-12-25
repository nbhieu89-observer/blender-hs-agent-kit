# BÁO CÁO CÔNG VIỆC — NGHIÊN CỨU & TRIỂN KHAI HỆ THỐNG TẠO 3D HARD-SURFACE BẰNG AI AGENT (BLENDER MCP + VIDEO-TO-SKILL)

- **Ngày lập báo cáo:** 25/12/2026
- **Giai đoạn thực hiện:** 22/12/2026 – 25/12/2026
- **Dự án / Workspace:** `Blender Hard-Surface Agent Kit`
- **Kho lưu trữ GitHub:** https://github.com/nbhieu89-observer/blender-hs-agent-kit
- **Định hướng chuyên môn:** Mô hình sản phẩm công nghiệp & Kiến trúc / Nội thất Hard-Surface
- **Thư mục lưu trữ mục tiêu (Local):** `D:\07_Media_Admin\06_Audit_Workspace\01_Working`

---

## 1. Mục tiêu công việc
1. Nghiên cứu, thẩm định tính khả thi của mô hình tạo 3D bằng AI Agent trên **Google Antigravity** (so sánh 3 phương pháp: Blender MCP + Skills, Meshy Plugin/MCP, Tripo 3D) và kỹ thuật **"Cào video YouTube → tạo Skill (`SKILL.md`) → luyện lặp V1 → V6"**.
2. Xây dựng bộ **Skill & Rule Hard-Surface chuẩn Antigravity** kèm script kiểm định hình học `bpy` và công cụ CLI `Video-to-Skill` tự động.
3. Chạy thử nghiệm thực tế trích xuất 1 video YouTube chuyên sâu về Blender Hard-Surface thành **Skill V1** hoàn chỉnh.
4. Đóng gói, kiểm thử tự động, đẩy lên GitHub và thiết lập môi trường thực thi trên máy Windows cá nhân (**Blender 5.3.1 + MCP Add-on**).

---

## 2. Kết quả & Hạng mục đã hoàn thành

### 2.1. Nghiên cứu & Đánh giá kỹ thuật (22/12/2026)
- Phân tích nguyên nhân gốc rễ lỗi phổ biến khi đưa ảnh nhiều góc (1–6 góc) cho Blender MCP thuần (thiếu kiểm định không gian, không có tầng chi tiết Secondary/Tertiary, không có vòng lặp ảnh viewport).
- So sánh chi tiết 3 phương pháp (Blender MCP + Skills vs. Meshy Remote MCP vs. Tripo Studio MCP) về chất lượng lưới (topology), hỗ trợ Multi-view, chi phí credit và bản quyền thương mại.
- Chốt kiến trúc **Hybrid Hard-Surface Pipeline**: dùng **Blender MCP + Skills** làm trục chính cho toàn bộ khối sản phẩm & kiến trúc (kích thước thực hệ mét, bevel/boolean sạch), chỉ dùng **Meshy/Tripo** cho các đạo cụ hữu cơ đặt kèm (cây xanh, vải vóc, decor).

### 2.2. Xây dựng Bộ Kit `blender-hs-agent-kit` (23/12/2026)
Đã xây dựng, kiểm định cú pháp và đóng gói trọn bộ **1 Rule + 6 Skill chuẩn Antigravity + 4 thư viện/CLI Python + bộ Unit Test**:

| Thành phần | Đường dẫn trong Repo | Chức năng chính |
| :--- | :--- | :--- |
| **Workspace Rule** | `.agents/rules/blender-hard-surface.md` | Ép chuẩn hệ mét (`1 BU = 1m`), Spec trước code, `apply_transform` trước modifier, chống hở khớp, bắt buộc chụp 4 góc. |
| **Skill 1: Điều phối** | `.agents/skills/blender-hs-director/` | Phân tích 1–6 góc ảnh reference → lập **Spec Sheet** kích thước & độ sâu (Tier 1→3) → phân luồng Hybrid. |
| **Skill 2: Hình học** | `.agents/skills/blender-hs-geometry/` | Quy chuẩn `bmesh`, chuỗi modifier `Boolean → Bevel (clamped) → WeightedNormal`, bảng thông số ngành & script `hs_audit.py` (`verify_bounds`, `verify_overlap`, `apply_hs_stack`, `audit_scene`). |
| **Skill 3: Hoàn thiện V1** | `.agents/skills/blender-hs-detailing/` | **Trích xuất thực tế từ video YouTube** (xem mục 2.3), kèm script `hs_detailing.py` (không phụ thuộc add-on trả phí). |
| **Skill 4: Lookdev** | `.agents/skills/blender-hs-lookdev/` | Bảng thông số PBR chuẩn Blender 4.x/5.x, script `studio_presets.py` dựng studio 3 đèn, ánh sáng kiến trúc Nishita & `render_4views()`. |
| **Skill 5: Chấm điểm** | `.agents/skills/blender-visual-critic/` | Vòng lặp chụp 4 góc viewport (Front/Right/Back/Hero 3/4), chấm điểm thang `/10` & mẫu nhật ký nâng cấp Skill `V1 → V6`. |
| **Skill 6: Video-to-Skill** | `.agents/skills/blender-video-to-skill/` | Quy trình 5 bước + bảng ánh xạ phím tắt UI → `bpy` + 2 CLI tự động: `extract_video.py` (cào phụ đề/keyframe) và `scaffold_skill.py` (`init`, `bump`, `validate`). |
| **Cấu hình & Tài liệu** | `mcp_config.example.json`, `README.md` | Cấu hình mẫu kết nối Blender MCP + Meshy Remote MCP + Tripo MCP & hướng dẫn cài đặt đầy đủ. |

### 2.3. Chạy thử thực tế Pipeline `Video-to-Skill` → Sinh Skill V1 `blender-hs-detailing`
- **Nguồn video:** *Blender Hard-Surface Modeling Techniques with Bryant Momo Koshu* (`https://www.youtube.com/watch?v=xS2Bv7-cDe8`)
- **Dữ liệu đã trích xuất:** 735 phân đoạn phụ đề sạch + 12 mốc kỹ thuật trọng tâm bằng chính CLI `extract_video.py`.
- **3 kỹ thuật đã dịch sang `bpy`/`bmesh` thuần (loại bỏ hoàn toàn phụ thuộc add-on trả phí DECALmachine & Cablerator):**
  1. **Gắn chi tiết 3D liền khối lên bề mặt cong** (`apply_seamless_surface_blend`): Vertex Group chuyển trọng số 5 vòng `1.0 → 0.8 → 0.6 → 0.4 → 0.2` + `Shrinkwrap` + `Data Transfer` (`CUSTOM_NORMAL`, `POLYINTERP_NEAREST`).
  2. **Rãnh panel phi phá hủy** (`create_parametric_panel_cutter`): Polyline 1D → `Screw (0°)` → `Bevel` *(bắt buộc phía trên Solidify)* → `Solidify` → `Boolean Difference` (`EXACT`), ẩn cutter trong `99_CUTTERS`.
  3. **Dây cáp võng tự nhiên & ống lưới bện chéo 45°** (`create_catenary_cable`, `create_braided_wireframe_sleeve`): Bezier Catenary Curve + Cylinder 16 cạnh → `Poke` → `Tris-to-Quads` → `Wireframe` + `Array (FIT_CURVE)` + `Curve`.

### 2.4. Kiểm thử, Xuất bản GitHub, Cài đặt Local & Chạy thử thành công (23–24/12/2026)
- **Kiểm thử tự động:** `scaffold_skill.py validate` đạt **6/6 Skill hợp lệ**; `unittest` (`tests/test_kit.py`) đạt **7/7 test pass**.
- **Xuất bản GitHub:** Đã tạo Project `Blender Hard-Surface Agent Kit` và đẩy toàn bộ 25 file ban đầu lên repo `nbhieu89-observer/blender-hs-agent-kit` (nhánh `main`, commit `128598a`).
- **Cài đặt & kết nối thành công trên máy Windows cá nhân:**
  - Đã cài đặt **Blender 5.3.1**, `uv`/`uvx`, và add-on **MCP for Blender v2.11** (`C:\Users\Admin\AppData\Roaming\Blender Foundation\Blender\5.3\scripts\addons\blender_mcp.py`).
  - Đã khắc phục lỗi `No module named 'blender_mcp'` và lỗi quyền `git clone` từ `System32`; clone bộ kit về `C:\Users\Admin\Desktop\blender-hs-agent-kit`.
  - Đã kết nối thành công Blender MCP (`✓ Connected on localhost:9876`) với Antigravity Local.
- **Chạy thực tế bài test Hard-Surface đầu tiên (24/12/2026, commit `28d1f5e`):**
  - Hoàn thiện Spec Sheet `examples/bt_speaker_alu180_spec.md` và script dựng mẫu tái lập hoàn chỉnh `examples/bt_speaker_alu180.py` (1.033 dòng) cho **Loa Bluetooth vỏ nhôm 180 × 70 × 75 mm**.
  - Bổ sung hướng dẫn quy trình vận hành hằng ngày vào `README.md` và chuẩn hóa `.gitignore`.

---

## 3. Hạng mục còn lại & Kế hoạch bước tiếp theo

| STT | Hạng mục | Trạng thái | Hành động cần làm |
| :---: | :--- | :---: | :--- |
| 1 | Kiểm định & nâng cấp Skill `V1 → V2..V6` theo bộ Benchmark 3 mẫu | Bước tiếp theo | Chụp 4 góc render từ `examples/bt_speaker_alu180.py` + 2 mẫu chuẩn khác (nội thất & góc kiến trúc), dùng `blender-visual-critic` chấm điểm `/10`, ghi lỗi vào Anti-patterns và chạy `scaffold_skill.py bump`. |
| 2 | Mở rộng thư viện Skill ngách Kiến trúc / Sản phẩm | Kế hoạch tiếp theo | Tiếp tục nạp thêm 2–4 link YouTube chuyên sâu (ví dụ: dựng nội thất/Archviz lighting, sản phẩm thủy tinh/nhôm) qua `blender-video-to-skill`. |
| 3 | Tích hợp luồng Hybrid cho đạo cụ hữu cơ (nếu cần) | Tùy chọn | Bật **Poly Haven** (HDRI/PBR miễn phí) hoặc cấu hình thêm **Meshy / Tripo MCP** cho các đạo cụ hữu cơ đặt kèm trong cảnh kiến trúc. |

---

## 4. Ghi chú & Rủi ro cần lưu ý
- **Phân tách môi trường Cloud vs. Local:** Phiên Antigravity Cloud không truy cập được `localhost:9876` hay ổ `D:\` trên Windows; toàn bộ lệnh điều khiển Blender MCP trực tiếp cần chạy từ **Antigravity Local** mở thư mục dự án trên máy Windows.
- **Đường dẫn `uvx` trên Windows GUI:** Giữ đường dẫn tuyệt đối của `uvx.exe` trong `mcp_config.json` (lưu UTF-8 không BOM) để tránh lỗi `spawn uvx ENOENT`.
- **Tận dụng tài nguyên miễn phí:** Bật tùy chọn **Poly Haven** ngay trong tab `MCP for Blender` của Blender 5.3 để lấy HDRI ánh sáng và vật liệu PBR miễn phí cho các cảnh sản phẩm & kiến trúc.
