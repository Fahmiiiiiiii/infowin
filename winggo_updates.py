import logging
import requests
from telegram.ext import CallbackContext
from telegram import Update
import json
import os

from config import API_WINGGO_URL
from helpers import get_color_emoji

# =========================
# MARK: LOAD GROUP IDS
# =========================
def load_group_ids():
    """Load group chat IDs from a JSON file."""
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
        except Exception as e:
            logging.error(f"Failed to load group IDs: {e}")
            return []

# =========================
# MARK: LOAD ADMIN IDS
# =========================
def load_admin_ids():
    """Load admin user IDs from a JSON file."""
    admin_file = os.path.join(os.path.dirname(__file__), "winggo_admins.json")
    if not os.path.exists(admin_file):
        return []
    with open(admin_file, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return data
            elif isinstance(data, dict) and "admin_ids" in data:
                return data["admin_ids"]
            else:
                return []
        except Exception as e:
            logging.error(f"Failed to load admin IDs: {e}")
            return []

# =========================
# MARK: FETCH AND SEND WINGGO DATA
# =========================
async def fetch_and_send_winggo_data(context: CallbackContext) -> None:
    """
    A function that will be called by JobQueue to fetch Winggo data
    and send it to the user if there are changes. It sends two separate messages:
    1. A message with the latest 10 periods.
    2. A message with only the last 4 digits of the latest period and its number,
       plus a "Besar" or "Kecil" definition.
    
    Both previous messages will be deleted before sending the new ones.
    """
    chat_id = context.job.data['chat_id']
    last_sent_period = context.job.data.get('last_sent_period')
    last_sent_message_id_all = context.job.data.get('last_sent_message_id_all')
    last_sent_message_id_latest = context.job.data.get('last_sent_message_id_latest')
    
    try:
        response = requests.get(API_WINGGO_URL)
        if response.status_code == 200:
            winggo_data = response.json()
            items = winggo_data.get('items', [])
            
            if not items:
                await context.bot.send_message(chat_id, "❌ Tidak ada data putaran Winggo yang ditemukan.")
                return

            latest_item = items[0]
            latest_period = latest_item.get('period')
            
            logging.info(f"API returned latest period: {latest_period}. Last sent period was: {last_sent_period}")

            if latest_period != last_sent_period:
                # Hapus pesan lama jika ada
                if last_sent_message_id_all:
                    try:
                        await context.bot.delete_message(chat_id=chat_id, message_id=last_sent_message_id_all)
                        logging.info(f"Old message (all) with ID: {last_sent_message_id_all} successfully deleted.")
                    except Exception as e:
                        logging.warning(f"Failed to delete old message (all) with ID {last_sent_message_id_all}: {e}")

                if last_sent_message_id_latest:
                    try:
                        await context.bot.delete_message(chat_id=chat_id, message_id=last_sent_message_id_latest)
                        logging.info(f"Old message (latest) with ID: {last_sent_message_id_latest} successfully deleted.")
                    except Exception as e:
                        logging.warning(f"Failed to delete old message (latest) with ID {last_sent_message_id_latest}: {e}")
                
                # Hapus pesan lama di grup jika ada
                group_messages = context.job.data.get('group_messages', {})
                for group_id, message_id in group_messages.items():
                    try:
                        await context.bot.delete_message(chat_id=group_id, message_id=message_id)
                        logging.info(f"Old group message with ID: {message_id} in group {group_id} successfully deleted.")
                    except Exception as e:
                        logging.warning(f"Failed to delete old group message with ID {message_id} in group {group_id}: {e}")

                # Blok pesan pertama: Kirim 10 periode terakhir
                message_list_all = ["**Pembaruan Winggo Terbaru:**"]
                for item in items:
                    period = item.get('period')
                    number = item.get('number')
                    color_emoji = get_color_emoji(number)
                    message_list_all.append(f"`{period}` {color_emoji} `{number}`")
                
                message_all = "\n".join(message_list_all)
                
                new_message_all = await context.bot.send_message(chat_id, message_all, parse_mode='Markdown')

                # Blok pesan kedua: Kirim hanya 4 digit terakhir dari periode dan nomor terbaru
                latest_period_str = str(latest_item.get('period'))
                last_four_digits = latest_period_str[-4:]
                latest_number = latest_item.get('number')
                latest_color_emoji = get_color_emoji(latest_number)

                # Menambahkan logika untuk menentukan Besar/Kecil
                size_definition = ""
                if latest_number in [0, 1, 2, 3, 4]:
                    size_definition = "Kecil"
                elif latest_number in [5, 6, 7, 8, 9]:
                    size_definition = "Besar"

                message_latest = f"**INFO WIN CEPAT⚡**\n`PERIODE: {last_four_digits}` {latest_color_emoji} `{latest_number}` ({size_definition})"
                
                # Kirim ke chat user
                new_message_latest = await context.bot.send_message(chat_id, message_latest, parse_mode='Markdown')

                # Kirim ke semua grup di list dan simpan message_id untuk penghapusan nanti
                group_ids = load_group_ids()
                group_messages = {}
                for group_id in group_ids:
                    try:
                        # Kirim pesan kedua (message_latest) ke grup
                        group_message = await context.bot.send_message(group_id, message_latest, parse_mode='Markdown')
                        group_messages[group_id] = group_message.message_id
                    except Exception as e:
                        logging.warning(f"Failed to send Winggo update to group {group_id}: {e}")
                
                # Simpan message_id grup untuk penghapusan nanti
                context.job.data['group_messages'] = group_messages
                
                context.job.data['last_sent_period'] = latest_period
                context.job.data['last_sent_message_id_all'] = new_message_all.message_id
                context.job.data['last_sent_message_id_latest'] = new_message_latest.message_id
            else:
                logging.info(f"No new period detected. Not sending new messages.")

        else:
            await context.bot.send_message(chat_id, "❌ Gagal mendapatkan informasi Winggo. Terjadi kesalahan pada API.")
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Error when sending API request to '{API_WINGGO_URL}': {e}")
    except Exception as e:
        logging.error(f"Error in fetch_and_send_winggo_data: {e}")

# =========================
# MARK: WINGGO COMMAND HANDLER
# =========================
async def winggo(update: Update, context: CallbackContext) -> None:
    """Starts automatic updates for Winggo rounds every 10 seconds. Only admin can trigger."""
    user_id = update.effective_user.id
    admin_ids = load_admin_ids()
    if user_id not in admin_ids:
        await update.message.reply_text("❌ Hanya admin yang dapat menjalankan perintah ini.")
        return

    chat_id = update.effective_chat.id
    
    current_jobs = context.job_queue.get_jobs_by_name(str(chat_id))
    if not current_jobs:
        await update.message.reply_text("✅ Pembaruan Winggo otomatis telah dimulai. Bot akan mengirim pesan setiap kali periode baru muncul. Gunakan /stop untuk menghentikannya.")
        context.job_queue.run_repeating(
            fetch_and_send_winggo_data,
            interval=5,  # Ubah dari 30 ke 10 detik
            first=0,
            chat_id=chat_id,
            name=str(chat_id),
            data={'chat_id': chat_id, 'last_sent_period': None, 'last_sent_message_id_all': None, 'last_sent_message_id_latest': None, 'group_messages': {}}
        )
    else:
        await update.message.reply_text("ℹ️ Pembaruan Winggo sudah berjalan.")

# =========================
# MARK: STOP WINGGO COMMAND HANDLER
# =========================
async def stop_winggo(update: Update, context: CallbackContext) -> None:
    """Stops the automatic Winggo updates."""
    chat_id = update.effective_chat.id
    current_jobs = context.job_queue.get_jobs_by_name(str(chat_id))
    
    if not current_jobs:
        await update.message.reply_text("ℹ️ Tidak ada pembaruan Winggo yang sedang berjalan untuk dihentikan.")
        return
        
    for job in current_jobs:
        job.schedule_removal()
    
    await update.message.reply_text("✅ Pembaruan Winggo otomatis telah dihentikan.")