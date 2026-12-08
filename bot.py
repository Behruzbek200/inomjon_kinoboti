import os
import time
import threading
import psycopg2
from flask import Flask
import telebot
from telebot import types

# ================= SOZLAMALAR =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "SIZNING_BOT_TOKENINGIZ")
DATABASE_URL = os.environ.get("DATABASE_URL", "SIZNING_SUPABASE_POSTGRES_URL")
SUPER_ADMIN_ID = int(os.environ.get("SUPER_ADMIN_ID", "111111111"))  # SIZNING ID (Limit boshqaruvi)
MAIN_ADMIN_ID = int(os.environ.get("MAIN_ADMIN_ID", "222222222"))    # MIJOZ ID (Kino va kanallar admini)
MOVIES_CHANNEL_URL = os.environ.get("MOVIES_CHANNEL_URL", "https://t.me/sizning_kinolar_kanalingiz")
# ==============================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
db_lock = threading.Lock()
app = Flask(__name__)

@app.route('/')
def home():
    return "Kino Bot 24/7 faol ishlamoqda!", 200

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def get_db():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    with db_lock:
        conn = get_db()
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            lang TEXT DEFAULT 'uz',
            notify INTEGER DEFAULT 1,
            joined_at BIGINT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins (
            user_id BIGINT PRIMARY KEY,
            username TEXT
        )''')
        c.execute("INSERT INTO admins (user_id, username) VALUES (%s, %s) ON CONFLICT (user_id) DO NOTHING",
                  (MAIN_ADMIN_ID, "MainAdmin"))
        c.execute("INSERT INTO admins (user_id, username) VALUES (%s, %s) ON CONFLICT (user_id) DO NOTHING",
                  (SUPER_ADMIN_ID, "SuperAdmin"))
        
        c.execute('''CREATE TABLE IF NOT EXISTS channels (
            id SERIAL PRIMARY KEY,
            chat_id BIGINT,
            title TEXT,
            invite_link TEXT,
            is_request INTEGER DEFAULT 0,
            target_limit INTEGER DEFAULT 0,
            current_count INTEGER DEFAULT 0
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS join_requests (
            user_id BIGINT,
            chat_id BIGINT,
            PRIMARY KEY (user_id, chat_id)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS channel_joins (
            user_id BIGINT,
            channel_db_id INTEGER,
            PRIMARY KEY (user_id, channel_db_id)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS movies (
            code INTEGER PRIMARY KEY,
            file_id TEXT,
            title TEXT,
            description TEXT,
            year TEXT,
            genre TEXT,
            views INTEGER DEFAULT 0
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS view_logs (
            id SERIAL PRIMARY KEY,
            user_id BIGINT,
            movie_code INTEGER,
            viewed_at BIGINT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS reactions (
            user_id BIGINT,
            movie_code INTEGER,
            type TEXT,
            PRIMARY KEY (user_id, movie_code)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS saved_movies (
            user_id BIGINT,
            movie_code INTEGER,
            PRIMARY KEY (user_id, movie_code)
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS comments (
            id SERIAL PRIMARY KEY,
            movie_code INTEGER,
            user_id BIGINT,
            user_name TEXT,
            text TEXT,
            approved INTEGER DEFAULT 0
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS movie_requests (
            id SERIAL PRIMARY KEY,
            user_id BIGINT,
            user_name TEXT,
            movie_name TEXT,
            status TEXT DEFAULT 'pending',
            created_at BIGINT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )''')
        defaults = [
            ('footer_text', ''),
            ('footer_active', '0'),
            ('bot_active', '1'),
            ('bot_expire_at', '0'),
            ('expire_notified', '0')
        ]
        for k, v in defaults:
            c.execute("INSERT INTO settings (key, value) VALUES (%s, %s) ON CONFLICT (key) DO NOTHING", (k, v))
        conn.commit()
        conn.close()

init_db()

# ================= TILLAR LUG'ATI =================
TEXTS = {
    "uz": {
        "welcome": "🎬 <b>Xush kelibsiz!</b>\nKino kodini yuboring yoki menyudan kerakli bo‘limni tanlang:",
        "sub_text": "⚠️ <b>Kino ko‘rish va botdan foydalanish uchun quyidagi kanallarga obuna bo‘ling (yoki so‘rov yuboring):</b>",
        "check_btn": "✅ Tekshirish",
        "not_sub": "❌ Siz hali barcha kanallarga a'zo bo'lmadingiz!",
        "search": "🔍 Kino qidirish",
        "genres": "🎭 Janrlar",
        "top": "🔥 Top kinolar",
        "random": "🎲 Tasodifiy kino",
        "saved": "💾 Saqlanganlar",
        "req_movie": "🎬 Kino so'rash",
        "channel_btn": "📢 Kinolar kanali",
        "notify_on": "🔔 Bildirishnoma: Yoqilgan",
        "notify_off": "🔕 Bildirishnoma: O'chirilgan",
        "lang_btn": "🌐 Tilni o'zgartirish",
        "support": "📩 Adminga murojaat",
        "ask_code": "🔎 <b>Kino kodini yoki nomini yuboring:</b>",
        "not_found": "😔 Bunday kod yoki nomdagi kino topilmadi. «🎬 Kino so'rash» orqali buyurtma berishingiz mumkin!",
        "save_btn": "💾 Saqlash",
        "saved_ok": "✅ Kino saqlanganlarga qo'shildi!",
        "already_saved": "ℹ️ Bu kino allaqachon saqlangan.",
        "share_btn": "📤 Do'stlarga ulashish",
        "comments_btn": "💬 Izohlar",
        "add_comment": "✍️ Izoh qoldirish",
        "comment_sent": "✅ Izohingiz adminga yuborildi. Tasdiqlangach barchaga ko'rinadi!",
        "req_ask": "🎬 <b>Qaysi kinoni botga qo‘shishimizni xohlaysiz?</b>\nKino nomini (va iloji bo‘lsa yilini) yozib yuboring:",
        "req_sent": "✅ Buyurtmangiz qabul qilindi! Kino botga yuklanishi bilan sizga xabar beramiz.",
        "support_ask": "✍️ Adminga xabaringizni yozing:",
        "support_sent": "✅ Xabaringiz adminga yetkazildi!",
        "bot_paused": "⚠️ <b>Bot vaqtincha to‘xtatilgan (texnik profilaktika yoki ijara muddati tugagan).</b>\nTez orada qayta ishga tushadi!"
    },
    "ru": {
        "welcome": "🎬 <b>Добро пожаловать!</b>\nОтправьте код фильма или выберите раздел в меню:",
        "sub_text": "⚠️ <b>Чтобы смотреть фильмы, подпишитесь на каналы или подайте заявку:</b>",
        "check_btn": "✅ Проверить",
        "not_sub": "❌ Вы подписались не на все каналы!",
        "search": "🔍 Поиск фильма",
        "genres": "🎭 Жанры",
        "top": "🔥 Топ фильмы",
        "random": "🎲 Случайный фильм",
        "saved": "💾 Сохранённые",
        "req_movie": "🎬 Заказать фильм",
        "channel_btn": "📢 Канал с фильмами",
        "notify_on": "🔔 Уведомления: Вкл",
        "notify_off": "🔕 Уведомления: Выкл",
        "lang_btn": "🌐 Сменить язык",
        "support": "📩 Написать админу",
        "ask_code": "🔎 <b>Отправьте код или название фильма:</b>",
        "not_found": "😔 Фильм не найден. Вы можете заказать его через «🎬 Заказать фильм»!",
        "save_btn": "💾 Сохранить",
        "saved_ok": "✅ Фильм сохранён!",
        "already_saved": "ℹ️ Фильм уже в сохранённых.",
        "share_btn": "📤 Поделиться",
        "comments_btn": "💬 Комментарии",
        "add_comment": "✍️ Оставить отзыв",
        "comment_sent": "✅ Отзыв отправлен админу на проверку!",
        "req_ask": "🎬 <b>Какой фильм добавить в бот?</b>\nНапишите название (и год выхода):",
        "req_sent": "✅ Заказ принят! Мы уведомим вас, когда фильм будет добавлен.",
        "support_ask": "✍️ Напишите сообщение админу:",
        "support_sent": "✅ Ваше сообщение отправлено!",
        "bot_paused": "⚠️ <b>Бот временно приостановлен.</b>\nСкоро он снова заработает!"
    },
    "en": {
        "welcome": "🎬 <b>Welcome!</b>\nSend a movie code or choose an option from the menu:",
        "sub_text": "⚠️ <b>Please subscribe or send a join request to continue:</b>",
        "check_btn": "✅ Verify",
        "not_sub": "❌ You haven't joined all channels yet!",
        "search": "🔍 Search Movie",
        "genres": "🎭 Genres",
        "top": "🔥 Top Movies",
        "random": "🎲 Random Movie",
        "saved": "💾 Saved",
        "req_movie": "🎬 Request Movie",
        "channel_btn": "📢 Movies Channel",
        "notify_on": "🔔 Notifications: ON",
        "notify_off": "🔕 Notifications: OFF",
        "lang_btn": "🌐 Language",
        "support": "📩 Contact Admin",
        "ask_code": "🔎 <b>Send movie code or title:</b>",
        "not_found": "😔 Movie not found. Use «🎬 Request Movie» to ask for it!",
        "save_btn": "💾 Save",
        "saved_ok": "✅ Saved to bookmarks!",
        "already_saved": "ℹ️ Already saved.",
        "share_btn": "📤 Share",
        "comments_btn": "💬 Comments",
        "add_comment": "✍️ Write a comment",
        "comment_sent": "✅ Comment sent for admin approval!",
        "req_ask": "🎬 <b>Which movie would you like us to add?</b>\nSend the movie title (and year):",
        "req_sent": "✅ Request received! We'll notify you once it's added.",
        "support_ask": "✍️ Write your message to admin:",
        "support_sent": "✅ Message sent to admin!",
        "bot_paused": "⚠️ <b>The bot is temporarily paused.</b>\nPlease check back later!"
    }
}

GENRES_LIST = ["Jangari", "Komediya", "Qo'rqinchli (Ujas)", "Fantastika", "Drama", "Hind kinolari", "Multfilmlar", "O'zbek kinolari"]

# ================= YORDAMCHI VA SUPER ADMIN MUDDAT FUNKSIYALARI =================
def get_setting(key):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key=%s", (key,))
    res = cur.fetchone()
    conn.close()
    return res[0] if res else ""

def set_setting(key, value):
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO settings (key, value) VALUES (%s, %s) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                    (key, str(value)))
        conn.commit()
        conn.close()

def get_user_lang(user_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT lang FROM users WHERE user_id=%s", (user_id,))
    res = cur.fetchone()
    conn.close()
    return res[0] if res else "uz"

def is_admin(user_id):
    if user_id in [SUPER_ADMIN_ID, MAIN_ADMIN_ID]:
        return True
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM admins WHERE user_id=%s", (user_id,))
    res = cur.fetchone()
    conn.close()
    return res is not None

# Bot muddatini tekshirish — FAQAT SUPER_ADMIN_ID bloklanmaydi, MAIN_ADMIN_ID ham muddat tugasa bloklanadi!
def check_bot_active(chat_id=None, user_id=None):
    if user_id == SUPER_ADMIN_ID:
        return True

    active = get_setting("bot_active")
    expire_at = int(get_setting("bot_expire_at") or "0")
    now = int(time.time())

    if active == "1" and expire_at > 0 and now >= expire_at:
        set_setting("bot_active", "0")
        if get_setting("expire_notified") == "0":
            set_setting("expire_notified", "1")
            markup = types.InlineKeyboardMarkup(row_width=2)
            markup.add(
                types.InlineKeyboardButton("🟢 +1 oy (30 kun) yoqish", callback_data="lic_30"),
                types.InlineKeyboardButton("♾ Cheksiz yoqish", callback_data="lic_0")
            )
            try:
                bot.send_message(
                    SUPER_ADMIN_ID,
                    "⏰ <b>DIQQAT! Botning ishlash muddati (limiti) tugadi va bot avtomatik to‘xtatildi!</b>\n\n"
                    "Botni qayta yoqish uchun tugmani bosing yoki /owner buyrug‘ini yuboring:",
                    reply_markup=markup
                )
            except Exception:
                pass
        active = "0"

    if active != "1":
        if chat_id and user_id:
            lang = get_user_lang(user_id)
            bot.send_message(chat_id, TEXTS[lang]["bot_paused"])
        return False
    return True

def license_watcher():
    while True:
        try:
            check_bot_active()
        except Exception:
            pass
        time.sleep(60)

# ================= MAJBURIY OBUNA VA ZAYAVKA TIZIMI =================
def increment_channel_stat(user_id, channel_db_id):
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM channel_joins WHERE user_id=%s AND channel_db_id=%s", (user_id, channel_db_id))
        if cur.fetchone():
            conn.close()
            return

        cur.execute("INSERT INTO channel_joins (user_id, channel_db_id) VALUES (%s, %s)", (user_id, channel_db_id))
        cur.execute("UPDATE channels SET current_count = current_count + 1 WHERE id=%s", (channel_db_id,))
        cur.execute("SELECT title, target_limit, current_count FROM channels WHERE id=%s", (channel_db_id,))
        row = cur.fetchone()
        if row:
            title, target_limit, current_count = row
            if target_limit > 0 and current_count >= target_limit:
                cur.execute("DELETE FROM channels WHERE id=%s", (channel_db_id,))
                conn.commit()
                conn.close()
                try:
                    bot.send_message(
                        MAIN_ADMIN_ID,
                        f"🎯 <b>Limit to‘ldi va avtomatik uzildi!</b>\n\n📢 Kanal: <b>{title}</b>\n👥 Yig‘ildi: <b>{current_count} / {target_limit}</b>"
                    )
                except Exception:
                    pass
                return
        conn.commit()
        conn.close()

@bot.chat_join_request_handler()
def handle_join_request(request: types.ChatJoinRequest):
    user_id = request.from_user.id
    chat_id = request.chat.id
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO join_requests (user_id, chat_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (user_id, chat_id))
        cur.execute("SELECT id FROM channels WHERE chat_id=%s", (chat_id,))
        ch = cur.fetchone()
        conn.commit()
        conn.close()
    if ch:
        increment_channel_stat(user_id, ch[0])

def check_subscription(user_id):
    if is_admin(user_id):
        return True, []
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, chat_id, title, invite_link, is_request FROM channels")
    channels = cur.fetchall()
    not_subscribed = []
    passed_channel_ids = []

    for ch_db_id, chat_id, title, invite_link, is_req in channels:
        if is_req == 1:
            cur.execute("SELECT 1 FROM join_requests WHERE user_id=%s AND chat_id=%s", (user_id, chat_id))
            if cur.fetchone():
                passed_channel_ids.append(ch_db_id)
                continue
        try:
            member = bot.get_chat_member(chat_id, user_id)
            if member.status in ['member', 'administrator', 'creator']:
                passed_channel_ids.append(ch_db_id)
                continue
        except Exception:
            pass
        not_subscribed.append((title, invite_link))
    conn.close()

    for ch_db_id in passed_channel_ids:
        increment_channel_stat(user_id, ch_db_id)

    return len(not_subscribed) == 0, not_subscribed

def ensure_subscribed(chat_id, user_id):
    lang = get_user_lang(user_id)
    ok, missing = check_subscription(user_id)
    if ok:
        return True
    markup = types.InlineKeyboardMarkup(row_width=1)
    for title, link in missing:
        markup.add(types.InlineKeyboardButton(text=f"➕ {title}", url=link))
    markup.add(types.InlineKeyboardButton(text=TEXTS[lang]["check_btn"], callback_data="check_sub"))
    bot.send_message(chat_id, TEXTS[lang]["sub_text"], reply_markup=markup)
    return False

def get_main_menu(user_id):
    lang = get_user_lang(user_id)
    t = TEXTS[lang]
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT notify FROM users WHERE user_id=%s", (user_id,))
    notify = cur.fetchone()
    conn.close()
    notify_state = notify[0] if notify else 1

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton(t["search"]), types.KeyboardButton(t["genres"]))
    markup.add(types.KeyboardButton(t["top"]), types.KeyboardButton(t["random"]))
    markup.add(types.KeyboardButton(t["saved"]), types.KeyboardButton(t["req_movie"]))
    markup.add(types.KeyboardButton(t["channel_btn"]), types.KeyboardButton(t["notify_on"] if notify_state == 1 else t["notify_off"]))
    markup.add(types.KeyboardButton(t["lang_btn"]), types.KeyboardButton(t["support"]))
    return markup

# ================= START, DEEP-LINK VA TIL TANLASH =================
@bot.message_handler(commands=['start'])
def start_cmd(message):
    user_id = message.from_user.id
    if not check_bot_active(message.chat.id, user_id):
        return

    username = message.from_user.username or ""
    full_name = message.from_user.full_name
    args = message.text.split()
    deep_code = int(args[1]) if len(args) > 1 and args[1].isdigit() else None

    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE user_id=%s", (user_id,))
        exists = cur.fetchone()
        if not exists:
            cur.execute("INSERT INTO users (user_id, username, full_name, joined_at) VALUES (%s, %s, %s, %s)",
                        (user_id, username, full_name, int(time.time())))
            conn.commit()
            conn.close()
            markup = types.InlineKeyboardMarkup(row_width=3)
            cb_suffix = f"_{deep_code}" if deep_code else ""
            markup.add(
                types.InlineKeyboardButton("🇺🇿 O'zbek", callback_data=f"setlang_uz{cb_suffix}"),
                types.InlineKeyboardButton("🇷🇺 Русский", callback_data=f"setlang_ru{cb_suffix}"),
                types.InlineKeyboardButton("🇬🇧 English", callback_data=f"setlang_en{cb_suffix}")
            )
            bot.send_message(user_id, "🌐 <b>Tilni tanlang / Выберите язык / Choose language:</b>", reply_markup=markup)
            return
        else:
            cur.execute("UPDATE users SET username=%s, full_name=%s WHERE user_id=%s", (username, full_name, user_id))
            conn.commit()
            conn.close()

    if not ensure_subscribed(message.chat.id, user_id):
        return

    if deep_code:
        send_movie_card(message.chat.id, user_id, deep_code)
    else:
        lang = get_user_lang(user_id)
        bot.send_message(message.chat.id, TEXTS[lang]["welcome"], reply_markup=get_main_menu(user_id))

@bot.callback_query_handler(func=lambda call: call.data.startswith("setlang_"))
def set_language_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    parts = call.data.split("_")
    lang = parts[1]
    deep_code = int(parts[2]) if len(parts) > 2 else None
    user_id = call.from_user.id

    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("UPDATE users SET lang=%s WHERE user_id=%s", (lang, user_id))
        conn.commit()
        conn.close()

    bot.delete_message(call.message.chat.id, call.message.message_id)
    if not ensure_subscribed(call.message.chat.id, user_id):
        return
    if deep_code:
        send_movie_card(call.message.chat.id, user_id, deep_code)
    else:
        bot.send_message(call.message.chat.id, TEXTS[lang]["welcome"], reply_markup=get_main_menu(user_id))

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub_cb(call):
    user_id = call.from_user.id
    if not check_bot_active(call.message.chat.id, user_id):
        return
    lang = get_user_lang(user_id)
    ok, _ = check_subscription(user_id)
    if ok:
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, TEXTS[lang]["welcome"], reply_markup=get_main_menu(user_id))
    else:
        bot.answer_callback_query(call.id, TEXTS[lang]["not_sub"], show_alert=True)

# ================= KINO YUBORISH =================
def send_movie_card(chat_id, user_id, movie_code):
    if not check_bot_active(chat_id, user_id):
        return
    if not ensure_subscribed(chat_id, user_id):
        return

    lang = get_user_lang(user_id)
    t = TEXTS[lang]
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT code, file_id, title, description, year, genre, views FROM movies WHERE code=%s", (movie_code,))
    movie = cur.fetchone()
    if not movie:
        conn.close()
        bot.send_message(chat_id, t["not_found"])
        return

    code, file_id, title, desc, year, genre, views = movie
    with db_lock:
        cur.execute("UPDATE movies SET views = views + 1 WHERE code=%s", (code,))
        cur.execute("INSERT INTO view_logs (user_id, movie_code, viewed_at) VALUES (%s, %s, %s)", (user_id, code, int(time.time())))
        conn.commit()

    cur.execute("SELECT COUNT(*) FROM reactions WHERE movie_code=%s AND type='like'", (code,))
    likes = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM reactions WHERE movie_code=%s AND type='dislike'", (code,))
    dislikes = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM comments WHERE movie_code=%s AND approved=1", (code,))
    comments_cnt = cur.fetchone()[0]
    conn.close()

    footer_active = get_setting("footer_active")
    footer_text = get_setting("footer_text")
    ad_block = f"\n\n━━━━━━━━━━━━━━\n{footer_text}" if (footer_active == "1" and footer_text) else ""

    caption = (
        f"🎬 <b>{title}</b>\n\n"
        f"📅 <b>Yili:</b> {year}\n"
        f"🎭 <b>Janr:</b> {genre}\n"
        f"🔢 <b>Kino kodi:</b> <code>{code}</code>\n"
        f"👁 <b>Ko‘rildi:</b> {views + 1}\n\n"
        f"📝 <b>Tavsif:</b> {desc}"
        f"{ad_block}"
    )

    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton(f"👍 {likes}", callback_data=f"react_like_{code}"),
        types.InlineKeyboardButton(f"👎 {dislikes}", callback_data=f"react_dislike_{code}"),
        types.InlineKeyboardButton(f"{t['comments_btn']} ({comments_cnt})", callback_data=f"comments_{code}")
    )
    bot_username = bot.get_me().username
    share_url = f"https://t.me/share/url?url=https://t.me/{bot_username}?start={code}&text={title}"
    markup.add(
        types.InlineKeyboardButton(t["save_btn"], callback_data=f"save_{code}"),
        types.InlineKeyboardButton(t["share_btn"], url=share_url)
    )
    bot.send_video(chat_id, file_id, caption=caption, reply_markup=markup)

# Layk / Dizlayk / Saqlash / Izohlar
@bot.callback_query_handler(func=lambda call: call.data.startswith("react_"))
def react_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    _, rtype, code = call.data.split("_")
    code = int(code)
    user_id = call.from_user.id
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT type FROM reactions WHERE user_id=%s AND movie_code=%s", (user_id, code))
        existing = cur.fetchone()
        if existing and existing[0] == rtype:
            cur.execute("DELETE FROM reactions WHERE user_id=%s AND movie_code=%s", (user_id, code))
        else:
            cur.execute("INSERT INTO reactions (user_id, movie_code, type) VALUES (%s, %s, %s) ON CONFLICT (user_id, movie_code) DO UPDATE SET type = EXCLUDED.type",
                        (user_id, code, rtype))
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM reactions WHERE movie_code=%s AND type='like'", (code,))
        likes = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM reactions WHERE movie_code=%s AND type='dislike'", (code,))
        dislikes = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM comments WHERE movie_code=%s AND approved=1", (code,))
        comments_cnt = cur.fetchone()[0]
        conn.close()

    lang = get_user_lang(user_id)
    t = TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton(f"👍 {likes}", callback_data=f"react_like_{code}"),
        types.InlineKeyboardButton(f"👎 {dislikes}", callback_data=f"react_dislike_{code}"),
        types.InlineKeyboardButton(f"{t['comments_btn']} ({comments_cnt})", callback_data=f"comments_{code}")
    )
    bot_username = bot.get_me().username
    share_url = f"https://t.me/share/url?url=https://t.me/{bot_username}?start={code}"
    markup.add(
        types.InlineKeyboardButton(t["save_btn"], callback_data=f"save_{code}"),
        types.InlineKeyboardButton(t["share_btn"], url=share_url)
    )
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=markup)
    except Exception:
        pass
    bot.answer_callback_query(call.id, "✅")

@bot.callback_query_handler(func=lambda call: call.data.startswith("save_"))
def save_movie_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    code = int(call.data.split("_")[1])
    user_id = call.from_user.id
    lang = get_user_lang(user_id)
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM saved_movies WHERE user_id=%s AND movie_code=%s", (user_id, code))
        if cur.fetchone():
            conn.close()
            bot.answer_callback_query(call.id, TEXTS[lang]["already_saved"], show_alert=True)
            return
        cur.execute("INSERT INTO saved_movies (user_id, movie_code) VALUES (%s, %s)", (user_id, code))
        conn.commit()
        conn.close()
    bot.answer_callback_query(call.id, TEXTS[lang]["saved_ok"], show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("comments_"))
def view_comments_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    code = int(call.data.split("_")[1])
    user_id = call.from_user.id
    lang = get_user_lang(user_id)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT user_name, text FROM comments WHERE movie_code=%s AND approved=1 ORDER BY id DESC LIMIT 10", (code,))
    rows = cur.fetchall()
    conn.close()
    text = f"💬 <b>Kino #{code} uchun izohlar:</b>\n\n"
    if not rows:
        text += "Hozircha izohlar yo‘q. Birinchi bo‘lib fikr bildiring!"
    else:
        for uname, ctext in rows:
            text += f"👤 <b>{uname}:</b> {ctext}\n"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(TEXTS[lang]["add_comment"], callback_data=f"addcomm_{code}"))
    bot.send_message(call.message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("addcomm_"))
def add_comment_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    code = int(call.data.split("_")[1])
    msg = bot.send_message(call.message.chat.id, "✍️ Izohingizni yozing:")
    bot.register_next_step_handler(msg, process_comment_save, code)

def process_comment_save(message, code):
    if not message.text:
        return
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO comments (movie_code, user_id, user_name, text, approved) VALUES (%s, %s, %s, %s, 0) RETURNING id",
                    (code, user_id, message.from_user.first_name, message.text))
        comm_id = cur.fetchone()[0]
        cur.execute("SELECT user_id FROM admins")
        admins = cur.fetchall()
        conn.commit()
        conn.close()

    bot.send_message(message.chat.id, TEXTS[lang]["comment_sent"])
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"apprcomm_{comm_id}"),
        types.InlineKeyboardButton("❌ O'chirish", callback_data=f"delcomm_{comm_id}")
    )
    for (adm_id,) in admins:
        if adm_id == SUPER_ADMIN_ID:
            continue
        try:
            bot.send_message(adm_id, f"💬 <b>Yangi izoh (Kino #{code}):</b>\n👤 {message.from_user.first_name}:\n\n{message.text}", reply_markup=markup)
        except Exception:
            pass

@bot.callback_query_handler(func=lambda call: call.data.startswith(("apprcomm_", "delcomm_")))
def moderate_comment_cb(call):
    action, comm_id = call.data.split("_")
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        if action == "apprcomm":
            cur.execute("UPDATE comments SET approved=1 WHERE id=%s", (int(comm_id),))
            status = "✅ Tasdiqlandi"
        else:
            cur.execute("DELETE FROM comments WHERE id=%s", (int(comm_id),))
            status = "❌ O'chirildi"
        conn.commit()
        conn.close()
    bot.edit_message_text(f"{call.message.text}\n\n<b>Holat:</b> {status}", call.message.chat.id, call.message.message_id)

# ================= JANRLAR VA SAHIFALASH =================
def send_genre_page(chat_id, genre, page=0, message_id=None):
    limit = 8
    offset = page * limit
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM movies WHERE genre=%s", (genre,))
    total = cur.fetchone()[0]
    cur.execute("SELECT code, title, year FROM movies WHERE genre=%s ORDER BY code DESC LIMIT %s OFFSET %s",
                (genre, limit, offset))
    movies = cur.fetchall()
    conn.close()

    markup = types.InlineKeyboardMarkup(row_width=1)
    for code, title, year in movies:
        markup.add(types.InlineKeyboardButton(f"🎬 {title} ({year}) [Kod: {code}]", callback_data=f"watch_{code}"))

    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️ Oldingi", callback_data=f"gpage_{genre}_{page-1}"))
    if offset + limit < total:
        nav.append(types.InlineKeyboardButton("Keyingi ➡️", callback_data=f"gpage_{genre}_{page+1}"))
    if nav:
        markup.row(*nav)

    text = f"🎭 <b>Janr: {genre}</b> (Jami: {total} ta kino)"
    if message_id:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("gpage_"))
def genre_page_cb(call):
    if not check_bot_active(call.message.chat.id, call.from_user.id):
        return
    _, genre, page = call.data.split("_")
    send_genre_page(call.message.chat.id, genre, int(page), call.message.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("watch_"))
def watch_movie_cb(call):
    code = int(call.data.split("_")[1])
    send_movie_card(call.message.chat.id, call.from_user.id, code)

# ================= SUPER ADMIN PANEL (/owner — FAQAT SIZ UCHUN) =================
@bot.message_handler(commands=['owner'])
def owner_license_menu(message):
    if message.from_user.id != SUPER_ADMIN_ID:
        return

    active = get_setting("bot_active")
    expire_at = int(get_setting("bot_expire_at") or "0")
    now = int(time.time())

    if active != "1":
        status_txt = "🔴 <b>To‘xtatilgan (O‘chiq)</b>"
    elif expire_at == 0:
        status_txt = "🟢 <b>Faol (Cheksiz muddat)</b>"
    else:
        rem_days = max(0, (expire_at - now) // 86400)
        rem_hours = max(0, ((expire_at - now) % 86400) // 3600)
        exp_date = time.strftime("%Y-%m-%d %H:%M", time.localtime(expire_at))
        status_txt = f"🟢 <b>Faol</b>\n📅 Tugash vaqti: <code>{exp_date}</code>\n⏳ Qoldi: <b>{rem_days} kun {rem_hours} soat</b>"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🟢 1 oy (30 kun) yoqish", callback_data="lic_30"),
        types.InlineKeyboardButton("🟢 15 kun yoqish", callback_data="lic_15"),
        types.InlineKeyboardButton("🟢 7 kun yoqish", callback_data="lic_7"),
        types.InlineKeyboardButton("♾ Cheksiz yoqish", callback_data="lic_0"),
        types.InlineKeyboardButton("🔴 Hozir to'xtatish", callback_data="lic_stop")
    )
    bot.send_message(
        message.chat.id,
        f"👑 <b>SUPER ADMIN — BOT MUDDATINI BOSHQARISH:</b>\n\nHozirgi holat:\n{status_txt}",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("lic_") and call.from_user.id == SUPER_ADMIN_ID)
def set_license_cb(call):
    val = call.data.split("_")[1]
    if val == "stop":
        set_setting("bot_active", "0")
        msg = "🔴 Bot to‘xtatildi! Mijoz va foydalanuvchilarga yopiq ekani ko‘rinadi."
    elif val == "0":
        set_setting("bot_active", "1")
        set_setting("bot_expire_at", "0")
        set_setting("expire_notified", "0")
        msg = "♾ Bot <b>cheksiz muddatga</b> yoqildi!"
    else:
        days = int(val)
        expire_ts = int(time.time()) + days * 86400
        set_setting("bot_active", "1")
        set_setting("bot_expire_at", str(expire_ts))
        set_setting("expire_notified", "0")
        exp_date = time.strftime("%Y-%m-%d %H:%M", time.localtime(expire_ts))
        msg = f"🟢 Bot <b>{days} kunga</b> yoqildi!\n📅 Tugash sanasi: <code>{exp_date}</code>\nMuddat tugagach sizga xabar keladi."

    bot.edit_message_text(msg, call.message.chat.id, call.message.message_id)

# ================= MIJOZ ADMIN PANELI (/admin — LIMIT KO'RINMAYDI) =================
def get_admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add("➕ Kino qo'shish", "🗑 Kino o'chirish")
    markup.add("📢 Majburiy obuna", "📝 Kino tagi reklamasi")
    markup.add("📥 Kino buyurtmalari", "📨 Rassilka (Xabar)")
    markup.add("👮‍♂️ Admin qo'shish", "📊 Mukammal statistika")
    markup.add("🔙 User menyuga qaytish")
    return markup

@bot.message_handler(commands=['admin'])
def admin_panel_cmd(message):
    user_id = message.from_user.id
    if not is_admin(user_id):
        return
    if not check_bot_active(message.chat.id, user_id):
        return
    bot.send_message(message.chat.id, "👨‍💻 <b>Admin boshqaruv paneli:</b>", reply_markup=get_admin_menu())

# --- 1. KINO QO'SHISH ---
admin_draft = {}

@bot.message_handler(func=lambda m: m.text == "➕ Kino qo'shish" and is_admin(m.from_user.id))
def add_movie_step1(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    msg = bot.send_message(message.chat.id, "1️⃣ <b>Kino videosini yuboring:</b>")
    bot.register_next_step_handler(msg, add_movie_step2)

def add_movie_step2(message):
    if not message.video:
        bot.send_message(message.chat.id, "❌ Faqat video fayl yuboring!")
        return
    admin_draft[message.from_user.id] = {"file_id": message.video.file_id}
    msg = bot.send_message(message.chat.id, "2️⃣ <b>Kino nomini kiriting:</b>")
    bot.register_next_step_handler(msg, add_movie_step3)

def add_movie_step3(message):
    if not message.text:
        return
    admin_draft[message.from_user.id]["title"] = message.text
    msg = bot.send_message(message.chat.id, "3️⃣ <b>Kino haqida to‘liq tavsif kiriting:</b>")
    bot.register_next_step_handler(msg, add_movie_step4)

def add_movie_step4(message):
    if not message.text:
        return
    admin_draft[message.from_user.id]["desc"] = message.text
    msg = bot.send_message(message.chat.id, "4️⃣ <b>Kino yilini kiriting (masalan: 2026):</b>")
    bot.register_next_step_handler(msg, add_movie_step5_code)

def add_movie_step5_code(message):
    if not message.text:
        return
    admin_draft[message.from_user.id]["year"] = message.text
    msg = bot.send_message(message.chat.id, "5️⃣ <b>Kino kodini kiriting (faqat raqam, masalan: 412):</b>")
    bot.register_next_step_handler(msg, add_movie_step6_genre)

def add_movie_step6_genre(message):
    if not message.text or not message.text.strip().isdigit():
        msg = bot.send_message(message.chat.id, "❌ Kino kodi faqat raqamlardan iborat bo‘lishi kerak! Qaytadan kiriting:")
        bot.register_next_step_handler(msg, add_movie_step6_genre)
        return

    code = int(message.text.strip())
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT title FROM movies WHERE code=%s", (code,))
    exists = cur.fetchone()
    conn.close()
    if exists:
        msg = bot.send_message(message.chat.id, f"⚠️ <code>{code}</code> kodi band (<b>{exists[0]}</b> kinosiga biriktirilgan).\nBoshqa raqamli kod kiriting:")
        bot.register_next_step_handler(msg, add_movie_step6_genre)
        return

    admin_draft[message.from_user.id]["code"] = code
    markup = types.InlineKeyboardMarkup(row_width=2)
    for g in GENRES_LIST:
        markup.add(types.InlineKeyboardButton(g, callback_data=f"setgenre_{g}"))
    bot.send_message(message.chat.id, "6️⃣ <b>Kino janrini tanlang:</b>", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("setgenre_"))
def add_movie_finish(call):
    user_id = call.from_user.id
    if user_id not in admin_draft:
        return
    genre = call.data.split("_")[1]
    data = admin_draft.pop(user_id)
    new_code = data["code"]

    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO movies (code, file_id, title, description, year, genre) VALUES (%s, %s, %s, %s, %s, %s)",
                    (new_code, data["file_id"], data["title"], data["desc"], data["year"], genre))
        conn.commit()
        conn.close()

    bot_username = bot.get_me().username
    deep_link = f"https://t.me/{bot_username}?start={new_code}"
    bot.delete_message(call.message.chat.id, call.message.message_id)
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔔 Barchaga bildirishnoma yuborish", callback_data=f"notifyall_{new_code}"))
    bot.send_message(
        call.message.chat.id,
        f"✅ <b>Kino muvaffaqiyatli qo‘shildi!</b>\n\n"
        f"🎬 <b>Nomi:</b> {data['title']}\n"
        f"🎭 <b>Janr:</b> {genre}\n"
        f"🔢 <b>Kino kodi:</b> <code>{new_code}</code>\n"
        f"🔗 <b>To‘g‘ridan-to‘g‘ri havola:</b>\n<code>{deep_link}</code>",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("notifyall_"))
def notify_all_users_cb(call):
    code = int(call.data.split("_")[1])
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT title, year, genre FROM movies WHERE code=%s", (code,))
    movie = cur.fetchone()
    cur.execute("SELECT user_id FROM users WHERE notify=1")
    users = cur.fetchall()
    conn.close()
    if not movie:
        return
    title, year, genre = movie
    bot.edit_message_text("⏳ Bildirishnoma yuborilmoqda...", call.message.chat.id, call.message.message_id)
    sent = 0
    for (uid,) in users:
        try:
            bot.send_message(uid, f"🔥 <b>Yangi premyera qo‘shildi!</b>\n\n🎬 <b>{title}</b> ({year})\n🎭 Janr: {genre}\n🔢 Kino kodi: <code>{code}</code>")
            sent += 1
            time.sleep(0.04)
        except Exception:
            pass
    bot.send_message(call.message.chat.id, f"✅ Bildirishnoma {sent} ta obunachiga yuborildi.")

# --- 2. KINO O'CHIRISH ---
@bot.message_handler(func=lambda m: m.text == "🗑 Kino o'chirish" and is_admin(m.from_user.id))
def del_movie_ask(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    msg = bot.send_message(message.chat.id, "🗑 O‘chirmoqchi bo‘lgan kino kodini yuboring:")
    bot.register_next_step_handler(msg, del_movie_do)

def del_movie_do(message):
    if not message.text or not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ Faqat raqamli kod yuboring.")
        return
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM movies WHERE code=%s", (int(message.text),))
        deleted = cur.rowcount
        conn.commit()
        conn.close()
    bot.send_message(message.chat.id, "✅ Kino o‘chirildi." if deleted else "❌ Bunday kodli kino topilmadi.")

# --- 3. KINO BUYURTMALARI ---
@bot.message_handler(func=lambda m: m.text == "📥 Kino buyurtmalari" and is_admin(m.from_user.id))
def list_movie_requests(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, user_name, movie_name FROM movie_requests WHERE status='pending' ORDER BY id ASC LIMIT 15")
    reqs = cur.fetchall()
    conn.close()
    if not reqs:
        bot.send_message(message.chat.id, "📭 Hozircha yangi kino buyurtmalari yo‘q.")
        return
    bot.send_message(message.chat.id, f"📥 <b>Kutilayotgan kino buyurtmalari ({len(reqs)} ta):</b>")
    for rid, uid, uname, mname in reqs:
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("✅ Qo'shildi (Xabar berish)", callback_data=f"reqdone_{rid}_{uid}"),
            types.InlineKeyboardButton("❌ Rad etish", callback_data=f"reqdel_{rid}")
        )
        bot.send_message(message.chat.id, f"🎬 <b>So‘ralgan kino:</b> {mname}\n👤 Kimdan: {uname} (<code>{uid}</code>)", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reqdone_"))
def req_done_cb(call):
    _, rid, uid = call.data.split("_")
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT movie_name FROM movie_requests WHERE id=%s", (int(rid),))
        row = cur.fetchone()
        cur.execute("UPDATE movie_requests SET status='done' WHERE id=%s", (int(rid),))
        conn.commit()
        conn.close()
    mname = row[0] if row else "Siz so'ragan kino"
    try:
        bot.send_message(int(uid), f"🎉 <b>Xushxabar!</b>\nSiz buyurtma bergan <b>«{mname}»</b> kinosi botga qo‘shildi! Qidiruv bo‘limidan topib tomosha qilishingiz mumkin.")
    except Exception:
        pass
    bot.edit_message_text(f"{call.message.text}\n\n<b>Holat:</b> ✅ Bajarildi.", call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reqdel_"))
def req_del_cb(call):
    rid = int(call.data.split("_")[1])
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM movie_requests WHERE id=%s", (rid,))
        conn.commit()
        conn.close()
    bot.edit_message_text(f"{call.message.text}\n\n<b>Holat:</b> ❌ O‘chirildi.", call.message.chat.id, call.message.message_id)

# --- 4. LIMITLI MAJBURIY OBUNA ---
@bot.message_handler(func=lambda m: m.text == "📢 Majburiy obuna" and is_admin(m.from_user.id))
def manage_channels(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, title, is_request, target_limit, current_count FROM channels")
    channels = cur.fetchall()
    conn.close()
    markup = types.InlineKeyboardMarkup(row_width=1)
    for cid, title, is_req, limit, curr in channels:
        tag = "🔒 Zayavka" if is_req else "🌐 Oddiy"
        lim_str = f"{curr}/{limit}" if limit > 0 else f"{curr}/∞"
        markup.add(types.InlineKeyboardButton(f"❌ {title} [{tag} | {lim_str}]", callback_data=f"delch_{cid}"))
    markup.add(types.InlineKeyboardButton("➕ Yangi kanal / guruh qo'shish", callback_data="addch_start"))
    bot.send_message(message.chat.id, "📢 <b>Faol majburiy obuna kanallari:</b>\n(O‘chirish uchun ustiga bosing)", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("delch_"))
def del_channel_cb(call):
    cid = int(call.data.split("_")[1])
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM channels WHERE id=%s", (cid,))
        conn.commit()
        conn.close()
    bot.answer_callback_query(call.id, "✅ O'chirildi!")
    bot.delete_message(call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda call: call.data == "addch_start")
def add_channel_step1(call):
    text = (
        "➕ <b>Kanal yoki guruh qo‘shish:</b>\n\n"
        "1) Avval botni kanal/guruhga <b>Admin</b> qiling.\n"
        "2) Endi quyidagilardan birini yuboring:\n"
        "• Ommaviy kanal: <code>@username</code> yoki <code>https://t.me/username</code>\n"
        "• Maxfiy yoki Zayavkali kanal/guruh: <b>Kanal ID raqami</b> (masalan: <code>-1001234567890</code>)"
    )
    msg = bot.send_message(call.message.chat.id, text)
    bot.register_next_step_handler(msg, add_channel_step2)

def add_channel_step2(message):
    if not message.text:
        return
    raw = message.text.strip()
    if raw.startswith("https://t.me/") and not raw.startswith("https://t.me/+"):
        raw = "@" + raw.replace("https://t.me/", "").replace("/", "")

    try:
        chat = bot.get_chat(raw)
        chat_id = chat.id
        title = chat.title
        if chat.username:
            admin_draft[f"ch_{message.from_user.id}"] = {
                "chat_id": chat_id,
                "title": title,
                "link": f"https://t.me/{chat.username}",
                "is_req": 0
            }
            msg = bot.send_message(message.chat.id, f"✅ <b>{title}</b> topildi.\n\n🎯 <b>Nechta obunachi yig‘ilganda avtomatik uzilsin?</b>\n(Cheksiz bo‘lsa <code>0</code> yuboring):")
            bot.register_next_step_handler(msg, add_channel_step4_limit)
        else:
            admin_draft[f"ch_{message.from_user.id}"] = {"chat_id": chat_id, "title": title}
            msg = bot.send_message(message.chat.id, f"🔒 <b>{title}</b> maxfiy ekan.\nTaklif havolasini (Invite Link) yuboring (masalan: <code>https://t.me/+...</code>):")
            bot.register_next_step_handler(msg, add_channel_step3_link)
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Xatolik: Bot ushbu kanalda admin emas yoki ID noto‘g‘ri!\n({e})")

def add_channel_step3_link(message):
    if not message.text or not message.text.startswith("http"):
        bot.send_message(message.chat.id, "❌ To‘g‘ri havola yuboring!")
        return
    admin_draft[f"ch_{message.from_user.id}"]["link"] = message.text.strip()
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ Ha, Zayavkali", callback_data="chtype_1"),
        types.InlineKeyboardButton("🔓 Yo'q, Oddiy maxfiy", callback_data="chtype_0")
    )
    bot.send_message(message.chat.id, "Bu havola <b>Zayavkali (Join Request)</b> mi?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("chtype_"))
def add_channel_type_cb(call):
    is_req = int(call.data.split("_")[1])
    key = f"ch_{call.from_user.id}"
    if key not in admin_draft:
        return
    admin_draft[key]["is_req"] = is_req
    bot.delete_message(call.message.chat.id, call.message.message_id)
    msg = bot.send_message(call.message.chat.id, "🎯 <b>Nechta obunachi / zayavka yig‘ilganda avtomatik uzilsin?</b>\n(Masalan: <code>100</code>. Cheksiz bo‘lsa <code>0</code> yuboring):")
    bot.register_next_step_handler(msg, add_channel_step4_limit)

def add_channel_step4_limit(message):
    if not message.text or not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ Faqat son kiriting (masalan: 100 yoki 0)!")
        return
    limit = int(message.text)
    data = admin_draft.pop(f"ch_{message.from_user.id}", None)
    if not data:
        return
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO channels (chat_id, title, invite_link, is_request, target_limit, current_count) VALUES (%s, %s, %s, %s, %s, 0)",
                    (data["chat_id"], data["title"], data["link"], data["is_req"], limit))
        conn.commit()
        conn.close()
    lim_txt = f"{limit} ta obunachidan keyin o‘chadi" if limit > 0 else "Cheksiz"
    bot.send_message(message.chat.id, f"✅ <b>{data['title']}</b> majburiy obunaga qo‘shildi!\n🎯 Limit: <b>{lim_txt}</b>")

# --- 5. KINO TAGIDAGI REKLAMA MATNI ---
@bot.message_handler(func=lambda m: m.text == "📝 Kino tagi reklamasi" and is_admin(m.from_user.id))
def footer_ad_menu(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    active = get_setting("footer_active")
    text = get_setting("footer_text") or "<i>Hozircha matn kiritilmagan</i>"
    status = "✅ Yoqilgan" if active == "1" else "🔴 O'chirilgan"
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("✏️ Reklama matnini o'zgartirish", callback_data="edit_footer"),
        types.InlineKeyboardButton("🔄 Yoqish / O'chirish", callback_data="toggle_footer")
    )
    bot.send_message(message.chat.id, f"📝 <b>Kino ostida chiqadigan reklama matni:</b>\n\n<b>Holati:</b> {status}\n<b>Matn:</b>\n{text}", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "toggle_footer")
def toggle_footer_cb(call):
    curr = get_setting("footer_active")
    set_setting("footer_active", "0" if curr == "1" else "1")
    bot.answer_callback_query(call.id, "✅ Holat o'zgardi!")
    bot.delete_message(call.message.chat.id, call.message.message_id)
    footer_ad_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == "edit_footer")
def edit_footer_ask(call):
    msg = bot.send_message(call.message.chat.id, "✍️ Yangi reklama matnini yuboring:\nMasalan: <code>🔥 Eng yangi kinolar kanali: @kanal</code>")
    bot.register_next_step_handler(msg, edit_footer_save)

def edit_footer_save(message):
    if not message.text:
        return
    set_setting("footer_text", message.text)
    set_setting("footer_active", "1")
    bot.send_message(message.chat.id, "✅ Reklama matni saqlandi va yoqildi!")

# --- 6. ADMIN QO'SHISH ---
@bot.message_handler(func=lambda m: m.text == "👮‍♂️ Admin qo'shish" and is_admin(m.from_user.id))
def add_admin_ask(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    msg = bot.send_message(message.chat.id, "👮‍♂️ Yangi adminning <b>@username</b> ini yuboring:")
    bot.register_next_step_handler(msg, add_admin_do)

def add_admin_do(message):
    if not message.text:
        return
    uname = message.text.strip().lstrip("@")
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users WHERE LOWER(username)=LOWER(%s)", (uname,))
        user = cur.fetchone()
        if not user:
            conn.close()
            bot.send_message(message.chat.id, f"❌ @{uname} bazadan topilmadi. U avval botga /start bossin.")
            return
        cur.execute("INSERT INTO admins (user_id, username) VALUES (%s, %s) ON CONFLICT (user_id) DO NOTHING", (user[0], uname))
        conn.commit()
        conn.close()
    bot.send_message(message.chat.id, f"✅ <b>@{uname}</b> adminlar ro‘yxatiga qo‘shildi!")

# --- 7. RASSILKA ---
@bot.message_handler(func=lambda m: m.text == "📨 Rassilka (Xabar)" and is_admin(m.from_user.id))
def broadcast_ask(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    msg = bot.send_message(message.chat.id, "📨 Barcha foydalanuvchilarga yubormoqchi bo‘lgan xabaringizni yuboring:")
    bot.register_next_step_handler(msg, broadcast_do)

def broadcast_do(message):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users")
    users = cur.fetchall()
    conn.close()
    status_msg = bot.send_message(message.chat.id, f"⏳ Xabar {len(users)} ta foydalanuvchiga yuborilmoqda...")
    ok_cnt, err_cnt = 0, 0
    for (uid,) in users:
        try:
            bot.copy_message(uid, message.chat.id, message.message_id, reply_markup=message.reply_markup)
            ok_cnt += 1
            time.sleep(0.04)
        except Exception:
            err_cnt += 1
    bot.edit_message_text(f"✅ <b>Rassilka yakunlandi!</b>\n\n🟢 Yetib bordi: {ok_cnt}\n🔴 Bloklaganlar: {err_cnt}",
                          message.chat.id, status_msg.message_id)

# --- 8. MUKAMMAL STATISTIKA ---
@bot.message_handler(func=lambda m: m.text == "📊 Mukammal statistika" and is_admin(m.from_user.id))
def full_stats_cmd(message):
    if not check_bot_active(message.chat.id, message.from_user.id):
        return
    now = int(time.time())
    day_ago = now - 86400
    week_ago = now - 7 * 86400
    month_ago = now - 30 * 86400

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE joined_at >= %s", (day_ago,))
    today_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE joined_at >= %s", (week_ago,))
    week_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE joined_at >= %s", (month_ago,))
    month_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE notify=1")
    notify_on_users = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM users WHERE lang='uz'")
    uz_cnt = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE lang='ru'")
    ru_cnt = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE lang='en'")
    en_cnt = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM movies")
    total_movies = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(SUM(views), 0) FROM movies")
    total_views = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM view_logs WHERE viewed_at >= %s", (day_ago,))
    today_views = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM view_logs WHERE viewed_at >= %s", (week_ago,))
    week_views = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM reactions WHERE type='like'")
    total_likes = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM saved_movies")
    total_saved = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM comments WHERE approved=1")
    total_comments = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM movie_requests WHERE status='pending'")
    pending_reqs = cur.fetchone()[0]

    cur.execute("SELECT title, code, views FROM movies ORDER BY views DESC LIMIT 3")
    top3 = cur.fetchall()
    cur.execute("SELECT title, target_limit, current_count FROM channels")
    channels = cur.fetchall()
    conn.close()

    top_str = ""
    if top3:
        for idx, (t_title, t_code, t_views) in enumerate(top3, 1):
            top_str += f"   {idx}. {t_title} [<code>{t_code}</code>] — <b>{t_views}</b> marta\n"
    else:
        top_str = "   Hali kinolar ko‘rilmagan\n"

    ch_stats = ""
    if channels:
        ch_stats = "\n📢 <b>Majburiy obuna hisoblagichi:</b>\n"
        for title, lim, curr in channels:
            lim_txt = f"{curr} / {lim}" if lim > 0 else f"{curr} / ∞"
            ch_stats += f"   • {title}: <b>{lim_txt}</b>\n"

    report = (
        f"📊 <b>BOTNING UMUMIY MUKAMMAL STATISTIKASI</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Auditoriya o‘sishi:</b>\n"
        f"   • Jami foydalanuvchilar: <b>{total_users}</b> ta\n"
        f"   • Oxirgi 24 soatda: <b>+{today_users}</b> ta\n"
        f"   • Oxirgi 7 kunda: <b>+{week_users}</b> ta\n"
        f"   • Oxirgi 30 kunda: <b>+{month_users}</b> ta\n"
        f"   • Bildirishnoma yoqilganlar: <b>{notify_on_users}</b> ta\n"
        f"   • Tillar: 🇺🇿 {uz_cnt} | 🇷🇺 {ru_cnt} | 🇬🇧 {en_cnt}\n\n"
        f"🎬 <b>Kontent va Faollik:</b>\n"
        f"   • Bazadagi kinolar: <b>{total_movies}</b> ta\n"
        f"   • Bugungi ko‘rishlar: <b>{today_views}</b> marta\n"
        f"   • Haftalik ko‘rishlar: <b>{week_views}</b> marta\n"
        f"   • Jami ko‘rishlar: <b>{total_views}</b> marta\n"
        f"   • Layklar: 👍 <b>{total_likes}</b> | Saqlangan: 💾 <b>{total_saved}</b>\n"
        f"   • Izohlar: 💬 <b>{total_comments}</b> | Buyurtmalar: 📥 <b>{pending_reqs}</b>\n\n"
        f"🏆 <b>Eng ko‘p ko‘rilgan Top-3 kino:</b>\n"
        f"{top_str}"
        f"{ch_stats}"
    )
    bot.send_message(message.chat.id, report)

# ================= USER MENYU VA QIDIRUV =================
@bot.message_handler(func=lambda m: True)
def handle_all_messages(message):
    user_id = message.from_user.id
    text = message.text or ""
    lang = get_user_lang(user_id)
    t = TEXTS[lang]

    if not check_bot_active(message.chat.id, user_id):
        return

    if text == "🔙 User menyuga qaytish":
        bot.send_message(message.chat.id, t["welcome"], reply_markup=get_main_menu(user_id))
        return

    if not ensure_subscribed(message.chat.id, user_id):
        return

    if text == t["channel_btn"]:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(text=t["channel_btn"], url=MOVIES_CHANNEL_URL))
        bot.send_message(message.chat.id, "👇 Kanalga o‘tish uchun tugmani bosing:", reply_markup=markup)

    elif text == t["search"]:
        bot.send_message(message.chat.id, t["ask_code"])

    elif text == t["genres"]:
        markup = types.InlineKeyboardMarkup(row_width=2)
        for g in GENRES_LIST:
            markup.add(types.InlineKeyboardButton(f"🎭 {g}", callback_data=f"gpage_{g}_0"))
        bot.send_message(message.chat.id, "🎭 <b>Kerakli janrni tanlang:</b>", reply_markup=markup)

    elif text == t["top"]:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT code, title, views FROM movies ORDER BY views DESC LIMIT 10")
        top_movies = cur.fetchall()
        conn.close()
        if not top_movies:
            bot.send_message(message.chat.id, t["not_found"])
            return
        markup = types.InlineKeyboardMarkup(row_width=1)
        for code, title, views in top_movies:
            markup.add(types.InlineKeyboardButton(f"🔥 {title} (👁 {views}) [Kod: {code}]", callback_data=f"watch_{code}"))
        bot.send_message(message.chat.id, "🔥 <b>Eng ko‘p ko‘rilgan Top 10 kino:</b>", reply_markup=markup)

    elif text == t["random"]:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT code FROM movies ORDER BY RANDOM() LIMIT 1")
        rnd = cur.fetchone()
        conn.close()
        if rnd:
            send_movie_card(message.chat.id, user_id, rnd[0])
        else:
            bot.send_message(message.chat.id, t["not_found"])

    elif text == t["saved"]:
        conn = get_db()
        cur = conn.cursor()
        cur.execute('''SELECT m.code, m.title, m.year FROM saved_movies s
                       JOIN movies m ON s.movie_code = m.code WHERE s.user_id=%s''', (user_id,))
        saved = cur.fetchall()
        conn.close()
        if not saved:
            bot.send_message(message.chat.id, "💾 Saqlangan kinolar ro‘yxati bo‘sh.")
            return
        markup = types.InlineKeyboardMarkup(row_width=1)
        for code, title, year in saved:
            markup.add(types.InlineKeyboardButton(f"🎬 {title} ({year}) [Kod: {code}]", callback_data=f"watch_{code}"))
        bot.send_message(message.chat.id, "💾 <b>Siz saqlagan kinolar:</b>", reply_markup=markup)

    elif text == t["req_movie"]:
        msg = bot.send_message(message.chat.id, t["req_ask"])
        bot.register_next_step_handler(msg, save_movie_request)

    elif text in [t["notify_on"], t["notify_off"]]:
        with db_lock:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT notify FROM users WHERE user_id=%s", (user_id,))
            curr = cur.fetchone()[0]
            new_val = 0 if curr == 1 else 1
            cur.execute("UPDATE users SET notify=%s WHERE user_id=%s", (new_val, user_id))
            conn.commit()
            conn.close()
        bot.send_message(message.chat.id, "✅ Bildirishnoma holati o‘zgartirildi.", reply_markup=get_main_menu(user_id))

    elif text == t["lang_btn"]:
        markup = types.InlineKeyboardMarkup(row_width=3)
        markup.add(
            types.InlineKeyboardButton("🇺🇿 O'zbek", callback_data="setlang_uz"),
            types.InlineKeyboardButton("🇷🇺 Русский", callback_data="setlang_ru"),
            types.InlineKeyboardButton("🇬🇧 English", callback_data="setlang_en")
        )
        bot.send_message(message.chat.id, "🌐 Tilni tanlang:", reply_markup=markup)

    elif text == t["support"]:
        msg = bot.send_message(message.chat.id, t["support_ask"])
        bot.register_next_step_handler(msg, forward_to_admins)

    else:
        if text.isdigit():
            send_movie_card(message.chat.id, user_id, int(text))
        else:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT code, title, year FROM movies WHERE title ILIKE %s LIMIT 10", (f"%{text}%",))
            results = cur.fetchall()
            conn.close()
            if not results:
                bot.send_message(message.chat.id, t["not_found"])
            elif len(results) == 1:
                send_movie_card(message.chat.id, user_id, results[0][0])
            else:
                markup = types.InlineKeyboardMarkup(row_width=1)
                for code, title, year in results:
                    markup.add(types.InlineKeyboardButton(f"🎬 {title} ({year}) [Kod: {code}]", callback_data=f"watch_{code}"))
                bot.send_message(message.chat.id, "🔎 <b>Qidiruv natijalari:</b>", reply_markup=markup)

def save_movie_request(message):
    if not message.text:
        return
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    with db_lock:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO movie_requests (user_id, user_name, movie_name, status, created_at) VALUES (%s, %s, %s, 'pending', %s) RETURNING id",
                    (user_id, message.from_user.full_name, message.text, int(time.time())))
        rid = cur.fetchone()[0]
        cur.execute("SELECT user_id FROM admins")
        admins = cur.fetchall()
        conn.commit()
        conn.close()

    bot.send_message(message.chat.id, TEXTS[lang]["req_sent"])
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ Qo'shildi (Xabar berish)", callback_data=f"reqdone_{rid}_{user_id}"),
        types.InlineKeyboardButton("❌ Rad etish", callback_data=f"reqdel_{rid}")
    )
    for (adm_id,) in admins:
        if adm_id == SUPER_ADMIN_ID:
            continue
        try:
            bot.send_message(adm_id, f"🎬 <b>Yangi kino buyurtmasi!</b>\n👤 Kimdan: {message.from_user.full_name} (<code>{user_id}</code>)\n📝 Kino: <b>{message.text}</b>", reply_markup=markup)
        except Exception:
            pass

def forward_to_admins(message):
    user_id = message.from_user.id
    lang = get_user_lang(user_id)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM admins")
    admins = cur.fetchall()
    conn.close()
    for (adm_id,) in admins:
        if adm_id == SUPER_ADMIN_ID:
            continue
        try:
            bot.send_message(adm_id, f"📩 <b>Yangi murojaat!</b>\n👤 Kimdan: {message.from_user.full_name} (<code>{user_id}</code>)\n\n{message.text}")
        except Exception:
            pass
    bot.send_message(message.chat.id, TEXTS[lang]["support_sent"])

if __name__ == "__main__":
    threading.Thread(target=license_watcher, daemon=True).start()
    threading.Thread(target=run_web, daemon=True).start()
    print("Supabase + Render Kino Bot ishga tushdi...")
    bot.infinity_polling(allowed_updates=["message", "callback_query", "chat_join_request"])
