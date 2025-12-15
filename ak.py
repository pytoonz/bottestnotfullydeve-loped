import telebot
import random
import string
import requests
import time
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

# ────── (ONLY CHANGE THESE 3 LINES) ──────
BOT_TOKEN = "8209562872:AAEPVHei17ZbZlh2xEc1RhxLIaNWj5O_FX4"  
PREMIUM_USERS = [7935043761]  # ← Put your Telegram ID here
# ───────────────────────────────────────────────

bot = telebot.TeleBot(BOT_TOKEN)
session_data = {}

def init(chat_id):
    if chat_id not in session_data:
        session_data[chat_id] = {"main": None, "target": None}

def menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("Set Main Session", "Set Target Session")
    markup.add("SWAP NOW")
    return markup

def validate_session(sessionid, type_):
    url = "https://i.instagram.com/api/v1/accounts/current_user/"
    headers = {
        "User-Agent": "Instagram 194.0.0.36.172 Android",
        "Cookie": f"sessionid={sessionid}",
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            return r.json()["user"]["username"]
    except:
        pass
    return None

def change_username(sessionid, new_username, chat_id):
    csrf = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    url = "https://www.instagram.com/api/v1/web/accounts/edit/"
    data = {"username": new_username.lstrip('@')}
    headers = {
        "cookie": f"sessionid={sessionid}; csrftoken={csrf}",
        "x-csrftoken": csrf,
        "x-ig-app-id": "936619743392459",
        "x-ig-www-claim": "0",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "content-type": "application/x-www-form-urlencoded"
    }
    try:
        r = requests.post(url, data=data, headers=headers, timeout=10)
        return r.status_code == 200 and r.json().get("status") == "ok"
    except:
        return False

@bot.message_handler(commands=["start"])
def start(m):
    if m.chat.id not in PREMIUM_USERS:
        return bot.reply_to(m, "Premium only.")
    init(m.chat.id)
    bot.send_message(m.chat.id, "*Instagram Username Swapper Ready*\n"
                                "1. Set Main Session (your current account)\n"
                                "2. Set Target (the account that currently has the name you want)\n"
                                "3. Press SWAP NOW", parse_mode="Markdown", reply_markup=menu())

@bot.message_handler(func=lambda m: m.text in ["Set Main Session", "Set Target Session", "SWAP NOW"])
def handle(m):
    chat_id = m.chat.id
    init(chat_id)

    if m.text == "Set Main Session":
        bot.send_message(chat_id, "Send Main account sessionid")
        bot.register_next_step_handler(m, lambda msg: save_session(msg, "main"))

    elif m.text == "Set Target Session":
        bot.send_message(chat_id, "Send Target account sessionid")
        bot.register_next_step_handler(m, lambda msg: save_session(msg, "target"))

    elif m.text == "SWAP NOW":
        main = session_data[chat_id]["main"]
        target = session_data[chat_id]["target"]
        
        if not main or not target:
            return bot.send_message(chat_id, "Set both sessions first!", reply_markup=menu())

        main_user = validate_session(main, "main")
        target_user = validate_session(target, "target")
        
        if not main_user or not target_user:
            return bot.send_message(chat_id, "One of the sessions is dead or invalid.", reply_markup=menu())

        bot.send_message(chat_id, f"Starting swap...\nMain: @{main_user}\nTarget: @{target_user}")

        # Step 1: Free the username from target
        rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
        if not change_username(target, rand, chat_id):
            return bot.send_message(chat_id, "Failed to free target username")

        # Step 2: Take the name with main account
        if change_username(main, target_user, chat_id):
            bot.send_message(chat_id, f"SUCCESS!\n@{main_user} → @{target_user}\nName is now yours!")
        else:
            bot.send_message(chat_id, "Failed to take the name (probably already taken)")
            # Optional: revert target back
            change_username(target, target_user, chat_id)

def save_session(m, type_):
    sessionid = m.text.strip()
    username = validate_session(sessionid, type_)
    if username:
        session_data[m.chat.id][type_] = sessionid
        bot.send_message(m.chat.id, f"{type_.title()} session saved → @{username}", reply_markup=menu())
    else:
        bot.send_message(m.chat.id, "Invalid or expired sessionid", reply_markup=menu())

bot.polling(none_stop=True)