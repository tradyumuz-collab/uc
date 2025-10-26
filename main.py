import telebot
from telebot import types
import json
import os
import time
from datetime import datetime
import config

BOT_TOKEN = config.BOT_TOKEN
DATA_FILE = config.DATA_FILE
PAYMENTS_DIR = config.PAYMENTS_DIR

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ---------- HELPERS ----------
def ensure_dirs():
    if not os.path.exists(PAYMENTS_DIR):
        os.makedirs(PAYMENTS_DIR)

def load_data():
    if not os.path.exists(DATA_FILE):
        # create default structure if missing
        data = {
            "admins": [config.MASTER_ADMIN_ID, config.SECOND_ADMIN_ID],
            "users": {},
            "orders": [],
            "prices": {
                "60 UC💵": 15000,
                "198 UC💵": 45000,
                "325 UC💵 (RP)": 65000,
                "660 UC💵 (RP)": 125000,
                "1800 UC💵": 295000,
                "1850 UC💵 (ERP)": 565000,
                "8100 UC💵": 1145000
            },
            "card": config.CARD_NUMBER,
            "promos": {}
        }
        save_data(data)
    else:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "admins" not in data:
            data["admins"] = [config.MASTER_ADMIN_ID, config.SECOND_ADMIN_ID]
            save_data(data)
    return data

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def generate_order_id():
    return str(int(time.time() * 1000))

def ensure_user(user):
    data = load_data()
    uid = str(user.id)
    if uid not in data["users"]:
        data["users"][uid] = {
            "total_orders": 0,
            "balance": 0,
            "joined_at": datetime.utcnow().isoformat()
        }
        save_data(data)

def is_admin(user_id):
    data = load_data()
    return int(user_id) in [int(a) for a in data.get("admins", [])]

def add_admin(requester_id, new_admin_id):
    data = load_data()
    master = int(data["admins"][0]) if data.get("admins") else int(config.MASTER_ADMIN_ID)
    if int(requester_id) != master:
        return False, "Faqat master-admin yangi admin qo‘shishi mumkin."
    new_admin_id = int(new_admin_id)
    if new_admin_id in data["admins"]:
        return False, "Ushbu ID allaqachon admin."
    data["admins"].append(new_admin_id)
    save_data(data)
    return True, "Yangi admin qo'shildi."

def remove_admin(requester_id, remove_id):
    data = load_data()
    master = int(data["admins"][0]) if data.get("admins") else int(config.MASTER_ADMIN_ID)
    if int(requester_id) != master:
        return False, "Faqat master-admin adminni o‘chirishi mumkin."
    remove_id = int(remove_id)
    if remove_id == master:
        return False, "Master-adminni o‘chirish mumkin emas."
    if remove_id not in data["admins"]:
        return False, "Bunday admin topilmadi."
    data["admins"].remove(remove_id)
    save_data(data)
    return True, "Admin o‘chirildi."

def find_order(data, oid):
    for o in data.get("orders", []):
        if o.get("id") == oid:
            return o
    return None

# ---------- START ----------
@bot.message_handler(commands=['start'])
def start(msg):
    ensure_user(msg.from_user)
    data = load_data()
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("💎 UC sotib olish", "💰 Balansni to'ldirish")
    markup.add("🧾 Profil", "🆕 Yangiliklar")
    markup.add("📞 Yordam")
    if is_admin(msg.from_user.id):
        markup.add("👑 Admin panel")
    bot.send_message(msg.chat.id, "👋 Salom! PUBG UC botiga xush kelibsiz.", reply_markup=markup)

# ---------- NEWS ----------
@bot.message_handler(func=lambda m: m.text == "🆕 Yangiliklar")
def news_section(msg):
    txt = (
        "📰 <b>So‘nggi yangiliklar</b>\n\n"
        "- 🔔 Bugungi chegirmalar va e'lonlar kanalimizda\n"
        f"📢 Kanalga obuna bo‘ling: {config.CHANNEL_LINK}"
    )
    bot.send_message(msg.chat.id, txt)

# ---------- BUY ----------
@bot.message_handler(func=lambda m: m.text == "💎 UC sotib olish")
def buy_uc(msg):
    data = load_data()
    prices = data.get("prices", {})
    markup = types.InlineKeyboardMarkup()
    for name, price in prices.items():
        markup.add(types.InlineKeyboardButton(f"{name} - {price:,} so'm", callback_data=f"buy_{name}"))
    bot.send_message(msg.chat.id, "💎 Qancha UC olmoqchisiz?", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("buy_"))
def ask_pubgid(call):
    uc = call.data.replace("buy_", "")
    bot.send_message(call.message.chat.id, f"🎮 PUBG ID raqamingizni kiriting (UC: {uc})")
    bot.register_next_step_handler(call.message, lambda m: choose_payment_for_order(m, uc))
def choose_payment_for_order(msg, uc):
    pubg_id = msg.text.strip()
    data = load_data()
    price = data["prices"].get(uc)
    if price is None:
        bot.send_message(msg.chat.id, "❌ Noto'g'ri UC tanlandi.")
        return

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🏦 Kartadan to'lash (chek yuborish)", callback_data=f"pay_card_{uc}_{pubg_id}"))
    markup.add(types.InlineKeyboardButton("💸 Balansdan to'lash", callback_data=f"pay_balance_{uc}_{pubg_id}"))
    bot.send_message(msg.chat.id, f"💰 {uc} narxi: {price:,} so'm\nTo'lov usulini tanlang:", reply_markup=markup)

# ---------- PAYMENT HANDLING ----------
@bot.callback_query_handler(func=lambda c: c.data.startswith(("pay_card_","pay_balance_")))
def payment_choice(call):
    parts = call.data.split("_")
    method = parts[1]
    uc = parts[2]
    pubg_id = parts[3]
    data = load_data()
    price = data["prices"].get(uc)

    if method == "balance":
        uid = str(call.from_user.id)
        ensure_user(call.from_user)
        data = load_data()
        bal = data["users"].get(uid, {}).get("balance", 0)
        if bal >= price:
            data["users"][uid]["balance"] = bal - price
            oid = generate_order_id()
            order = {
                "id": oid,
                "user_id": call.from_user.id,
                "username": getattr(call.from_user, "username", ""),
                "uc": uc,
                "price": price,
                "pubg_id": pubg_id,
                "method": "balance",
                "status": "approved",
                "created_at": datetime.utcnow().isoformat()
            }
            data["orders"].append(order)
            data["users"][uid]["total_orders"] = data["users"][uid].get("total_orders", 0) + 1
            save_data(data)
            bot.send_message(call.message.chat.id, f"✅ To'lov balansdan yechildi. Buyurtma ID: {oid}. UC tez orada yuboriladi.")
            for adm in data.get("admins", []):
                try:
                    bot.send_message(int(adm), f"💳 Yangi buyurtma (balans) ID:{oid}\n@{order['username']}\n{uc} - {price:,} so'm\nPUBG ID: {pubg_id}\nStatus: approved")
                except:
                    pass
        else:
            bot.send_message(call.message.chat.id, f"❌ Sizning balansingiz yetarli emas. Joriy balans: {bal} so'm")
        return

    data = load_data()
    card = data.get("card", config.CARD_NUMBER)
    if method == "card":
        bot.send_message(call.message.chat.id, f"💳 Kartaga o‘tkazing:\n<code>{card}</code>\n💰 Miqdor: {price:,} so'm\nTo'lovni amalga oshirib, chek (screenshot)ni yuboring.")
        bot.register_next_step_handler(call.message, lambda m: handle_manual_payment(m, uc, pubg_id, price, method))

def handle_manual_payment(msg, uc, pubg_id, price, method):
    data = load_data()
    uid = str(msg.from_user.id)
    ensure_user(msg.from_user)

    file_id = msg.photo[-1].file_id if msg.photo else None
    oid = generate_order_id()
    order = {
        "id": oid,
        "user_id": msg.from_user.id,
        "username": getattr(msg.from_user, "username", ""),
        "uc": uc,
        "price": price,
        "pubg_id": pubg_id,
        "method": method,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
        "payment_file_id": file_id
    }
    data["orders"].append(order)
    data["users"][uid]["total_orders"] = data["users"][uid].get("total_orders", 0) + 1
    save_data(data)

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"approve_{oid}"),
               types.InlineKeyboardButton("❌ Rad etish", callback_data=f"reject_{oid}"))
    caption = (f"🆕 Yangi chek / to'lov tekshiruvi\nID: {oid}\n@{order['username']}\n{uc} — {price:,} so'm\nPUBG ID: {pubg_id}\nStatus: pending")
    for adm in data.get("admins", []):
        try:
            if file_id:
                bot.send_photo(int(adm), file_id, caption=caption, reply_markup=markup)
            else:
                bot.send_message(int(adm), caption, reply_markup=markup)
        except:
            pass

    bot.send_message(msg.chat.id, f"✅ To'lov ma'lumotlaringiz qabul qilindi. Admin tekshiradi. Buyurtma ID: {oid}")

# ---------- SUPPORT ----------
@bot.message_handler(func=lambda m: m.text == "📞 Yordam")
def support(msg):
    bot.send_message(msg.chat.id, "📩 Murojaatingizni yozing — adminga yuboraman.")
    bot.register_next_step_handler(msg, forward_support)

def forward_support(msg):
    text = msg.text or ""
    user = msg.from_user
    data = load_data()
    for adm in data.get("admins", []):
        try:
            bot.send_message(int(adm), f"🆘 Yangi murojaat!\n👤 @{getattr(user, 'username', '')}\nID: {user.id}\n\n{text}")
        except:
            pass
    bot.send_message(msg.chat.id, "✅ Murojaatingiz adminlarga yuborildi.")

# ---------- FALLBACK ----------
@bot.message_handler(func=lambda m: True, content_types=['text','photo'])
def fallback(msg):
    if msg.content_type == "photo":
        bot.send_message(msg.chat.id, "Agar bu chek bo‘lsa, iltimos kerakli buyurtma qadamida yuboring.")
    else:
        if msg.text and msg.text.startswith("/"):
            return
        bot.send_message(msg.chat.id, "🔹 Men tushunmadim. Asosiy menyudan tanlang yoki /start bosing.")

# ---------- RUN ----------
if __name__ == "__main__":
    ensure_dirs()
    print("🤖 Bot ishga tushdi (PUBG UC versiyasi)...")
    bot.infinity_polling()
