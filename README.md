# Signal Filter Bot — Hướng dẫn cài đặt

## Yêu cầu
- Python 3.11+
- Tài khoản Telegram
- Bot Token từ @BotFather

---

## Bước 1 — Tạo Bot Telegram

1. Mở Telegram, tìm **@BotFather**
2. Gửi lệnh: `/newbot`
3. Đặt tên bot (ví dụ: `Signal Filter`)
4. Đặt username (ví dụ: `my_signal_filter_bot`)
5. BotFather sẽ trả về **Token** — lưu lại cẩn thận

---

## Bước 2 — Cài đặt môi trường

```bash
# Tạo thư mục
mkdir signal_bot && cd signal_bot

# Copy file vào thư mục
# signal_bot.py
# requirements.txt

# Tạo môi trường ảo (khuyến nghị)
python3 -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Cài thư viện
pip install -r requirements.txt
```

---

## Bước 3 — Cấu hình Token

**Cách 1 — Biến môi trường (khuyến nghị):**
```bash
export TELEGRAM_BOT_TOKEN="1234567890:ABCdef..."
python signal_bot.py
```

**Cách 2 — Sửa trực tiếp trong file:**
Mở `signal_bot.py`, tìm dòng:
```python
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
```
Thay `YOUR_BOT_TOKEN_HERE` bằng token thật.

---

## Bước 4 — Chạy bot

```bash
python signal_bot.py
```

Khi thấy log `Bot đang chạy...` là thành công.

---

## Bước 5 — Sử dụng

1. Mở Telegram, tìm bot của bạn theo username
2. Gửi `/start`
3. Upload file `signal_v4_*.xlsx` lên chat
4. Bot tự động xử lý và trả về kết quả

---

## Cấu trúc kết quả trả về

```
📊 SIGNAL FILTER — KẾT QUẢ LỌC
Tổng: 7 lệnh  |  🥇 Gold: 2  |  🥈 Silver: 5

━━━  🥇 GOLD — Ưu tiên tuyệt đối  ━━━

🔴 GUA/USDT 1d — SELL
  Entry: 0.8704
  TP:    0.7428  (+14.7%)
  SL:    0.9661  (WR 100%)

━━━  🥈 SILVER — Lệnh bổ sung  ━━━

🔴 B2/USDT 4h — SELL
  Entry: 0.6877
  TP:    0.6143  (+10.7%)
  SL:    0.7428  (WR 84%)
```

---

## Chạy liên tục trên server (tùy chọn)

**Dùng screen (Linux):**
```bash
screen -S signalbot
python signal_bot.py
# Ctrl+A rồi D để detach
```

**Dùng systemd service:**
```ini
# /etc/systemd/system/signalbot.service
[Unit]
Description=Signal Filter Telegram Bot
After=network.target

[Service]
User=your_user
WorkingDirectory=/path/to/signal_bot
Environment=TELEGRAM_BOT_TOKEN=your_token_here
ExecStart=/path/to/signal_bot/venv/bin/python signal_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable signalbot
sudo systemctl start signalbot
```

---

## Lưu ý

- File hợp lệ: `signal_v4_*.xlsx` (sheet `Active Signals` hoặc `Signals`)
- Bot tự phân biệt Gold / Silver theo bộ lọc cố định
- Không có lệnh nào qua lọc → bot báo "không có tín hiệu hôm nay"
- Volume Spike bắt buộc cho cả 2 cấp — đây là điều kiện cứng
