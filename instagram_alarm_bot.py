"""
텔레그램 인스타그램 업로드 알람 봇
- 월/수/금 오전 10시 (KST) 알람
- 업로드 안 하면 1시간 간격으로 재알람
- '업로드 완료' 버튼 누르면 종료
"""

import logging
import asyncio
from datetime import datetime
import pytz

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ========== 설정 ==========
BOT_TOKEN = "여기에_봇_토큰_입력"   # @BotFather에서 받은 토큰
CHAT_ID   = 123456789               # 본인 채팅 ID (숫자)
# ==========================

KST = pytz.timezone("Asia/Seoul")

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# 알람 반복 Job의 이름 (중복 방지용)
REPEAT_JOB_NAME = "instagram_remind"


# ─────────────────────────────────────────────
# 알람 메시지 전송
# ─────────────────────────────────────────────
async def send_alarm(context: ContextTypes.DEFAULT_TYPE) -> None:
    """인스타그램 업로드 알람 전송"""
    keyboard = [
        [InlineKeyboardButton("✅ 업로드 완료!", callback_data="upload_done")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    now_kst = datetime.now(KST).strftime("%m월 %d일 %H:%M")

    await context.bot.send_message(
        chat_id=CHAT_ID,
        text=(
            f"📸 *인스타그램 업로드 시간이에요!*\n\n"
            f"🕙 {now_kst} 기준\n\n"
            "오늘의 게시물을 아직 업로드하지 않으셨나요?\n"
            "업로드 완료 후 아래 버튼을 눌러주세요! 👇"
        ),
        parse_mode="Markdown",
        reply_markup=reply_markup,
    )

    # 1시간 후 재알람 예약 (아직 없을 경우에만)
    existing = context.job_queue.get_jobs_by_name(REPEAT_JOB_NAME)
    if not existing:
        context.job_queue.run_repeating(
            send_alarm,
            interval=3600,        # 1시간 (초 단위)
            first=3600,
            name=REPEAT_JOB_NAME,
            chat_id=CHAT_ID,
        )
        logger.info("재알람 Job 등록: 1시간 간격")


# ─────────────────────────────────────────────
# '업로드 완료' 버튼 콜백
# ─────────────────────────────────────────────
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.data == "upload_done":
        # 반복 알람 취소
        jobs = context.job_queue.get_jobs_by_name(REPEAT_JOB_NAME)
        for job in jobs:
            job.schedule_removal()
            logger.info("재알람 Job 취소됨")

        # 원본 메시지 수정 (버튼 제거)
        await query.edit_message_text(
            text=(
                "✅ *업로드 완료!*\n\n"
                "수고하셨습니다! 🎉\n"
                "오늘도 멋진 콘텐츠 기대할게요 😊"
            ),
            parse_mode="Markdown",
        )


# ─────────────────────────────────────────────
# /start 명령어
# ─────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🤖 *인스타그램 업로드 알람 봇* 활성화!\n\n"
        "📅 알람 스케줄:\n"
        "• 월요일 / 수요일 / 금요일\n"
        "• 오전 10:00 (한국 시간)\n"
        "• 미완료 시 1시간마다 재알람\n\n"
        "✅ 업로드 후 버튼을 누르면 알람이 종료됩니다.",
        parse_mode="Markdown",
    )


# ─────────────────────────────────────────────
# /test 명령어 (즉시 테스트용)
# ─────────────────────────────────────────────
async def test_alarm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🔔 테스트 알람을 전송합니다...")
    await send_alarm(context)


# ─────────────────────────────────────────────
# 메인
# ─────────────────────────────────────────────
def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()

    # 핸들러 등록
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("test", test_alarm))
    app.add_handler(CallbackQueryHandler(button_callback))

    # ── 정기 스케줄: 월(0)/수(2)/금(4) 오전 10:00 KST ──
    # UTC 기준 = KST 01:00 (KST = UTC+9)
    for weekday in (0, 2, 4):   # 월=0, 수=2, 금=4
        app.job_queue.run_daily(
            send_alarm,
            time=datetime.now(KST).replace(hour=10, minute=0, second=0, microsecond=0).timetz(),
            days=(weekday,),
            name=f"daily_alarm_{weekday}",
            chat_id=CHAT_ID,
        )

    logger.info("봇 시작됨 — 월/수/금 10:00 KST 알람 예약 완료")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
