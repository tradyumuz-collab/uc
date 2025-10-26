# config.py
import os

# === Asosiy sozlamalar ===

# Bot token (Telegramdan olgan tokenni yozing)
BOT_TOKEN = os.getenv("BOT_TOKEN", "8111477393:AAGyc9VlSw10Gk2PpACs2mh9ZEtQM33XRIs")

# Adminlar ID (faqat son, vergul bilan ajratilgan emas)
MASTER_ADMIN_ID = int(os.getenv("MASTER_ADMIN_ID", "7903688837"))
SECOND_ADMIN_ID = int(os.getenv("SECOND_ADMIN_ID", "8017321821"))

# Yangiliklar kanali
CHANNEL_LINK = os.getenv("CHANNEL_LINK", "https://t.me/ferruzbek_011p")

# To‘lov uchun karta raqami (foydalanuvchiga ko‘rsatiladi)
CARD_NUMBER = os.getenv("CARD_NUMBER", "9860176619790718")

# Ma’lumotlar fayli
DATA_FILE = os.getenv("DATA_FILE", "data.json")

# To‘lov fayllari saqlanadigan papka
PAYMENTS_DIR = os.getenv("PAYMENTS_DIR", "payments")

