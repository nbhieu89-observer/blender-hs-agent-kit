# Blender Hard-Surface Agent Kit (Product & Architecture) + Video-to-Skill Pipeline

Bộ khung **Antigravity Skills + Rules + `bpy` Audit Scripts + Video-to-Skill CLI** chuyên biệt cho thiết kế 3D **Hard-Surface (Sản phẩm công nghiệp & Kiến trúc/Nội thất)** qua Blender MCP, kết hợp tùy chọn Meshy/Tripo MCP cho đạo cụ hữu cơ.

---

## 1. Cấu trúc thư mục

```text
blender-hs-agent-kit/
├── mcp_config.example.json             # Cấu hình MCP mẫu cho Antigravity (Blender + Meshy + Tripo)
├── .agents/
│   ├── rules/
│   │   └── blender-hard-surface.md     # Quy tắc nền: hệ mét, apply scale, chống hở khớp, bắt buộc chụp 4 góc
│   └── skills/
│       ├── blender-hs-director/        # Điều phối tổng: đọc 1-6 ảnh ref -> Spec Sheet -> phân luồng Hybrid
│       ├── blender-hs-geometry/        # Dựng khối bmesh, Boolean->Bevel->WeightedNormal + hs_audit.py
│       ├── blender-hs-detailing/       # [V1 từ YouTube] Chi tiết 3D Shrinkwrap+DataTransfer, Panel Line, Cáp lưới bện
│       ├── blender-hs-lookdev/         # Vật liệu PBR chuẩn, Studio/Archviz Lighting + studio_presets.py
│       ├── blender-visual-critic/      # Chụp 4 góc viewport, chấm điểm /10 & nhật ký luyện Skill V1 -> V6
│       └── blender-video-to-skill/     # Cào YouTube/video Blender -> ánh xạ bpy -> sinh & bump SKILL.md
└── tests/
    └── test_kit.py                     # Kiểm thử tự động cấu trúc Skill, CLI & logic hình học
```

---

## 2. Cài đặt nhanh trên máy có Blender & Google Antigravity

### Bước 1: Cài Blender MCP trên máy cá nhân
1. Cài [uv](https://docs.astral.sh/uv/) và Blender 4.2+ (hoặc 5.x).
2. Tải add-on `addon.py` từ [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender), cài vào Blender (`Edit > Preferences > Add-ons > Install`).
3. Nhấn phím **`N`** trong 3D Viewport → mở tab **BlenderMCP** → bật **Connect / Start Server**.

### Bước 2: Gắn MCP vào Antigravity
Mở file `~/.gemini/config/mcp_config.json` (hoặc trong Antigravity UI: **Plugins > Installed > MCP Servers > Copy Config File Path**; hoặc trong IDE side panel: **`...` > MCP Servers**) và ghép nội dung từ [mcp_config.example.json](./mcp_config.example.json).
*(Nếu chỉ làm hard-surface thuần, chỉ cần giữ mục `"blender"`; giữ `"meshy"` hoặc `"tripo-mcp"` nếu cần sinh thêm cây cối/rèm/vật hữu cơ. Lưu ý với **Blender 5.x**, gói `uvx mcp-for-blender` hoạt động ổn định cùng `uvx blender-mcp`.)*

### Bước 3: Nạp bộ Skill vào Antigravity
Chọn 1 trong 2 cách:
* **Dùng cho riêng dự án 3D (khuyên dùng):** Mở thư mục `blender-hs-agent-kit` làm workspace của bạn (Antigravity tự động nhận `.agents/skills/` và `.agents/rules/`).
* **Dùng toàn cục cho mọi dự án:** Copy các thư mục trong `.agents/skills/*` vào `~/.agents/skills/` (hoặc `~/.gemini/config/skills/`) và `.agents/rules/*` vào `~/.gemini/config/rules/` để không cần tag `@[...]` mỗi lần chat.

---

## 3. Quy trình vận hành hằng ngày (Daily Operations & Prompt Templates)

### Checklist 10 giây trước mỗi phiên
1. Mở **Blender** (file trống hoặc file `.blend` đang làm dở).
2. Nhấn phím **`N`** trong 3D Viewport → tab **BlenderMCP** → bấm **Connect / Start Server**.
3. Quay lại Antigravity và gửi yêu cầu theo 1 trong 3 mẫu bên dưới.

### 3 mẫu lệnh dùng thường xuyên nhất

1. **Dựng sản phẩm / kiến trúc mới từ mô tả hoặc 1–6 ảnh tham khảo:**
   > *"Dùng `blender-hs-director` phân tích các ảnh/mô tả này, lập Spec Sheet kích thước thực (mm), dựng đầy đủ Tier 1→3 bằng `blender-hs-geometry` và `blender-hs-detailing`, chạy `audit_scene()`, set vật liệu PBR + đèn studio bằng `blender-hs-lookdev` và kiểm định 4 góc bằng `blender-visual-critic`."*

2. **Chỉnh sửa / đổi phiên bản trên file `.blend` đang mở:**
   > *"Gọi `get_scene_info` kiểm tra scene hiện tại. Giữ nguyên kết cấu chính nhưng đổi vỏ sang nhôm Space Gray, thêm khe tản nhiệt mặt sau, hạ camera thấp hơn 10% và render lại `Hero_Cam` để kiểm tra."*

3. **Cào video YouTube dạy Blender để tự tạo Skill mới (`V1 → V6`):**
   1. Cài `yt-dlp` và `ffmpeg` trên máy cá nhân (`uv tool install yt-dlp` + `ffmpeg`).
   2. Gửi link YouTube (hoặc file `.mp4`/`.vtt`/`.srt` cục bộ) cho Antigravity:
      > *"Dùng `blender-video-to-skill` trích xuất kỹ thuật dựng vỏ nhôm bo cạnh và khe tản nhiệt từ video này thành skill `blender-tech-enclosure` bản V1, dịch toàn bộ phím tắt sang `bpy`/`bmesh`."*
   3. Hoặc chạy trực tiếp bằng dòng lệnh:
   ```bash
   # 1. Trích transcript sạch + chọn tối đa 16 keyframe kỹ thuật
   python3 .agents/skills/blender-video-to-skill/scripts/extract_video.py \
     "https://www.youtube.com/watch?v=..." \
     --out ./scratch/tut1 --langs en,vi --max-frames 16

   # 2. Tạo khung Skill V1
   python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py init \
     --name blender-tech-enclosure \
     --description "Use when modeling machined aluminum consumer tech enclosures in Blender via MCP." \
     --source "https://www.youtube.com/watch?v=..." \
     --skills-dir ./.agents/skills

   # 3. Chạy test thực tế trong Blender -> chấm điểm bằng blender-visual-critic -> nâng cấp lên V2..V6
   python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py bump \
     --name blender-tech-enclosure \
     --note "Added 0.8mm parting line rule and Boolean Exact solver fix (avg 8.8/10)" \
     --anti-pattern "Always extend Boolean cutters 5mm past outer shell to prevent coplanar faces." \
     --skills-dir ./.agents/skills

   # 4. Kiểm tra toàn bộ Skill hợp lệ trước khi dùng
   python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py validate \
     --skills-dir ./.agents/skills
   ```

---

## 4. Ví dụ kiểm chứng thực tế (`examples/`)
* **Script tái lập đầy đủ:** [examples/bt_speaker_alu180.py](./examples/bt_speaker_alu180.py) — dựng loa Bluetooth vỏ nhôm phay CNC `180 × 70 × 75 mm`, lưới 168 lỗ manifold `bmesh`, rãnh panel `1.0 mm`, chân đế cao su `3.0 mm` (ngàm `1.0 mm`), 4 ốc mặt sau `Shrinkwrap + DataTransfer`, vật liệu nhôm phay UV và đèn studio 3 điểm (`Cycles GPU + AgX`).
* **Spec Sheet & báo cáo kiểm định:** [examples/bt_speaker_alu180_spec.md](./examples/bt_speaker_alu180_spec.md) — đạt `audit_scene().passed == True`, `0` cạnh non-manifold, `0` chi tiết lơ lửng.

---

## 5. Chạy bộ kiểm thử tự động của Kit
```bash
python3 -m unittest discover -s tests -v
```
