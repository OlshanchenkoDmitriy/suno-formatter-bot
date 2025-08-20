import logging
import os
from typing import List

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from suno_formatter import parse_flags, format_prompt, list_presets


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("suno-bot")


def _allowed_user(user_id: int) -> bool:
    allowed = os.getenv("ALLOWED_USERS", "").strip()
    if not allowed:
        # If not set, allow everyone (MVP). Set env to restrict.
        return True
    try:
        ids = {int(x) for x in allowed.split(",") if x.strip()}
        return user_id in ids
    except Exception:
        return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    if not _allowed_user(user.id):
        log.info(f"Blocked user: {user.id}")
        return
    await update.message.reply_text(
        "Suno Formatter Bot — готов. Используйте /help для справки."
    )


def _help_text() -> str:
    return (
        "Форматирует промпты для Suno v4.5+ (Custom Mode).\n\n"
        "Команды:\n"
        "/whoami — ваш Telegram user_id\n"
        "/presets — список пресетов\n"
        "/format <флаги> <текст> — сформировать промпт (теги + секции)\n\n"
        "Флаги:\n"
        "-p|--preset <имя>  | -g|--genre <жанр> | -m|--mood <настроение>\n"
        "-t|--tempo <bpm>   | -l|--lang <код>  | -s|--style <стиль>\n"
        "--vocal <вокал>    | --instruments <инструменты> | --title <заголовок>\n\n"
        "Подсказки:\n"
        "- Можно размечать текст метками: verse/chorus/bridge или куплет/припев/бридж.\n"
        "- Без меток — абзацы будут распределены как Verse/Chorus/Verse.\n\n"
        "Примеры:\n"
        "1) С пресетом (EN):\n"
        "/format -p edm_upbeat --title 'Night Drive' verse: Lights blur as we run... chorus: We ride the neon tide...\n\n"
        "2) На русском с метками:\n"
        "/format -p ru_pop --title 'Ночной город' Куплет: Летим по трассе... Припев: В сердце неон...\n\n"
        "Вывод: первая строка — теги в квадратных скобках, далее Title и секции (Verse/Chorus/…)."
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not _allowed_user(user.id):
        return
    await update.message.reply_text(_help_text())


async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    await update.message.reply_text(f"Ваш user_id: {user.id}")


async def presets_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not _allowed_user(user.id):
        return
    items = list_presets()
    lines: List[str] = ["Доступные пресеты:"]
    for p in items:
        lines.append(
            f"- {p.name}: genre={p.genre}, mood={p.mood}, bpm={p.tempo}, lang={p.language}, style={p.style}"
        )
    await update.message.reply_text("\n".join(lines))


async def format_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not _allowed_user(user.id):
        return
    text = (update.message.text or "").split(maxsplit=1)
    args = text[1] if len(text) > 1 else ""
    opts, idea = parse_flags(args)
    if not idea:
        await update.message.reply_text(
            "Укажите текст идеи/лирики после флагов. См. /help"
        )
        return
    prompt = format_prompt(opts, idea)
    await update.message.reply_text(prompt, parse_mode=ParseMode.MARKDOWN_V2 if False else None)


def main():
    # Optional .env support if python-dotenv is installed
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv()
    except Exception:
        pass
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        raise RuntimeError("Missing TELEGRAM_TOKEN env var")
    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("whoami", whoami))
    app.add_handler(CommandHandler("presets", presets_cmd))
    app.add_handler(CommandHandler("format", format_cmd))
    # optional: echo raw text to hint usage
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, help_cmd))

    app.run_polling(close_loop=False)


if __name__ == "__main__":
    main()
