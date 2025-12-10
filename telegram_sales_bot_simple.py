import telebot
import sqlite3
from telebot import types
from datetime import datetime

# ================== AYARLAR ==================
BOT_TOKEN = "7881071017:AAGCFUebl91alCJ-x1JVWGQULrloQrvSlKM"  # BOT TOKENİNİ BURAYA YAZ
ADMIN_ID = 7984910853
IBAN_TEXT = "TR10 0006 2001 0910 0006 6284 31\nAlıcı: Ali Gödek"
PDF_PATH = "package.pdf"
FIYAT = "40₺"

# ================== VERİTABANI ==================
conn = sqlite3.connect("orders.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    status TEXT
)
""")
conn.commit()

bot = telebot.TeleBot(BOT_TOKEN)

# ================== SAAT KONTROL ==================
def satis_acik_mi():
    saat = datetime.now().hour
    if 0 <= saat < 12:
        return False
    return True

# ================== START ==================
@bot.message_handler(commands=['start'])
def start(message):

    if not satis_acik_mi():
        bot.send_message(
            message.chat.id,
            "⏰ Şu an GECE MODUNDAYIZ.\n\n"
            "Ödemenizi garantiye almak için lütfen\n"
            "🕛 **ÖĞLEN 12:00'dan sonra sipariş oluşturun.**"
        )
        return

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Satın Al", callback_data="buy"))

    bot.send_message(
        message.chat.id,
        "🤖 1000+ YAPAY ZEKA PROMPT PAKETİ\n\n"
        "✅ Viral video promptları\n"
        "✅ Para kazandıran bot promptları\n"
        "✅ Reklam metni yazdırma\n"
        "✅ Freelancer iş alma\n"
        "✅ E-ticaret açıklamaları\n"
        "✅ Otomatik kazanç sistemleri\n\n"
        f"💰 Fiyat: {FIYAT}\n"
        "📩 Ödeme sonrası ANINDA teslim\n\n"
        "Satın almak için aşağıya bas 👇",
        reply_markup=kb
    )

# ================== TÜM BUTONLAR ==================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):

    if not satis_acik_mi():
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "⏰ Şu anda gece modundayız.\n"
            "🕛 Lütfen öğlen 12:00’dan sonra sipariş oluştur."
        )
        return

    # ✅ SATIN AL
    if call.data == "buy":
        bot.answer_callback_query(call.id)

        user_id = call.from_user.id
        username = call.from_user.username

        cur.execute(
            "INSERT INTO orders (user_id, username, status) VALUES (?,?,?)",
            (user_id, username, "waiting")
        )
        conn.commit()
        order_id = cur.lastrowid

        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("✅ Ödeme Yaptım", callback_data=f"paid_{order_id}"))

        bot.send_message(call.message.chat.id, f"📦 Sipariş No: {order_id}")
        bot.send_message(call.message.chat.id, f"💳 IBAN:\n{IBAN_TEXT}")
        bot.send_message(
            call.message.chat.id,
            f"✅ {FIYAT} ödeme yaptıysan aşağıdan devam et",
            reply_markup=kb
        )

    elif call.data.startswith("paid_"):
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "📸 Lütfen dekontu FOTOĞRAF olarak gönder.")

# ================== DEKONT ==================
@bot.message_handler(content_types=['photo'])
def receipt(message):

    if not satis_acik_mi():
        bot.reply_to(message, "⏰ Gece saatlerinde onay alınmaz. Öğlen 12:00 sonrası tekrar gönder.")
        return

    user_id = message.from_user.id
    username = message.from_user.username

    cur.execute("SELECT id FROM orders WHERE user_id=? AND status='waiting'", (user_id,))
    row = cur.fetchone()

    if not row:
        bot.reply_to(message, "❌ Bekleyen siparişin yok.")
        return

    order_id = row[0]
    cur.execute("UPDATE orders SET status='paid' WHERE id=?", (order_id,))
    conn.commit()

    bot.reply_to(message, "✅ Dekont alındı. Onay bekleniyor.")

    admin_text = (
        f"✅ YENİ ÖDEME\n\n"
        f"👤 @{username}\n"
        f"🆔 {user_id}\n"
        f"📦 Sipariş: {order_id}\n\n"
        f"/onayla {order_id}\n"
        f"/red {order_id}"
    )

    bot.send_message(ADMIN_ID, admin_text)
    bot.send_photo(ADMIN_ID, message.photo[-1].file_id)

# ================== ONAY ==================
@bot.message_handler(commands=['onayla'])
def approve(message):
    if message.from_user.id != ADMIN_ID:
        return

    order_id = int(message.text.split()[1])

    cur.execute("SELECT user_id FROM orders WHERE id=?", (order_id,))
    user = cur.fetchone()

    if not user:
        bot.reply_to(message, "❌ Sipariş yok.")
        return

    user_id = user[0]
    cur.execute("UPDATE orders SET status='done' WHERE id=?", (order_id,))
    conn.commit()

    pdf = open(PDF_PATH, "rb")
    bot.send_document(user_id, pdf, caption="✅ Ödemen onaylandı – PDF teslim edildi")

    bot.reply_to(message, "✅ PDF gönderildi.")

# ================== RED ==================
@bot.message_handler(commands=['red'])
def reject(message):
    if message.from_user.id != ADMIN_ID:
        return

    order_id = int(message.text.split()[1])

    cur.execute("SELECT user_id FROM orders WHERE id=?", (order_id,))
    user = cur.fetchone()

    if not user:
        bot.reply_to(message, "❌ Sipariş yok.")
        return

    user_id = user[0]
    cur.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
    conn.commit()

    bot.send_message(user_id, "❌ Ödeme reddedildi.")
    bot.reply_to(message, "❌ Reddedildi.")

# ================== ÇALIŞTIR ==================
print("✅ BOT ÇALIŞIYOR...")
bot.infinity_polling(skip_pending=True)
