flask
gunicorn

import threading
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Render Environment Variables से Token और Admin ID लेगा
BOT_TOKEN = os.environ.get("BOT_TOKEN", "यहाँ_अपना_BOT_TOKEN_डालें")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))  # अपनी Telegram User ID डालें

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# डेटा स्टोर करने के लिए
tables = {}
balances = {}

def is_admin(user_id):
    return ADMIN_ID == 0 or user_id == ADMIN_ID

def format_table(t_no):
    t = tables[t_no]
    p1 = f"✅ {t['p1']}" if t['status'] == 'win1' else t['p1']
    p2 = f"✅ {t['p2']}" if t['status'] == 'win2' else t['p2']
    header = f"❌ Table No: {t_no}" if t['status'] == 'cancel' else f"Table No: {t_no}"
    
    return (
        f"{header}\n"
        f"Player 1: {p1}\n"
        f"Player 2: {p2}\n"
        f"Amount: {t['amount']}"
    )

def get_buttons(t_no):
    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton("#win1", callback_data=f"win1_{t_no}"),
        InlineKeyboardButton("#win2", callback_data=f"win2_{t_no}"),
        InlineKeyboardButton("Cancel ❌", callback_data=f"cancel_{t_no}")
    )
    return markup

# 1. नया टेबल बनाने के लिए: /table 1 Rahul Amit 500
@bot.message_handler(commands=['table', 't'])
def create_table(message):
    if not is_admin(message.from_user.id):
        return
    try:
        parts = message.text.split()
        t_no = parts[1]
        p1 = parts[2]
        p2 = parts[3]
        amount = parts[4]

        tables[t_no] = {
            'p1': p1,
            'p2': p2,
            'amount': amount,
            'status': 'open'
        }

        sent = bot.send_message(
            message.chat.id,
            format_table(t_no),
            reply_markup=get_buttons(t_no)
        )
        # ग्रुप में होने पर ऑटोमैटिक Pin करेगा
        try:
            bot.pin_chat_message(message.chat.id, sent.message_id, disable_notification=True)
        except:
            pass
    except:
        pass  # कोई फालतू एरर मैसेज नहीं भेजेगा

# 2. बटन (#win1, #win2, Cancel ❌) दबाने पर अपडेट
@bot.callback_query_handler(func=lambda call: True)
def handle_buttons(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Only Admin")
        return

    action, t_no = call.data.split("_", 1)
    if t_no not in tables:
        return

    tables[t_no]['status'] = action

    # मैसेज एडिट करके ✅ या ❌ लगाएगा और बटन हटा देगा
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=format_table(t_no)
    )
    # Unpin करेगा
    try:
        bot.unpin_chat_message(call.message.chat.id, call.message.message_id)
    except:
        pass
    bot.answer_callback_query(call.id)

# 3. Personal या Group में बैलेंस Add करने के लिए: /add Rahul 500
@bot.message_handler(commands=['add'])
def add_balance(message):
    if not is_admin(message.from_user.id):
        return
    try:
        _, user, amt = message.text.split()
        amt = int(amt)
        balances[user] = balances.get(user, 0) + amt
        bot.reply_to(message, f"{user}: +{amt} | Total: {balances[user]}")
    except:
        pass

# 4. बैलेंस Minus करने के लिए: /minus Rahul 200
@bot.message_handler(commands=['minus'])
def minus_balance(message):
    if not is_admin(message.from_user.id):
        return
    try:
        _, user, amt = message.text.split()
        amt = int(amt)
        balances[user] = balances.get(user, 0) - amt
        bot.reply_to(message, f"{user}: -{amt} | Total: {balances[user]}")
    except:
        pass

# 5. बैलेंस देखने के लिए: /bal Rahul
@bot.message_handler(commands=['bal'])
def check_balance(message):
    try:
        _, user = message.text.split()
        bot.reply_to(message, f"{user}: {balances.get(user, 0)}")
    except:
        pass

# Render को चालू रखने के लिए Flask सर्वर
@app.route('/')
def home():
    return "Bot Running"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    threading.Thread(target=run_flask).start()
    bot.infinity_polling()
