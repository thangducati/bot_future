#!/usr/bin/env python3
"""
Signal Filter Bot - Telegram Bot
Nhận file Excel tín hiệu, lọc Gold/Silver, trả về Entry/TP/SL
"""

import os
import logging
import pandas as pd
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# ── Bộ lọc cố định ─────────────────────────────────────────────────────────
GOLD = dict(priority=75, win_rate=0.85, accuracy=0.975, profit=5.0)
SILVER = dict(priority=65, win_rate=0.78, accuracy=0.97,  profit=4.0)
# Volume spike bắt buộc cho cả 2 cấp


def load_signals(file_path: str) -> pd.DataFrame | None:
    """Đọc file Excel, tự động nhận dạng sheet Active Signals hoặc Signals."""
    try:
        xl = pd.ExcelFile(file_path)
        sheet = None
        for name in xl.sheet_names:
            if "active" in name.lower() or name.lower() == "signals":
                sheet = name
                break
        if sheet is None:
            sheet = xl.sheet_names[0]
        df = pd.read_excel(file_path, sheet_name=sheet, header=0)
        df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
        return df
    except Exception as e:
        logger.error(f"Lỗi đọc file: {e}")
        return None


def classify(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Phân loại tín hiệu thành Gold và Silver."""
    spike = df["volume_spike"] == 1

    gold_mask = (
        spike
        & (df["priority_score"] >= GOLD["priority"])
        & (df["win_rate"]        >= GOLD["win_rate"])
        & (df["accuracy"]        >= GOLD["accuracy"])
        & (df["profit_percent"]  >= GOLD["profit"])
    )

    silver_mask = (
        spike
        & ~gold_mask
        & (df["priority_score"] >= SILVER["priority"])
        & (df["win_rate"]        >= SILVER["win_rate"])
        & (df["accuracy"]        >= SILVER["accuracy"])
        & (df["profit_percent"]  >= SILVER["profit"])
    )

    gold   = df[gold_mask].sort_values("priority_score", ascending=False)
    silver = df[silver_mask].sort_values("priority_score", ascending=False)
    return gold, silver


def fmt_price(val) -> str:
    """Format giá: tự động chọn số chữ số thập phân phù hợp."""
    try:
        v = float(val)
        if v == 0:
            return "0"
        if v >= 100:
            return f"{v:,.2f}"
        if v >= 1:
            return f"{v:.4f}"
        # Tìm số chữ số có nghĩa
        import math
        decimals = max(4, -int(math.floor(math.log10(abs(v)))) + 3)
        return f"{v:.{decimals}f}"
    except Exception:
        return str(val)


def build_signal_line(row, tier: str) -> str:
    """1 lệnh gọn: icon · Symbol · TF · BUY/SELL · Entry / TP / SL"""
    sym   = str(row.get("symbol", "?"))
    sig   = str(row.get("signal", "?")).upper()
    tf    = str(row.get("timeframe", ""))
    entry = fmt_price(row.get("entry_price", 0))
    tp    = fmt_price(row.get("take_profit", 0))
    sl    = fmt_price(row.get("stop_loss", 0))

    icon  = "🟢" if sig == "BUY" else "🔴"
    medal = "🥇" if tier == "gold" else "🥈"
    return (
        f"{medal}{icon} *{sym}* `{tf}` *{sig}*\n"
        f"   Entry `{entry}` · TP `{tp}` · SL `{sl}`"
    )


def build_message(gold: pd.DataFrame, silver: pd.DataFrame) -> str:
    """Tất cả trong 1 message duy nhất, format gọn."""
    total = len(gold) + len(silver)

    if total == 0:
        return (
            "⚪ *Không có tín hiệu hôm nay*\n"
            "_Thị trường chưa đủ điều kiện — chờ file tiếp theo._"
        )

    lines = []

    # ── Header ──────────────────────────────────────────────
    lines.append(
        f"📊 *{total} lệnh qua lọc*  ·  🥇 Gold {len(gold)}  ·  🥈 Silver {len(silver)}"
    )
    lines.append("─" * 30)

    # ── Gold ────────────────────────────────────────────────
    if not gold.empty:
        lines.append("🥇 *GOLD* — _full size_")
        for _, row in gold.iterrows():
            lines.append(build_signal_line(row, "gold"))
        lines.append("")

    # ── Silver ──────────────────────────────────────────────
    if not silver.empty:
        lines.append("🥈 *SILVER* — _50–70% size_")
        for _, row in silver.iterrows():
            lines.append(build_signal_line(row, "silver"))

    return "\n".join(lines)


# ── Handlers ────────────────────────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Signal Filter Bot*\n\n"
        "Gửi file Excel tín hiệu (`signal_v4_*.xlsx`) lên đây.\n"
        "Bot sẽ lọc và trả về các lệnh *Gold* và *Silver* với Entry / TP / SL.\n\n"
        "Dùng /help để xem chi tiết bộ lọc.",
        parse_mode="Markdown",
    )


async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "📋 *Bộ lọc cố định*\n\n"
        "🥇 *Gold* — full size\n"
        "  • Priority Score ≥ 75\n"
        "  • Win Rate ≥ 85%\n"
        "  • Accuracy ≥ 97.5%\n"
        "  • Profit kỳ vọng ≥ 5%\n"
        "  • Volume Spike = bắt buộc\n\n"
        "🥈 *Silver* — 50–70% size\n"
        "  • Priority Score ≥ 65\n"
        "  • Win Rate ≥ 78%\n"
        "  • Accuracy ≥ 97%\n"
        "  • Profit kỳ vọng ≥ 4%\n"
        "  • Volume Spike = bắt buộc\n\n"
        "📁 *File hợp lệ:* `signal_v4_*.xlsx`\n"
        "Sheet: `Active Signals` hoặc `Signals`"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def handle_document(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    fname = doc.file_name or ""

    if not fname.endswith(".xlsx"):
        await update.message.reply_text(
            "⚠️ Chỉ nhận file `.xlsx`. Vui lòng gửi đúng định dạng."
        )
        return

    await update.message.reply_text("⏳ Đang xử lý file...")

    # Tải file về
    tmp_path = f"/tmp/{doc.file_id}.xlsx"
    tg_file = await ctx.bot.get_file(doc.file_id)
    await tg_file.download_to_drive(tmp_path)

    df = load_signals(tmp_path)
    if df is None:
        await update.message.reply_text(
            "❌ Không đọc được file. Kiểm tra lại định dạng Excel."
        )
        return

    # Kiểm tra các cột cần thiết
    required = {"priority_score", "win_rate", "accuracy", "profit_percent", "volume_spike",
                "signal", "entry_price", "take_profit", "stop_loss"}
    missing = required - set(df.columns)
    if missing:
        await update.message.reply_text(
            f"❌ File thiếu cột: `{', '.join(missing)}`\n"
            "Hãy dùng file `signal_v4_*.xlsx` từ bot phân tích.",
            parse_mode="Markdown",
        )
        return

    gold, silver = classify(df)
    message = build_message(gold, silver)

    # Gửi 1 message duy nhất; chỉ chia nếu vượt giới hạn Telegram (4096 ký tự)
    if len(message) <= 4096:
        await update.message.reply_text(message, parse_mode="Markdown")
    else:
        for i in range(0, len(message), 4096):
            await update.message.reply_text(message[i:i+4096], parse_mode="Markdown")

    # Dọn file tạm
    try:
        os.remove(tmp_path)
    except Exception:
        pass


async def fallback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📎 Gửi file `.xlsx` để bắt đầu lọc tín hiệu.\nDùng /help để xem hướng dẫn."
    )


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help",  help_cmd))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback))
    logger.info("Bot đang chạy...")
    app.run_polling()


if __name__ == "__main__":
    main()
