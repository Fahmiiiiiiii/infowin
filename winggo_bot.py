import logging
import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackContext,
    ChatMemberHandler,  # Tambahkan import ini
)
from winggo_updates import winggo, stop_winggo
import json

# Set up basic logging
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# =========================
# MARK: LOAD GROUP IDS
# =========================
def load_group_ids():
    group_file = os.path.join(os.path.dirname(__file__), "winggo_groups.json")
    if not os.path.exists(group_file):
        return []
    with open(group_file, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "group_ids" in data:
                return data["group_ids"]
            else:
                return []
        except Exception:
            return []

# =========================
# MARK: GROUP ACCESS CHECK
# =========================
# Tambahkan global dict untuk tracking user yang sudah dikirimi pesan error per grup
sent_error_users = {}

async def group_access_check(update: Update, context: CallbackContext):
    if update.effective_chat and update.effective_chat.type in ["group", "supergroup"]:
        group_id = update.effective_chat.id
        user_id = update.effective_user.id if update.effective_user else None
        allowed_groups = load_group_ids()
        if group_id not in allowed_groups:
            # Cek apakah user sudah pernah dikirimi pesan error di grup ini
            if group_id not in sent_error_users:
                sent_error_users[group_id] = set()
            if user_id and user_id in sent_error_users[group_id]:
                return  # Sudah pernah dikirimi, jangan kirim lagi
            # Kirim pesan error dan catat user
            await context.bot.send_message(
                chat_id=group_id,
                text="Grup Ini Tidak Mempunyai Akses Untuk Menggunakan Bot Ini, Silahkan Hubungi @malihajee Untuk Info Lebih Lanjut"
            )
            if user_id:
                sent_error_users[group_id].add(user_id)

# =========================
# MARK: ID COMMAND
# =========================
async def id_command(update: Update, context: CallbackContext):
    chat = update.effective_chat
    user = update.effective_user
    if chat.type == "private":
        await update.message.reply_text(f"User ID kamu: `{user.id}`", parse_mode="Markdown")
    elif chat.type in ["group", "supergroup"]:
        await update.message.reply_text(
            f"Group Chat ID: `{chat.id}`\nUser ID kamu: `{user.id}`",
            parse_mode="Markdown"
        )

# =========================
# MARK: PRIVATE ONLY WRAPPER
# =========================
def private_only_wrapper(handler_func):
    async def wrapped(update: Update, context: CallbackContext):
        if update.effective_chat.type != "private":
            await update.message.reply_text("❌ Perintah ini hanya bisa digunakan di private chat bot.")
            return
        await handler_func(update, context)
    return wrapped

# =========================
# MARK: MAIN ENTRY POINT
# =========================
def main() -> None:
    """Run the Winggo-only bot."""
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN Belum Di Set. Check Pada File .env")
        return

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler('winggo', private_only_wrapper(winggo)))
    application.add_handler(CommandHandler('stop', private_only_wrapper(stop_winggo)))
    application.add_handler(CommandHandler('start', private_only_wrapper(winggo)))  # /start triggers /winggo
    application.add_handler(CommandHandler('id', id_command))

    # Handler untuk cek akses grup saat bot ditambahkan ke grup
    application.add_handler(CommandHandler('start', group_access_check, block=False))
    application.add_handler(CommandHandler('winggo', group_access_check, block=False))
    application.add_handler(CommandHandler('stop', group_access_check, block=False))

    # Handler event bot join ke grup (gunakan ChatMemberHandler yang benar)
    application.add_handler(
        ChatMemberHandler(group_access_check, chat_member_types=["my_chat_member"])
    )

    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
