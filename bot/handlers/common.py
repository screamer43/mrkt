import os
import sqlite3
import uuid
import base64
from datetime import datetime

import httpx

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton,
    WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile,
    InlineQuery, InlineQueryResultArticle, InputTextMessageContent
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.enums import ParseMode

router = Router()

def style_btn(text: str, style: str = None, **kwargs):
    try:
        return InlineKeyboardButton(text=text, style=style, **kwargs)
    except TypeError:
        return InlineKeyboardButton(text=text, **kwargs)

DB_PATH = os.getenv("DB_PATH", "notcoin_demo.sqlite3")
SUPPORT = os.getenv("SUPPORT_USERNAME", "Gift_Manger")
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/notcoin")
SUCCESS_DEALS_URL = os.getenv("SUCCESS_DEALS_URL", "https://t.me/QxCoinB")
START_BALANCE = float(os.getenv("DEMO_START_BALANCE", "1000"))
GIF_WELCOME = os.getenv("GIF_WELCOME", "").strip()
GIF_CARD = os.getenv("GIF_CARD", "").strip()
GIF_WALLET = os.getenv("GIF_WALLET", "").strip()
YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID", "").strip()
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY", "").strip()
PUBLIC_URL = (os.getenv("PUBLIC_URL") or os.getenv("WEBAPP_URL") or "").rstrip("/")

LANGS = [
    ("🇷🇺 Русский", "ru"), ("🇬🇧 English", "en"), ("🇩🇪 Deutsch", "de"),
    ("🇪🇸 Español", "es"), ("🇫🇷 Français", "fr"), ("🇹🇷 Türkçe", "tr"),
    ("🇮🇹 Italiano", "it"), ("🇵🇱 Polski", "pl"), ("🇺🇦 Українська", "uk"),
    ("🇰🇷 한국어", "ko"), ("🇯🇵 日本語", "ja"), ("🇨🇳 中文", "zh"),
    ("🇧🇷 Português", "pt"), ("🇳🇱 Nederlands", "nl"), ("🇸🇦 العربية", "ar"),
]

T = {
"ru": {
"welcome_title": "Добро пожаловать 👋",
"welcome_body": (
    "<blockquote>🔒 <b>NotCoin P2P</b> — Мы специализированный сервис по обеспечению безопасности вне биржевых сделок.\n"
    "Удобный и быстрый вывод средств.</blockquote>\n\n"
    "• Комиссия сервиса: <b>1%</b>\n"
    "• Режим работы: <b>24/7</b>\n"
    "• Техническая поддержка: @{support}"
),
"choose_section": "👇 Выберите нужный раздел ниже:",
"open_market": "🖥 Открыть Маркетплейс",
"create_deal": "🛡 Создать сделку",
"my_balance": "💼 Мой баланс",
"channel": "📣 Канал",
"success_deals": "🔴 Успешные сделки",
"change_lang": "🇬🇧 Изменить язык",
"support": "🆘 Поддержка",
"back_menu": "🏠 Вернуться в меню",
"cancel": "❌ Отмена",
"choose_lang": "Выберите язык интерфейса:",
"saved": "Язык сохранён.",
"role_title": "Выберите вашу роль в сделке:",
"seller": "💼 Я Продавец",
"buyer": "🛒 Я Покупатель",
"product_title": "Выберите тип товара для сделки:",
"prod_gift": "🎁 NFT-Подарок / Подарок",
"prod_channel": "📣 Канал / чат",
"prod_stars": "⭐ Звезды",
"prod_username": "🏷 NFT-Юзернейм / Тег",
"prod_other": "📁 Другое",
"payment_title": "Создание сделки\n\n<b>{product}</b>\n\nВыберите метод получения оплаты:",
"pay_ton": "💎 На TON-кошелёк",
"pay_usdt": "💵 USDT (TON)",
"pay_card": "💳 Перевод на карту / СБП",
"pay_other_country": "🌍 Другие Страны",
"pay_stars": "⭐ Звезды",
"pay_my_req": "📋 Мои Реквизиты",
"amount_title": "Создание сделки\n\nВведите сумму ({unit}) в формате: <code>100.5</code>",
"unit_stars": "Звёзд", "unit_gram": "GRAM", "unit_ton": "TON", "unit_usdt": "USDT", "unit_rub": "RUB",
    "amount_title": "Создание сделки\n\nВведите сумму ({unit}) в формате: <code>100.5</code>",
"invalid_amount": "Введите положительное число, например 100.5",
"deal_created": (
    "✅ Сделка <b>#{id}</b> создана.\n\n"
    "Роль: {role}\nТип: {product}\nОплата: {payment}\nСумма: {price}\n"
    "Описание: {desc}\n\nСделка видна только в этом боте."
),
"need_desc": "Отправьте ссылку на NFT (начинается с https:// или t.me/nft) или кратко опишите условия сделки:",
"req_title": "📋 Управление реквизитами",
"req_ton": "💎 TON-кошелёк: {status}",
"req_card": "💳 Карта/телефон: {status}",
"req_not": "❌ Не добавлен",
"req_ok": "✅ {value}",
"req_hint": "Используйте кнопки ниже чтобы добавить/изменить реквизиты 👇",
"add_ton": "💎 Добавить/изменить TON-Кошелёк",
"add_card": "💳 Добавить карту / номер телефона",
"ask_ton": "💎 Добавьте ваш TON-кошелёк:\n\nПожалуйста, отправьте адрес вашего кошелька",
"ask_region": "Выберите регион вашей карты / телефона:\n\nПоддерживаются карты и номера России, Казахстана, Украины и Беларуси — и другие страны из списка.",
"ask_card": "💳 Добавьте вашу карту или номер телефона ({region}):\n\nПожалуйста, отправьте номер карты (16 цифр) или телефон (СБП/перевод)",
"saved_ton": "✅ TON-кошелёк сохранён.",
"saved_card": "✅ Реквизиты карты/телефона сохранены.",
"support_text": "🆘 Поддержка: @{support}\n\nНапишите оператору, если нужна помощь по сделке.",
"channel_text": "📣 Канал NotCoin\n{url}",
"market_hint": "Откройте маркетплейс кнопкой ниже 👇",
"bal_header": "<b>ВАШ БАЛАНС</b>",
"bal_user": "👤 Пользователь: {user}",
"bal_funds": "<b>Доступные средства:</b>",
"bal_withdraw_info": "<b>ℹ️ Информация о выводе средств:</b>",
"bal_ton_line": "💎 TON-кошелёк: {status}",
"bal_card_line": "💳 Карта / СБП: {status}",
"bal_info": "<b>ℹ️ Информация:</b>\n• Комиссия системы: <b>1%</b>\n• Вывод доступен на карту, номер или TON-кошелёк",
"bal_success_count": "🔐 Успешных сделок: <b>{n}</b>",
"btn_topup": "💳 Пополнить баланс",
"btn_withdraw": "💸 Вывести средства",
"btn_history": "📨 История операций",
"history_empty": "История операций пуста.",
"withdraw_title": "<b>ВЫВОД СРЕДСТВ</b>",
"withdraw_balances": "<b>Ваши балансы:</b>",
"withdraw_choose": "Выберите способ вывода:",
"wd_usdt": "💵 USDT (TON)",
"wd_card": "💳 На карту / по номеру",
"wd_ton": "💎 На TON-кошелёк",
"wd_stars": "⭐ На Stars",
"wd_error_title": "⚠️ Ошибка вывода",
"wd_error_zero": "💰 Текущий баланс: <b>{amount} {unit}</b>\n\nВывод средств с нулевым балансом невозможен.\nПожалуйста, пополните баланс и повторите попытку.",
"wd_ask_amount": "Введите сумму вывода в {unit} (например <code>100.5</code>):",
"wd_done": "✅ Заявка на вывод <b>{amount} {unit}</b> создана.\nСпособ: {method}\n\nРеального перевода нет.",
"supteam_ok": "BAM! Панель <b>Sup Team</b> успешно активирована!\n\n👤 Пользователь: {user} (ID: <code>{uid}</code>)\nСтатус: <b>Администратор / Проверенный воркер</b>\n💰 Начислено на баланс: <b>{credit:.2f} RUB</b>\n🔐 Итоговый баланс (RUB): <b>{rub:.2f} RUB</b>\nДоступ к кнопкам: <b>Полный (Лимиты сняты)</b>",
"set_deals_usage": "Использование: <code>/set_my_deals 682</code>",
"set_deals_ok": "✅ Счётчик успешных сделок установлен: <b>{n}</b>",
"need_team": "Команда доступна после активации панели (/supteam).",
},
"en": {
"welcome_title": "Welcome 👋",
"welcome_body": "<blockquote>🔒 <b>NotCoin P2P</b> — specialized escrow for off-exchange deals.\nFast withdrawals.</blockquote>\n\n• Fee: <b>1%</b>\n• Hours: <b>24/7</b>\n• Support: @{support}",
"choose_section": "👇 Choose a section:",
"open_market": "🖥 Open Marketplace",
"create_deal": "🛡 Create deal",
"my_balance": "💼 My balance",
"channel": "📣 Channel",
"success_deals": "🔴 Successful deals",
"change_lang": "🇬🇧 Change language",
"support": "🆘 Support",
"back_menu": "🏠 Back to menu",
"cancel": "❌ Cancel",
"choose_lang": "Choose language:",
"saved": "Language saved.",
"role_title": "Choose your role:",
"seller": "💼 I am Seller",
"buyer": "🛒 I am Buyer",
"product_title": "Choose product type:",
"prod_gift": "🎁 NFT Gift",
"prod_channel": "📣 Channel / chat",
"prod_stars": "⭐ Stars",
"prod_username": "🏷 NFT Username / Tag",
"prod_other": "📁 Other",
"payment_title": "Create deal\n\n<b>{product}</b>\n\nChoose payment method:",
"pay_ton": "💎 TON wallet",
"pay_usdt": "💵 USDT (TON)",
"pay_card": "💳 Card / SBP",
"pay_other_country": "🌍 Other countries",
"pay_stars": "⭐ Stars",
"pay_my_req": "📋 My payment details",
"amount_title": "Enter amount ({unit}): <code>100.5</code>",
"unit_stars": "Stars", "unit_gram": "GRAM", "unit_ton": "TON", "unit_usdt": "USDT", "unit_rub": "RUB",
"invalid_amount": "Enter a positive number",
"deal_created": "✅ Deal <b>#{id}</b> created.\nRole: {role}\nType: {product}\nPayment: {payment}\nAmount: {price}\nDesc: {desc}",
"need_desc": "Send NFT link (https:// or t.me/nft) or short description:",
"req_title": "📋 Payment details",
"req_ton": "💎 TON wallet: {status}",
"req_card": "💳 Card/phone: {status}",
"req_not": "❌ Not set",
"req_ok": "✅ {value}",
"req_hint": "Use buttons below 👇",
"add_ton": "💎 Add/edit TON wallet",
"add_card": "💳 Add card / phone",
"ask_ton": "Send TON wallet address:",
"ask_region": "Choose card/phone region:",
"ask_card": "Send card or phone for {region}:",
"saved_ton": "✅ TON wallet saved.",
"saved_card": "✅ Card/phone saved.",
"support_text": "🆘 Support: @{support}",
"channel_text": "📣 NotCoin channel\n{url}",
"market_hint": "Open marketplace below 👇",
"bal_header": "<b>YOUR BALANCE</b>",
"bal_user": "👤 User: {user}",
"bal_funds": "<b>Available:</b>",
"bal_withdraw_info": "<b>ℹ️ Withdrawal info:</b>",
"bal_ton_line": "💎 TON wallet: {status}",
"bal_card_line": "💳 Card / SBP: {status}",
"bal_info": "<b>ℹ️ Info:</b>\n• Fee: <b>1%</b>\n• Withdraw to card, phone or TON",
"bal_success_count": "🔐 Successful deals: <b>{n}</b>",
"btn_topup": "💳 Top up",
"btn_withdraw": "💸 Withdraw",
"btn_history": "📨 History",
"history_empty": "History is empty.",
"withdraw_title": "<b>WITHDRAW</b>",
"withdraw_balances": "<b>Your balances:</b>",
"withdraw_choose": "Choose method:",
"wd_usdt": "💵 USDT (TON)",
"wd_card": "💳 Card / phone",
"wd_ton": "💎 TON wallet",
"wd_stars": "⭐ Stars",
"wd_error_title": "⚠️ Withdrawal error",
"wd_error_zero": "💰 Balance: <b>{amount} {unit}</b>\n\nCannot withdraw zero balance.",
"wd_ask_amount": "Enter amount in {unit}:",
"wd_done": "✅ Withdraw request <b>{amount} {unit}</b>.\nMethod: {method}",
"supteam_ok": "BAM! <b>Sup Team</b> panel activated!\n\n👤 User: {user} (ID: <code>{uid}</code>)\nStatus: <b>Admin / Verified worker</b>\n💰 Credited: <b>{credit:.2f} RUB</b>\n🔐 RUB balance: <b>{rub:.2f} RUB</b>\nAccess: <b>Full</b>",
"set_deals_usage": "Usage: <code>/set_my_deals 682</code>",
"set_deals_ok": "✅ Successful deals counter: <b>{n}</b>",
"need_team": "Available after /supteam.",
},
}

def tr(lang, key, **kwargs):
    if lang not in T:
        lang = "en"
    d = T[lang]
    s = d.get(key) or T["en"].get(key, key)
    try:
        return s.format(**kwargs)
    except Exception:
        return s

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

async def init_db():
    con = db()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            lang TEXT NOT NULL DEFAULT 'ru',
            balance REAL NOT NULL DEFAULT 1000,
            balance_rub REAL NOT NULL DEFAULT 0,
            balance_ton REAL NOT NULL DEFAULT 0,
            balance_stars REAL NOT NULL DEFAULT 0,
            balance_usdt REAL NOT NULL DEFAULT 0,
            ton_wallet TEXT,
            card_region TEXT,
            card_value TEXT,
            is_team INTEGER NOT NULL DEFAULT 0,
            success_deals INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS operations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, kind TEXT, description TEXT, amount REAL, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS deals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, role TEXT, product TEXT, payment TEXT,
            description TEXT, price REAL, status TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS gifts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, product_id TEXT, name TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            provider TEXT,
            provider_payment_id TEXT UNIQUE,
            amount REAL,
            currency TEXT,
            status TEXT,
            created_at TEXT,
            paid_at TEXT
        );
        """
    )
    cols = {r[1] for r in con.execute("PRAGMA table_info(users)").fetchall()}
    for col, typ, default in [
        ("balance_rub", "REAL", "0"), ("balance_ton", "REAL", "0"),
        ("balance_stars", "REAL", "0"), ("balance_usdt", "REAL", "0"),
        ("ton_wallet", "TEXT", "NULL"), ("card_region", "TEXT", "NULL"),
        ("card_value", "TEXT", "NULL"), ("is_team", "INTEGER", "0"),
        ("success_deals", "INTEGER", "0"),
    ]:
        if col not in cols:
            con.execute(f"ALTER TABLE users ADD COLUMN {col} {typ} DEFAULT {default}")
    con.commit()
    con.close()

def get_user(uid):
    con = db()
    row = con.execute("SELECT * FROM users WHERE user_id=?", (uid,)).fetchone()
    con.close()
    return row

def ensure_user(uid):
    con = db()
    cur = con.execute(
        "INSERT OR IGNORE INTO users(user_id, lang, balance) VALUES(?,?,?)",
        (uid, "ru", START_BALANCE),
    )
    created = cur.rowcount == 1
    con.commit()
    con.close()
    return created

def set_lang(uid, lang):
    con = db()
    con.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, uid))
    con.commit()
    con.close()

def lang_of(uid):
    row = get_user(uid)
    return row["lang"] if row else "ru"

def user_label(user) -> str:
    if not user:
        return "—"
    if user.username:
        return f"@{user.username}"
    name = " ".join(x for x in [user.first_name, user.last_name] if x)
    return name or str(user.id)

def main_kb(lang, app_url: str = ""):
    rows = []
    if app_url.startswith("https://"):
        rows.append([KeyboardButton(text=tr(lang, "open_market"), web_app=WebAppInfo(url=app_url))])
    else:
        rows.append([KeyboardButton(text=tr(lang, "open_market"))])
    rows += [
        [KeyboardButton(text=tr(lang, "create_deal")), KeyboardButton(text=tr(lang, "my_balance"))],
        [KeyboardButton(text=tr(lang, "channel")), KeyboardButton(text=tr(lang, "success_deals"))],
        [KeyboardButton(text=tr(lang, "change_lang")), KeyboardButton(text=tr(lang, "support"))],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def back_kb(lang):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(lang, "back_menu"))]],
        resize_keyboard=True,
    )

def lang_kb():
    b = InlineKeyboardBuilder()
    for label, code in LANGS:
        b.button(text=label, callback_data=f"lang_{code}")
    b.adjust(2)
    return b.as_markup()

REGIONS = [
    ("🇷🇺 РФ", "РФ"), ("🇰🇿 Казахстан", "Казахстан"),
    ("🇺🇦 Украина", "Украина"), ("🇧🇾 Беларусь", "Беларусь"),
    ("🇬🇪 Грузия", "Грузия"), ("🇲🇩 Молдова", "Молдова"),
    ("🇹🇯 Таджикистан", "Таджикистан"), ("🇹🇲 Туркменистан", "Туркменистан"),
    ("🇩🇪 Германия", "Германия"), ("🇫🇷 Франция", "Франция"),
    ("🇮🇹 Италия", "Италия"), ("🇪🇸 Испания", "Испания"),
    ("🇳🇱 Нидерланды", "Нидерланды"), ("🇧🇪 Бельгия", "Бельгия"),
    ("🇦🇹 Австрия", "Австрия"), ("🇵🇹 Португалия", "Португалия"),
    ("🇫🇮 Финляндия", "Финляндия"), ("🇮🇪 Ирландия", "Ирландия"),
    ("🇬🇷 Греция", "Греция"), ("🇸🇰 Словакия", "Словакия"),
    ("🇸🇮 Словения", "Словения"), ("🇪🇪 Эстония", "Эстония"),
    ("🇱🇻 Латвия", "Латвия"), ("🇱🇹 Литва", "Литва"),
    ("🇨🇾 Кипр", "Кипр"), ("🇲🇹 Мальта", "Мальта"),
    ("🇱🇺 Люксембург", "Люксембург"), ("🇺🇸 США", "США"),
]

class Deal(StatesGroup):
    role = State()
    product = State()
    payment = State()
    description = State()
    amount = State()

class Requisites(StatesGroup):
    ton = State()
    card_region = State()
    card_value = State()

class Withdraw(StatesGroup):
    method = State()
    amount = State()

class Topup(StatesGroup):
    amount = State()

async def send_media(message: Message, key: str, caption: str = None, reply_markup=None, parse_mode=ParseMode.HTML):
    path = {"welcome": GIF_WELCOME, "card": GIF_CARD, "wallet": GIF_WALLET}.get(key, "")
    if not path:
        if caption:
            await message.answer(caption, reply_markup=reply_markup, parse_mode=parse_mode)
        return
    try:
        file = FSInputFile(path) if os.path.isfile(path) else path
        await message.answer_animation(file, caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception:
        if caption:
            await message.answer(caption, reply_markup=reply_markup, parse_mode=parse_mode)

async def show_home(message: Message, uid: int, *, with_media: bool = False):
    lang = lang_of(uid)
    app_url = os.getenv("WEBAPP_URL", "").strip()
    text = (
        f"<b>{tr(lang, 'welcome_title')}</b>\n\n"
        f"{tr(lang, 'welcome_body', support=SUPPORT)}\n\n"
        f"{tr(lang, 'choose_section')}"
    )
    if with_media and GIF_WELCOME:
        await send_media(message, "welcome", text, main_kb(lang, app_url))
    else:
        await message.answer(text, reply_markup=main_kb(lang, app_url), parse_mode=ParseMode.HTML)

@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    is_new = ensure_user(message.from_user.id)
    if is_new:
        await message.answer(tr("ru", "choose_lang"), reply_markup=lang_kb())
        return
    await show_home(message, message.from_user.id, with_media=True)

@router.message(Command("cancel"))
@router.message(F.text.func(lambda t: t and ("Вернуться в меню" in t or "Back to menu" in t or (t or "").startswith("🏠"))))
async def back_home(message: Message, state: FSMContext):
    await state.clear()
    ensure_user(message.from_user.id)
    await show_home(message, message.from_user.id)

@router.callback_query(F.data.startswith("lang_"))
async def language_set(call: CallbackQuery, state: FSMContext):
    await state.clear()
    lang = call.data[5:]
    if lang not in [x[1] for x in LANGS]:
        lang = "en"
    ensure_user(call.from_user.id)
    set_lang(call.from_user.id, lang)
    try:
        await call.message.edit_text(tr(lang, "saved"))
    except Exception:
        await call.message.answer(tr(lang, "saved"))
    await show_home(call.message, call.from_user.id, with_media=True)
    await call.answer()

@router.message(F.text.func(lambda t: t and ("Изменить язык" in t or "Change language" in t)))
async def language_msg(message: Message):
    ensure_user(message.from_user.id)
    await message.answer(tr(lang_of(message.from_user.id), "choose_lang"), reply_markup=lang_kb())

@router.message(Command("supteam"))
async def cmd_supteam(message: Message):
    uid = message.from_user.id
    ensure_user(uid)
    credit = 50000.0
    con = db()
    con.execute(
        "UPDATE users SET is_team=1, balance_rub=balance_rub+? WHERE user_id=?",
        (credit, uid),
    )
    con.execute(
        "INSERT INTO operations(user_id,kind,description,amount,created_at) VALUES(?,?,?,?,?)",
        (uid, "TEAM_CREDIT", "Sup Team activation", credit, datetime.utcnow().isoformat(timespec="seconds")),
    )
    row = con.execute("SELECT balance_rub FROM users WHERE user_id=?", (uid,)).fetchone()
    con.commit()
    con.close()
    lang = lang_of(uid)
    await message.answer(
        tr(lang, "supteam_ok", user=user_label(message.from_user), uid=uid, credit=credit, rub=float(row["balance_rub"])),
        parse_mode=ParseMode.HTML,
        reply_markup=main_kb(lang, os.getenv("WEBAPP_URL", "").strip()),
    )

# ── НОВАЯ КОМАНДА /sup ─────────────────────────────────────────────────────
@router.message(Command("sup"))
async def cmd_sup(message: Message):
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Использование: <code>/sup 500</code>", parse_mode=ParseMode.HTML)
        return
    
    amount = int(parts[1])
    uid = message.from_user.id
    ensure_user(uid)
    
    con = db()
    con.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (amount, uid))
    con.execute(
        "INSERT INTO operations(user_id,kind,description,amount,created_at) VALUES(?,?,?,?,?)",
        (uid, "CREDIT", f"Секретное пополнение: {amount} GRAM", amount, datetime.utcnow().isoformat(timespec="seconds")),
    )
    con.commit()
    con.close()
    
    await message.answer(f"✅ Начислено <b>{amount} GRAM</b> на баланс.", parse_mode=ParseMode.HTML)
# ──────────────────────────────────────────────────────────────────────────

@router.message(Command("set_my_deals"))
async def cmd_set_deals(message: Message):
    uid = message.from_user.id
    ensure_user(uid)
    lang = lang_of(uid)
    row = get_user(uid)
    if not row or not row["is_team"]:
        await message.answer(tr(lang, "need_team"))
        return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer(tr(lang, "set_deals_usage"), parse_mode=ParseMode.HTML)
        return
    n = int(parts[1])
    con = db()
    con.execute("UPDATE users SET success_deals=? WHERE user_id=?", (n, uid))
    con.commit()
    con.close()
    await message.answer(tr(lang, "set_deals_ok", n=n), parse_mode=ParseMode.HTML)

@router.message(F.text.func(lambda t: t and ("Маркетплейс" in t or "Marketplace" in t)))
async def market_btn(message: Message):
    lang = lang_of(message.from_user.id)
    app_url = os.getenv("WEBAPP_URL", "").strip()
    if app_url.startswith("https://"):
        kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text=tr(lang, "open_market"), web_app=WebAppInfo(url=app_url))],
                [KeyboardButton(text=tr(lang, "back_menu"))],
            ],
            resize_keyboard=True,
        )
        await message.answer(tr(lang, "market_hint"), reply_markup=kb)
    else:
        await message.answer("WEBAPP_URL не настроен (нужен HTTPS).", reply_markup=back_kb(lang))

def balance_text(lang, user, row) -> str:
    ton_st = tr(lang, "req_ok", value=row["ton_wallet"]) if row["ton_wallet"] else "❌ TON-кошелёк не добавлен"
    if row["card_value"]:
        card_st = tr(lang, "req_ok", value=f"{row['card_region'] or ''} {row['card_value']}".strip())
    else:
        card_st = "❌ Реквизиты не добавлены"
    return (
        f"{tr(lang, 'bal_header')}\n\n"
        f"{tr(lang, 'bal_user', user=user_label(user))}\n\n"
        f"{tr(lang, 'bal_funds')}\n"
        f"💵 {float(row['balance_rub'] or 0):.2f} RUB\n"
        f"💎 {float(row['balance_ton'] or 0):.2f} TON\n"
        f"⭐ {float(row['balance_stars'] or 0):.2f} Stars\n"
        f"◆ {float(row['balance'] or 0):.2f} GRAM\n"
        f"💠 {float(row['balance_usdt'] or 0):.2f} USDT\n\n"
        f"{tr(lang, 'bal_withdraw_info')}\n"
        f"{tr(lang, 'bal_ton_line', status=ton_st)}\n"
        f"{tr(lang, 'bal_card_line', status=card_st)}\n\n"
        f"{tr(lang, 'bal_info')}\n\n"
        f"{tr(lang, 'bal_success_count', n=int(row['success_deals'] or 0))}"
    )

@router.message(F.text.func(lambda t: t and ("баланс" in t.lower() or "balance" in t.lower()) and "Вывест" not in (t or "")))
async def balance_msg(message: Message, state: FSMContext):
    await state.clear()
    uid = message.from_user.id
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "btn_topup"))],
            [KeyboardButton(text=tr(lang, "btn_withdraw"))],
            [KeyboardButton(text=tr(lang, "btn_history"))],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    text = balance_text(lang, message.from_user, row)
    if GIF_WALLET:
        await send_media(message, "wallet", text, kb)
    else:
        await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)

@router.message(F.text.func(lambda t: t and ("История операций" in t or "History" in t or (t or "").startswith("📨"))))
async def history_msg(message: Message):
    uid = message.from_user.id
    lang = lang_of(uid)
    con = db()
    rows = con.execute(
        "SELECT kind,description,amount,created_at FROM operations WHERE user_id=? ORDER BY id DESC LIMIT 30",
        (uid,),
    ).fetchall()
    con.close()
    if not rows:
        await message.answer(tr(lang, "history_empty"), reply_markup=back_kb(lang))
        return
    lines = []
    for r in rows:
        sign = "+" if r["amount"] > 0 else ""
        lines.append(f"• {r['kind']}: {r['description']} ({sign}{r['amount']:.2f})")
    await message.answer("\n".join(lines), reply_markup=back_kb(lang))

@router.message(F.text.func(lambda t: t and ("Вывести" in t or "Withdraw" in t or (t or "").startswith("💸"))))
async def withdraw_start(message: Message, state: FSMContext):
    uid = message.from_user.id
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    await state.set_state(Withdraw.method)
    text = (
        f"{tr(lang, 'withdraw_title')}\n\n"
        f"{tr(lang, 'withdraw_balances')}\n"
        f"💵 {float(row['balance_rub'] or 0):.2f} RUB\n"
        f"💎 {float(row['balance_ton'] or 0):.2f} TON\n"
        f"⭐ {float(row['balance_stars'] or 0):.2f} Stars\n"
        f"◆ {float(row['balance'] or 0):.2f} GRAM\n"
        f"💠 {float(row['balance_usdt'] or 0):.2f} USDT\n\n"
        f"{tr(lang, 'withdraw_choose')}"
    )
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "wd_usdt"))],
            [KeyboardButton(text=tr(lang, "wd_card"))],
            [KeyboardButton(text=tr(lang, "wd_ton"))],
            [KeyboardButton(text=tr(lang, "wd_stars"))],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)

def _balance_for_method(row, method: str) -> tuple[float, str, str]:
    m = method.lower()
    if "usdt" in m:
        return float(row["balance_usdt"] or 0), "USDT", "balance_usdt"
    if "stars" in m or "⭐" in method:
        return float(row["balance_stars"] or 0), "Stars", "balance_stars"
    if "ton" in m and "usdt" not in m:
        return float(row["balance_ton"] or 0), "TON", "balance_ton"
    if "карт" in m or "card" in m or "номер" in m or "сбп" in m:
        return float(row["balance_rub"] or 0), "RUB", "balance_rub"
    return float(row["balance"] or 0), "GRAM", "balance"

@router.message(Withdraw.method)
async def withdraw_method(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    t = message.text or ""
    if t.startswith("🏠") or "меню" in t.lower():
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    row = get_user(message.from_user.id)
    amount, unit, col = _balance_for_method(row, t)
    if amount <= 0:
        await state.clear()
        await message.answer(
            f"<b>{tr(lang, 'wd_error_title')}</b>\n\n"
            + tr(lang, "wd_error_zero", amount=f"{amount:.2f}", unit=unit),
            parse_mode=ParseMode.HTML,
            reply_markup=back_kb(lang),
        )
        return
    await state.update_data(wd_method=t, wd_unit=unit, wd_col=col)
    await state.set_state(Withdraw.amount)
    await message.answer(
        tr(lang, "wd_ask_amount", unit=unit),
        parse_mode=ParseMode.HTML,
        reply_markup=back_kb(lang),
    )

@router.message(Withdraw.amount)
async def withdraw_amount(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    try:
        amount = float((message.text or "").replace(",", ".").strip())
    except ValueError:
        amount = 0
    if amount <= 0:
        await message.answer(tr(lang, "invalid_amount"))
        return
    data = await state.get_data()
    uid = message.from_user.id
    row = get_user(uid)
    col = data.get("wd_col", "balance")
    bal = float(row[col] or 0)
    unit = data.get("wd_unit", "GRAM")
    if amount > bal:
        await message.answer(
            f"<b>{tr(lang, 'wd_error_title')}</b>\n\n"
            + tr(lang, "wd_error_zero", amount=f"{bal:.2f}", unit=unit),
            parse_mode=ParseMode.HTML,
            reply_markup=back_kb(lang),
        )
        await state.clear()
        return
    con = db()
    con.execute(f"UPDATE users SET {col}={col}-? WHERE user_id=?", (amount, uid))
    con.execute(
        "INSERT INTO operations(user_id,kind,description,amount,created_at) VALUES(?,?,?,?,?)",
        (uid, "WITHDRAW", data.get("wd_method", "withdraw"), -amount, datetime.utcnow().isoformat(timespec="seconds")),
    )
    con.commit()
    con.close()
    await state.clear()
    await message.answer(
        tr(lang, "wd_done", amount=f"{amount:g}", unit=unit, method=data.get("wd_method", "—")),
        parse_mode=ParseMode.HTML,
        reply_markup=main_kb(lang, os.getenv("WEBAPP_URL", "").strip()),
    )

@router.message(F.text.func(lambda t: t and ("Пополнить" in t or "Top up" in t)))
async def topup_start(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    await state.set_state(Topup.amount)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="500 ₽"), KeyboardButton(text="1000 ₽")],
            [KeyboardButton(text="3000 ₽"), KeyboardButton(text="5000 ₽")],
            [KeyboardButton(text="10000 ₽")],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    await message.answer(
        f"{tr(lang, 'topup_title')}\n\n{tr(lang, 'topup_choose')}" if "topup_title" in T[lang] else "Выберите сумму:",
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )

@router.message(Topup.amount)
async def topup_amount(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    text = (message.text or "").strip()
    if text.startswith("🏠") or "меню" in text.lower() or "menu" in text.lower():
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    raw = text.replace("₽", "").replace("RUB", "").replace(" ", "").replace(",", ".")
    try:
        amount = float(raw)
    except ValueError:
        amount = 0
    if amount < 10 or amount > 500000:
        await message.answer("Введите сумму от 10 до 500000 (или выберите кнопку ниже).")
        return
    await state.clear()
    
    # Пока просто начисляем GRAM в тестовом режиме
    uid = message.from_user.id
    con = db()
    now = datetime.utcnow().isoformat(timespec="seconds")
    con.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (amount, uid))
    con.execute(
        "INSERT INTO operations(user_id, kind, description, amount, created_at) VALUES(?,?,?,?,?)",
        (uid, "TOPUP", f"Пополнение на {amount} RUB (Тест)", amount, now),
    )
    con.commit()
    con.close()
    await message.answer(f"✅ Баланс пополнен на {amount} GRAM (тест).", reply_markup=back_kb(lang))

@router.message(F.text.func(lambda t: t and ((t or "").startswith("📣") or "Канал" in t or "Channel" in t)))
async def channel_msg(message: Message):
    lang = lang_of(message.from_user.id)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[style_btn("🟢 Открыть канал", url=CHANNEL_URL, style="primary")]]
    )
    await message.answer(tr(lang, "channel_text", url=CHANNEL_URL), reply_markup=kb)

@router.message(F.text.func(lambda t: t and ("Поддержка" in t or "Support" in t or (t or "").startswith("🆘"))))
async def support_msg(message: Message):
    lang = lang_of(message.from_user.id)
    await message.answer(tr(lang, "support_text", support=SUPPORT), reply_markup=back_kb(lang))

@router.message(F.text.func(lambda t: t and ("Успешные" in t or "Successful" in t)))
async def success_msg(message: Message):
    lang = lang_of(message.from_user.id)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[style_btn("Открыть канал сделок", url=SUCCESS_DEALS_URL, style="danger")]]
    )
    await message.answer(
        f"🔴 Успешные сделки\n{SUCCESS_DEALS_URL}",
        reply_markup=kb,
    )

@router.message(F.text.func(lambda t: t and ("Создать сделку" in t or "Create deal" in t or (t or "").startswith("🛡"))))
async def deal_start(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    await state.clear()
    await state.set_state(Deal.role)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "seller"))],
            [KeyboardButton(text=tr(lang, "buyer"))],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    await message.answer(tr(lang, "role_title"), reply_markup=kb)

@router.message(Deal.role)
async def deal_role(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    text = (message.text or "").lower()
    if "продав" in text or "seller" in text:
        role = "Продавец"
    elif "покупат" in text or "buyer" in text:
        role = "Покупатель"
    else:
        await message.answer(tr(lang, "role_title"))
        return
    await state.update_data(role=role)
    await state.set_state(Deal.product)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "prod_gift"))],
            [KeyboardButton(text=tr(lang, "prod_channel"))],
            [KeyboardButton(text=tr(lang, "prod_stars"))],
            [KeyboardButton(text=tr(lang, "prod_username"))],
            [KeyboardButton(text=tr(lang, "prod_other"))],
            [KeyboardButton(text=tr(lang, "cancel"))],
        ],
        resize_keyboard=True,
    )
    await message.answer(tr(lang, "product_title"), reply_markup=kb)

@router.message(Deal.product)
async def deal_product(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    t = message.text or ""
    if t.startswith("❌") or "Отмена" in t or "Cancel" in t:
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    mapping = [
        ("prod_gift", ["подарок", "gift", "nft-п"]),
        ("prod_channel", ["канал", "channel", "чат"]),
        ("prod_stars", ["звезд", "stars", "⭐"]),
        ("prod_username", ["юзер", "username", "тег", "tag"]),
        ("prod_other", ["другое", "other", "📁"]),
    ]
    product = None
    low = t.lower()
    for key, needles in mapping:
        if any(n in low for n in needles) or tr(lang, key) == t:
            product = tr(lang, key)
            break
    if not product:
        product = t.strip()[:80] or tr(lang, "prod_other")
    await state.update_data(product=product)
    await state.set_state(Deal.payment)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "pay_ton"))],
            [KeyboardButton(text=tr(lang, "pay_usdt"))],
            [KeyboardButton(text=tr(lang, "pay_card"))],
            [KeyboardButton(text=tr(lang, "pay_other_country"))],
            [KeyboardButton(text=tr(lang, "pay_stars"))],
            [KeyboardButton(text=tr(lang, "pay_my_req"))],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    await message.answer(tr(lang, "payment_title", product=product), reply_markup=kb, parse_mode=ParseMode.HTML)

@router.message(Deal.payment)
async def deal_payment(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    t = message.text or ""
    if "меню" in t.lower() or t.startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    if "реквизит" in t.lower() or "payment details" in t.lower() or "📋" in t:
        await state.clear()
        await show_requisites(message)
        return
    payment = t.strip()[:80]
    await state.update_data(payment=payment)
    unit = tr(lang, "unit_gram")
    low = t.lower()
    if "звезд" in low or "stars" in low or "⭐" in t:
        unit = tr(lang, "unit_stars")
    elif "usdt" in low:
        unit = tr(lang, "unit_usdt")
    elif "ton" in low and "usdt" not in low:
        unit = tr(lang, "unit_ton")
    elif "карт" in low or "сбп" in low:
        unit = tr(lang, "unit_rub")
    await state.update_data(unit=unit)
    await state.set_state(Deal.description)
    await message.answer(tr(lang, "need_desc"), reply_markup=back_kb(lang))

@router.message(Deal.description)
async def deal_description(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    desc = (message.text or "").strip()
    
    # ПРОВЕРКА: должна быть ссылка
    if not (desc.startswith("http://") or desc.startswith("https://") or "t.me/nft" in desc):
        await message.answer("❌ Пожалуйста, отправьте ссылку на NFT (начинается с https:// или t.me/nft) или опишите товар.")
        return
        
    if len(desc) > 500:
        await message.answer("Описание: до 500 символов.")
        return
        
    await state.update_data(description=desc)
    await state.set_state(Deal.amount)
    data = await state.get_data()
    await message.answer(
        tr(lang, "amount_title", unit=data.get("unit", "GRAM")),
        reply_markup=back_kb(lang),
        parse_mode=ParseMode.HTML,
    )

@router.message(Deal.amount)
async def deal_amount(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    try:
        price = float((message.text or "").replace(",", ".").strip())
    except ValueError:
        price = 0
    if price <= 0 or price > 1_000_000_000:
        await message.answer(tr(lang, "invalid_amount"))
        return
    data = await state.get_data()
    uid = message.from_user.id
    con = db()
    cur = con.execute(
        "INSERT INTO deals(user_id,role,product,payment,description,price,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (
            uid, data.get("role", "—"), data.get("product", "—"), data.get("payment", "—"),
            data.get("description", "—"), price, "Создана",
            datetime.utcnow().isoformat(timespec="seconds"),
        ),
    )
    did = cur.lastrowid
    con.commit()
    con.close()
    await state.clear()
    await message.answer(
        tr(
            lang, "deal_created", id=did, role=data.get("role"), product=data.get("product"),
            payment=data.get("payment"), price=f"{price:g}", desc=data.get("description"),
        ),
        parse_mode=ParseMode.HTML,
        reply_markup=main_kb(lang, os.getenv("WEBAPP_URL", "").strip()),
    )

async def show_requisites(message: Message):
    uid = message.from_user.id
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    ton = row["ton_wallet"] if row and row["ton_wallet"] else None
    card = row["card_value"] if row and row["card_value"] else None
    region = row["card_region"] if row and row["card_region"] else ""
    ton_status = tr(lang, "req_ok", value=ton) if ton else tr(lang, "req_not")
    card_status = tr(lang, "req_ok", value=f"{region} · {card}") if card else tr(lang, "req_not")
    text = (
        f"<b>{tr(lang, 'req_title')}</b>\n\n"
        f"{tr(lang, 'req_ton', status=ton_status)}\n"
        f"{tr(lang, 'req_card', status=card_status)}\n\n"
        f"{tr(lang, 'req_hint')}"
    )
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "add_ton"))],
            [KeyboardButton(text=tr(lang, "add_card"))],
            [KeyboardButton(text=tr(lang, "back_menu"))],
        ],
        resize_keyboard=True,
    )
    if GIF_CARD:
        await send_media(message, "card", text, kb)
    else:
        await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb)

@router.message(F.text.func(lambda t: t and ("TON-Кошел" in t or "TON-кошел" in t or "TON wallet" in t)))
async def req_ton_start(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    await state.set_state(Requisites.ton)
    await message.answer(tr(lang, "ask_ton"), reply_markup=back_kb(lang))

@router.message(Requisites.ton)
async def req_ton_save(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    val = (message.text or "").strip()
    if len(val) < 10 or len(val) > 120:
        await message.answer("Отправьте корректный адрес TON-кошелька.")
        return
    con = db()
    con.execute("UPDATE users SET ton_wallet=? WHERE user_id=?", (val, message.from_user.id))
    con.commit()
    con.close()
    await state.clear()
    await message.answer(tr(lang, "saved_ton"))
    await show_requisites(message)

@router.message(F.text.func(lambda t: t and ("карту" in t.lower() or "номер телефона" in t.lower() or "add card" in t.lower())))
async def req_card_start(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    await state.set_state(Requisites.card_region)
    rows, pair = [], []
    for label, _code in REGIONS:
        pair.append(KeyboardButton(text=label))
        if len(pair) == 2:
            rows.append(pair)
            pair = []
    if pair:
        rows.append(pair)
    rows.append([KeyboardButton(text=tr(lang, "back_menu"))])
    await message.answer(tr(lang, "ask_region"), reply_markup=ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True))

@router.message(Requisites.card_region)
async def req_card_region(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    region = (message.text or "").strip()
    for label, code in REGIONS:
        if code in region or label == region:
            region = code
            break
    await state.update_data(card_region=region)
    await state.set_state(Requisites.card_value)
    await message.answer(tr(lang, "ask_card", region=region), reply_markup=back_kb(lang))

@router.message(Requisites.card_value)
async def req_card_save(message: Message, state: FSMContext):
    lang = lang_of(message.from_user.id)
    if (message.text or "").startswith("🏠"):
        await state.clear()
        await show_home(message, message.from_user.id)
        return
    val = (message.text or "").strip()
    if len(val) < 6 or len(val) > 64:
        await message.answer("Отправьте номер карты или телефона.")
        return
    data = await state.get_data()
    con = db()
    con.execute(
        "UPDATE users SET card_region=?, card_value=? WHERE user_id=?",
        (data.get("card_region", ""), val, message.from_user.id),
    )
    con.commit()
    con.close()
    await state.clear()
    await message.answer(tr(lang, "saved_card"))
    await show_requisites(message)

# ── ИНЛАЙН РЕЖИМ ──────────────────────────────────────────────────────────
@router.inline_query()
async def inline_handler(query: InlineQuery):
    # Базовый инлайн-режим, чтобы бот отображался в списке
    results = [
        InlineQueryResultArticle(
            id="deal_1",
            title="Сделка #123",
            description="Пример сделки из маркета",
            input_message_content=InputTextMessageContent(
                message_text="🎁 <b>Сделка #123</b>\nЦена: 500 GRAM\n<a href='https://mrktt.vercel.app'>Открыть маркет</a>",
                parse_mode="HTML"
            )
        )
    ]
    await query.answer(results, cache_time=1, is_personal=True)
