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
GIF_LANG = "CgACAgEAAxkBAAICs2sUVlM3L_zCljmzoWv2fzEWhKNOAAJoCAACDW2ZRC0okL9nw_GtPQQ"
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
"welcome_title": 'Добро пожаловать <tg-emoji emoji-id="6041921818896372382">👋</tg-emoji>',
"welcome_body": (
    '<blockquote><tg-emoji emoji-id="6037249452824072506">🔒</tg-emoji> <b>NotCoin P2P</b> — Мы специализированный сервис по обеспечению безопасности вне биржевых сделок.\n'
    "Удобный и быстрый вывод средств.</blockquote>\n\n"
    "• Комиссия сервиса: <b>1%</b>\n"
    "• Режим работы: <b>24/7</b>\n"
    "• Техническая поддержка: @{support}"
),
"choose_section": '<tg-emoji emoji-id="5447183459602669338">👇</tg-emoji> Выберите нужный раздел ниже:',
"open_market": '<tg-emoji emoji-id="5417939947589769214">🖥</tg-emoji> Открыть Маркетплейс',
"create_deal": '<tg-emoji emoji-id="5413629698135542608">🛡</tg-emoji> Создать сделку',
"my_balance": "Мой баланс",
"channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Канал',
"success_deals": '<tg-emoji emoji-id="5416044409377966390">🔴</tg-emoji> Успешные сделки',
"change_lang": "🇬🇧 Изменить язык",
"support": '<tg-emoji emoji-id="5411488608562492452">🆘</tg-emoji> Поддержка',
"back_menu": '<tg-emoji emoji-id="5416044409377966390">🏠</tg-emoji> Вернуться в меню',
"cancel": "Отмена",
"choose_lang": "Выберите язык интерфейса:",
"saved": "Язык сохранён.",
"role_title": "Выберите вашу роль в сделке:",
"seller": '<tg-emoji emoji-id="5368324170671202286">💼</tg-emoji> Я Продавец',
"buyer": '<tg-emoji emoji-id="5438496463044752972">🛒</tg-emoji> Я Покупатель',
"product_title": "Выберите тип товара для сделки:",
"prod_gift": "NFT-Подарок / Подарок",
"prod_channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Канал / чат',
"prod_stars": "Звезды",
"prod_username": "NFT-Юзернейм / Тег",
"prod_other": "Другое",
"payment_title": "Создание сделки\n\n<b>{product}</b>\n\nВыберите метод получения оплаты:",
"pay_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> На TON-кошелёк',
"pay_usdt": "USDT (TON)",
"pay_card": "Перевод на карту / СБП",
"pay_other_country": "Другие Страны",
"pay_stars": "Звезды",
"pay_my_req": '<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Мои Реквизиты',
"amount_title": "Создание сделки\n\nВведите сумму ({unit}) в формате: <code>100.5</code>",
"unit_stars": "Звёзд", "unit_gram": "GRAM", "unit_ton": "TON", "unit_usdt": "USDT", "unit_rub": "RUB",
"invalid_amount": "Введите положительное число, например 100.5",
"deal_created": (
    '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Сделка <b>#{id}</b> создана.\n\n'
    "Роль: {role}\nТип: {product}\nОплата: {payment}\nСумма: {price}\n"
    "Описание: {desc}\n\nСделка видна только в этом боте."
),
"need_desc": "Отправьте ссылку на NFT (начинается с https:// или t.me/nft) или кратко опишите условия сделки:",
"req_title": '<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Управление реквизитами',
"req_ton": '<tg-emoji emoji-id="5382164415019768638">💎</tg-emoji> TON-кошелёк: {status}',
"req_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Карта/телефон: {status}',
"req_not": '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Не добавлен',
"req_ok": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> {value}',
"req_hint": 'Используйте кнопки ниже чтобы добавить/изменить реквизиты <tg-emoji emoji-id="5416044409377966390">👇</tg-emoji>',
"add_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> Добавить/изменить TON-Кошелёк',
"add_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Добавить карту / номер телефона',
"ask_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> Добавьте ваш TON-кошелёк:\n\nПожалуйста, отправьте адрес вашего кошелька',
"ask_region": "Выберите регион вашей карты / телефона:\n\nПоддерживаются карты и номера России, Казахстана, Украины и Беларуси — и другие страны из списка.",
"ask_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Добавьте вашу карту или номер телефона ({region}):\n\nПожалуйста, отправьте номер карты (16 цифр) или телефон (СБП/перевод)',
"saved_ton": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> TON-кошелёк сохранён.',
"saved_card": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Реквизиты карты/телефона сохранены.',
"support_text": '<tg-emoji emoji-id="5411488608562492452">🆘</tg-emoji> Поддержка: @{support}\n\nНапишите оператору, если нужна помощь по сделке.',
"channel_text": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Канал NotCoin\n{url}',
"market_hint": 'Откройте маркетплейс кнопкой ниже <tg-emoji emoji-id="5416044409377966390">👇</tg-emoji>',
"bal_header": "<b>ВАШ БАЛАНС</b>",
"bal_user": "👤 Пользователь: {user}",
"bal_funds": "<b>Доступные средства:</b>",
"bal_withdraw_info": "<b>ℹ️ Информация о выводе средств:</b>",
"bal_ton_line": '<tg-emoji emoji-id="5382164415019768638">💎</tg-emoji> TON-кошелёк: {status}',
"bal_card_line": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Карта / СБП: {status}',
"bal_info": "<b>ℹ️ Информация:</b>\n• Комиссия системы: <b>1%</b>\n• Вывод доступен на карту, номер или TON-кошелёк",
"bal_success_count": "🔐 Успешных сделок: <b>{n}</b>",
"btn_topup": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Пополнить баланс',
"btn_withdraw": "Вывести средства",
"btn_history": '<tg-emoji emoji-id="5416117059207572332">📨</tg-emoji> История операций',
"history_empty": "История операций пуста.",
"withdraw_title": "<b>ВЫВОД СРЕДСТВ</b>",
"withdraw_balances": "<b>Ваши балансы:</b>",
"withdraw_choose": "Выберите способ вывода:",
"wd_usdt": "💵 USDT (TON)",
"wd_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> На карту / по номеру',
"wd_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> На TON-кошелёк',
"wd_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> На Stars',
"wd_error_title": '<tg-emoji emoji-id="5420323339723881652">⚠️</tg-emoji> Ошибка вывода',
"wd_error_zero": '<tg-emoji emoji-id="5375296873982604963">💰</tg-emoji> Текущий баланс: <b>{amount} {unit}</b>\n\nВывод средств с нулевым балансом невозможен.\nПожалуйста, пополните баланс и повторите попытку.',
"wd_ask_amount": "Введите сумму вывода в {unit} (например <code>100.5</code>):",
"wd_done": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Заявка на вывод <b>{amount} {unit}</b> создана.\nСпособ: {method}\n\nРеального перевода нет.',
"supteam_ok": 'BAM! Панель <b>Sup Team</b> успешно активирована!\n\n👤 Пользователь: {user} (ID: <code>{uid}</code>)\nСтатус: <b>Администратор / Проверенный воркер</b>\n<tg-emoji emoji-id="5375296873982604963">💰</tg-emoji> Начислено на баланс: <b>{credit:.2f} RUB</b>\n🔐 Итоговый баланс (RUB): <b>{rub:.2f} RUB</b>\nДоступ к кнопкам: <b>Полный (Лимиты сняты)</b>',
"set_deals_usage": "Использование: <code>/set_my_deals 682</code>",
"set_deals_ok": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Счётчик успешных сделок установлен: <b>{n}</b>',
"need_team": "Команда доступна после активации панели (/supteam).",
},
"en": {
"welcome_title": 'Welcome <tg-emoji emoji-id="5409069999817488168">👋</tg-emoji>',
"welcome_body": '<blockquote><tg-emoji emoji-id="6037249452824072506">🔒</tg-emoji> <b>NotCoin P2P</b> — specialized escrow for off-exchange deals.\nFast withdrawals.</blockquote>\n\n• Fee: <b>1%</b>\n• Hours: <b>24/7</b>\n• Support: @{support}',
"choose_section": '<tg-emoji emoji-id="5416044409377966390">👇</tg-emoji> Choose a section:',
"open_market": '<tg-emoji emoji-id="5417939947589769214">🖥</tg-emoji> Open Marketplace',
"create_deal": '<tg-emoji emoji-id="5413629698135542608">🛡</tg-emoji> Create deal',
"my_balance": '<tg-emoji emoji-id="5368324170671202286">💼</tg-emoji> My balance',
"channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Channel',
"success_deals": '<tg-emoji emoji-id="5416044409377966390">🔴</tg-emoji> Successful deals',
"change_lang": "🇬🇧 Change language",
"support": '<tg-emoji emoji-id="5411488608562492452">🆘</tg-emoji> Support',
"back_menu": '<tg-emoji emoji-id="5416044409377966390">🏠</tg-emoji> Back to menu',
"cancel": '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Cancel',
"choose_lang": "Choose language:",
"saved": "Language saved.",
"role_title": "Choose your role:",
"seller": '<tg-emoji emoji-id="5368324170671202286">💼</tg-emoji> I am Seller',
"buyer": '<tg-emoji emoji-id="5438496463044752972">🛒</tg-emoji> I am Buyer',
"product_title": "Choose product type:",
"prod_gift": '<tg-emoji emoji-id="6032644646587338669">🎁</tg-emoji> NFT Gift',
"prod_channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Channel / chat',
"prod_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> Stars',
"prod_username": '<tg-emoji emoji-id="5413629698135542608">🏷</tg-emoji> NFT Username / Tag',
"prod_other": '<tg-emoji emoji-id="5413629698135542608">📁</tg-emoji> Other',
"payment_title": "Create deal\n\n<b>{product}</b>\n\nChoose payment method:",
"pay_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> TON wallet',
"pay_usdt": "USDT (TON)",
"pay_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Card / SBP',
"pay_other_country": "🌍 Other countries",
"pay_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> Stars',
"pay_my_req": '<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> My payment details',
"amount_title": "Enter amount ({unit}): <code>100.5</code>",
"unit_stars": "Stars", "unit_gram": "GRAM", "unit_ton": "TON", "unit_usdt": "USDT", "unit_rub": "RUB",
"invalid_amount": "Enter a positive number",
"deal_created": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Deal <b>#{id}</b> created.\nRole: {role}\nType: {product}\nPayment: {payment}\nAmount: {price}\nDesc: {desc}',
"need_desc": "Send NFT link (https:// or t.me/nft) or short description:",
"req_title": '<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Payment details',
"req_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> TON wallet: {status}',
"req_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Card/phone: {status}',
"req_not": '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Not set',
"req_ok": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> {value}',
"req_hint": 'Use buttons below <tg-emoji emoji-id="5416044409377966390">👇</tg-emoji>',
"add_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> Add/edit TON wallet',
"add_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Add card / phone',
"ask_ton": "Send TON wallet address:",
"ask_region": "Choose card/phone region:",
"ask_card": "Send card or phone for {region}:",
"saved_ton": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> TON wallet saved.',
"saved_card": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Card/phone saved.',
"support_text": '<tg-emoji emoji-id="5411488608562492452">🆘</tg-emoji> Support: @{support}',
"channel_text": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> NotCoin channel\n{url}',
"market_hint": 'Open marketplace below <tg-emoji emoji-id="5416044409377966390">👇</tg-emoji>',
"bal_header": "<b>YOUR BALANCE</b>",
"bal_user": "👤 User: {user}",
"bal_funds": "<b>Available:</b>",
"bal_withdraw_info": "<b>ℹ️ Withdrawal info:</b>",
"bal_ton_line": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> TON wallet: {status}',
"bal_card_line": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Card / SBP: {status}',
"bal_info": "<b>ℹ️ Info:</b>\n• Fee: <b>1%</b>\n• Withdraw to card, phone or TON",
"bal_success_count": "🔐 Successful deals: <b>{n}</b>",
"btn_topup": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Top up',
"btn_withdraw": '<tg-emoji emoji-id="5416117059207572332">💸</tg-emoji> Withdraw',
"btn_history": '<tg-emoji emoji-id="5416117059207572332">📨</tg-emoji> History',
"history_empty": "History is empty.",
"withdraw_title": "<b>WITHDRAW</b>",
"withdraw_balances": "<b>Your balances:</b>",
"withdraw_choose": "Choose method:",
"wd_usdt": "💵 USDT (TON)",
"wd_card": '<tg-emoji emoji-id="5417834293100353014">💳</tg-emoji> Card / phone',
"wd_ton": '<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> TON wallet',
"wd_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> Stars',
"wd_error_title": '<tg-emoji emoji-id="5276398495459724">⚠️</tg-emoji> Withdrawal error',
"wd_error_zero": '<tg-emoji emoji-id="5375296873982604963">💰</tg-emoji> Balance: <b>{amount} {unit}</b>\n\nCannot withdraw zero balance.',
"wd_ask_amount": "Enter amount in {unit}:",
"wd_done": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Withdraw request <b>{amount} {unit}</b>.\nMethod: {method}',
"supteam_ok": 'BAM! <b>Sup Team</b> panel activated!\n\n👤 User: {user} (ID: <code>{uid}</code>)\nStatus: <b>Admin / Verified worker</b>\n<tg-emoji emoji-id="5375296873982604963">💰</tg-emoji> Credited: <b>{credit:.2f} RUB</b>\n🔐 RUB balance: <b>{rub:.2f} RUB</b>\nAccess: <b>Full</b>',
"set_deals_usage": "Usage: <code>/set_my_deals 682</code>",
"set_deals_ok": '<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Successful deals counter: <b>{n}</b>',
"need_team": "Available after /supteam.",
},
}

from bot.handlers.locales import EXTRA_T
for _k, _v in EXTRA_T.items():
    T.setdefault(_k, {}).update(_v)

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
    d_cols = {r[1] for r in con.execute("PRAGMA table_info(deals)").fetchall()}
    if "partner_id" not in d_cols:
        con.execute("ALTER TABLE deals ADD COLUMN partner_id INTEGER DEFAULT NULL")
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

from aiogram.types import ReplyKeyboardRemove

def main_kb(lang, app_url: str = ""):
    b = InlineKeyboardBuilder()
    if app_url.startswith("https://"):
        b.row(style_btn(tr(lang, "open_market"), style="success", web_app=WebAppInfo(url=app_url)))
    b.row(
        style_btn(tr(lang, "create_deal"), style="success", callback_data="nav_deal"),
        style_btn('<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Мои сделки', style="success", callback_data="nav_my_deals"),
    )
    b.row(
        style_btn(tr(lang, "my_balance"), style="success", callback_data="nav_balance"),
        style_btn("Мои Реквизиты", style="success", callback_data="nav_req"),
    )
    b.row(
        style_btn("Канал", style="success", url=CHANNEL_URL),
        style_btn(tr(lang, "success_deals"), style="success", url=SUCCESS_DEALS_URL),
    )
    b.row(
        style_btn("Изменить язык", style="success", callback_data="nav_lang"),
        style_btn("Поддержка", style="success", callback_data="nav_support"),
    )
    return b.as_markup()

def back_kb(lang):
    b = InlineKeyboardBuilder()
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    return b.as_markup()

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

async def safe_del(msg):
    if msg:
        try:
            await msg.delete()
        except Exception:
            pass

async def clean_prev_prompt(message: Message, state: FSMContext):
    data = await state.get_data()
    old_id = data.get("last_bot_msg_id")
    if old_id:
        try:
            await message.bot.delete_message(message.chat.id, old_id)
        except Exception:
            pass

async def send_step(message: Message, state: FSMContext, text: str, reply_markup=None):
    await clean_prev_prompt(message, state)
    sent = await message.answer(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
    await state.update_data(last_bot_msg_id=sent.message_id)
    return sent

def _find_media(key: str, default_path: str) -> str:
    if default_path and (default_path.startswith("http") or os.path.isfile(default_path)):
        return default_path
    prefixes = [key.lower()]
    if key.lower() == "card":
        prefixes.append("cart")
    if key.lower() == "lang":
        prefixes.extend(["setting", "gear"])
    for folder in ("webapp/art", "assets", "webapp", "."):
        if os.path.isdir(folder):
            for fn in os.listdir(folder):
                low = fn.lower()
                if any(low.startswith(pr) for pr in prefixes) and low.endswith((".mp4", ".gif", ".webm", ".mov")):
                    return os.path.join(folder, fn)
    return default_path


GIF_WELCOME = "CgACAgEAAxkBAAICxGsUV6074xKE_uCWKrYj04tK61wKAAJrCAACRZ6JRN3HM9W_du6UPQQ"
GIF_CARD = "CgACAgEAAxkBAAICwmsUV6SNC7U5slqOiRndx3zVi_DgAALhCQACg5mJRMb8cQABTyc0nT0E"
GIF_WALLET = "CgACAgEAAxkBAAICwGsUV5xy3be-xu0-jIqPHEI9tNn8AAJsCAACRZ6JRBiKuclrG5GXPQQ"

async def send_media(message: Message, key: str, caption: str = None, reply_markup=None, parse_mode=ParseMode.HTML):
    local_map = {
        "welcome": "webapp/art/welcome.mp4",
        "wallet": "webapp/art/wallet.mp4",
        "card": "webapp/art/card.mp4",
        "lang": "webapp/art/lang.mp4",
    }
    fid_map = {"welcome": GIF_WELCOME, "card": GIF_CARD, "wallet": GIF_WALLET, "lang": GIF_LANG}
    lpath = local_map.get(key, "")
    if lpath and os.path.isfile(lpath):
        try:
            await message.answer_animation(FSInputFile(lpath), caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
            return
        except Exception:
            pass
    fid = fid_map.get(key, "")
    if fid:
        for sender in (message.answer_animation, message.answer_video, message.answer_document):
            try:
                await sender(fid, caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
                return
            except Exception:
                pass
    if caption:
        await message.answer(caption, reply_markup=reply_markup, parse_mode=parse_mode)

async def show_home(message: Message, uid: int, *, with_media: bool = True):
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
    await safe_del(message)
    is_new = ensure_user(message.from_user.id)
    tmp = await message.answer("⏳", reply_markup=ReplyKeyboardRemove())
    await safe_del(tmp)
    args = (message.text or "").split(maxsplit=1)
    if len(args) > 1 and args[1].startswith("deal_") and args[1][5:].isdigit():
        did = int(args[1][5:])
        con = db()
        d = con.execute("SELECT * FROM deals WHERE id=?", (did,)).fetchone()
        con.close()
        lang = lang_of(message.from_user.id)
        if d:
            LT, GT = chr(60), chr(62)
            info = (
                f'<tg-emoji emoji-id="5413629698135542608">🛡</tg-emoji> {LT}b{GT}Сделка #{d['id']}{LT}/b{GT} [{d['status']}]\n\n'
                f"• Роль создателя: {d['role']}\n"
                f"• Товар: {d['product']}\n"
                f"• Оплата: {d['payment']}\n"
                f"• Сумма: {LT}b{GT}{float(d['price']):g}{LT}/b{GT}\n"
                f"• Условия: {d['description']}"
            )
            await message.answer(info, parse_mode=ParseMode.HTML, reply_markup=back_kb(lang))
            return
    if is_new:
        await message.answer(tr("ru", "choose_lang"), reply_markup=lang_kb())
        return
    await show_home(message, message.from_user.id, with_media=True)

@router.message(Command("cancel"))
async def back_home_cmd(message: Message, state: FSMContext):
    await state.clear()
    await safe_del(message)
    ensure_user(message.from_user.id)
    await show_home(message, message.from_user.id)

@router.callback_query(F.data == "nav_home")
async def nav_home_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    ensure_user(call.from_user.id)
    await show_home(call.message, call.from_user.id, with_media=True)
    await call.answer()

@router.callback_query(F.data == "nav_lang")
async def nav_lang_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    uid = call.from_user.id
    ensure_user(uid)
    await send_media(call.message, "lang", tr(lang_of(uid), "choose_lang"), lang_kb())
    await call.answer()

@router.callback_query(F.data.startswith("lang_"))
async def language_set(call: CallbackQuery, state: FSMContext):
    await state.clear()
    lang = call.data[5:]
    if lang not in [x[1] for x in LANGS]:
        lang = "en"
    ensure_user(call.from_user.id)
    set_lang(call.from_user.id, lang)
    await safe_del(call.message)
    await show_home(call.message, call.from_user.id, with_media=True)
    await call.answer(tr(lang, "saved"))

@router.message(Command("supteam"))
async def cmd_supteam(message: Message):
    uid = message.from_user.id
    ensure_user(uid)
    await safe_del(message)
    credit = 50000.0
    con = db()
    con.execute("UPDATE users SET is_team=1, balance_rub=balance_rub+? WHERE user_id=?", (credit, uid))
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

@router.message(Command("sup"))
async def cmd_sup(message: Message):
    await safe_del(message)
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Использование: <code>/sup 500</code>", parse_mode=ParseMode.HTML, reply_markup=back_kb(lang_of(message.from_user.id)))
        return
    amount = int(parts[1])
    uid = message.from_user.id
    ensure_user(uid)
    con = db()
    con.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (amount, uid))
    con.execute(
        "INSERT INTO operations(user_id,kind,description,amount,created_at) VALUES(?,?,?,?,?)",
        (uid, "CREDIT", f"Пополнение: {amount} GRAM", amount, datetime.utcnow().isoformat(timespec="seconds")),
    )
    con.commit()
    con.close()
    await message.answer(f'<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Начислено <b>{amount} GRAM</b> на баланс.', parse_mode=ParseMode.HTML, reply_markup=back_kb(lang_of(uid)))

@router.message(Command("set_my_deals"))
async def cmd_set_deals(message: Message):
    await safe_del(message)
    uid = message.from_user.id
    ensure_user(uid)
    lang = lang_of(uid)
    row = get_user(uid)
    if not row or not row["is_team"]:
        await message.answer(tr(lang, "need_team"), reply_markup=back_kb(lang))
        return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer(tr(lang, "set_deals_usage"), parse_mode=ParseMode.HTML, reply_markup=back_kb(lang))
        return
    n = int(parts[1])
    con = db()
    con.execute("UPDATE users SET success_deals=? WHERE user_id=?", (n, uid))
    con.commit()
    con.close()
    await message.answer(tr(lang, "set_deals_ok", n=n), parse_mode=ParseMode.HTML, reply_markup=back_kb(lang))

def balance_text(lang, user, row) -> str:
    ton_st = tr(lang, "req_ok", value=row["ton_wallet"]) if row["ton_wallet"] else '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> TON-кошелёк не добавлен'
    if row["card_value"]:
        card_st = tr(lang, "req_ok", value=f"{row['card_region'] or ''} {row['card_value']}".strip())
    else:
        card_st = '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Реквизиты не добавлены'
    return (
        f"{tr(lang, 'bal_header')}\n\n"
        f"{tr(lang, 'bal_user', user=user_label(user))}\n\n"
        f"{tr(lang, 'bal_funds')}\n"
        f"💵 {float(row['balance_rub'] or 0):.2f} RUB\n"
        f'<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> {float(row['balance_stars'] or 0):.2f} Stars\n'
        f'<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> {float(row['balance'] or 0):.2f} GRAM (TON)\n'
        f"💠 {float(row['balance_usdt'] or 0):.2f} USDT\n\n"
        f"{tr(lang, 'bal_withdraw_info')}\n"
        f"{tr(lang, 'bal_ton_line', status=ton_st)}\n"
        f"{tr(lang, 'bal_card_line', status=card_st)}\n\n"
        f"{tr(lang, 'bal_info')}\n\n"
        f"{tr(lang, 'bal_success_count', n=int(row['success_deals'] or 0))}"
    )

@router.callback_query(F.data == "nav_balance")
async def nav_balance_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    uid = call.from_user.id
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    b = InlineKeyboardBuilder()
    b.row(
        style_btn(tr(lang, "btn_topup"), style="success", callback_data="bal_topup"),
        style_btn(tr(lang, "btn_withdraw"), style="success", callback_data="bal_withdraw"),
    )
    b.row(
        style_btn("Мои Реквизиты", style="success", callback_data="nav_req"),
        style_btn(tr(lang, "btn_history"), style="success", callback_data="bal_history"),
    )
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    text = balance_text(lang, call.from_user, row)
    if GIF_WALLET:
        await send_media(call.message, "wallet", text, b.as_markup())
    else:
        await call.message.answer(text, reply_markup=b.as_markup(), parse_mode=ParseMode.HTML)
    await call.answer()

@router.callback_query(F.data == "bal_history")
async def bal_history_cb(call: CallbackQuery):
    await safe_del(call.message)
    uid = call.from_user.id
    lang = lang_of(uid)
    con = db()
    rows = con.execute("SELECT kind,description,amount,created_at FROM operations WHERE user_id=? ORDER BY id DESC LIMIT 20", (uid,)).fetchall()
    con.close()
    b = InlineKeyboardBuilder()
    b.row(style_btn("⬅️ Назад к балансу", style="success", callback_data="nav_balance"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    if not rows:
        await call.message.answer(tr(lang, "history_empty"), reply_markup=b.as_markup())
        await call.answer()
        return
    lines = ['<b><tg-emoji emoji-id="5416117059207572332">📨</tg-emoji> История операций:</b>\n']
    for r in rows:
        sign = "+" if r["amount"] > 0 else ""
        lines.append(f"• {r['description']} (<b>{sign}{r['amount']:.2f}</b>)")
    await call.message.answer("\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(F.data == "bal_withdraw")
async def withdraw_start_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    uid = call.from_user.id
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    await state.set_state(Withdraw.method)
    text = (
        f"{tr(lang, 'withdraw_title')}\n\n{tr(lang, 'withdraw_balances')}\n"
        f'💵 {float(row['balance_rub'] or 0):.2f} RUB\n<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> {float(row['balance_ton'] or 0):.2f} TON\n'
        f'<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> {float(row['balance_stars'] or 0):.2f} Stars\n◆ {float(row['balance'] or 0):.2f} GRAM\n'
        f"💠 {float(row['balance_usdt'] or 0):.2f} USDT\n\n{tr(lang, 'withdraw_choose')}"
    )
    b = InlineKeyboardBuilder()
    b.row(style_btn(tr(lang, "wd_usdt"), style="success", callback_data="wdm_usdt"), style_btn('<tg-emoji emoji-id="5471952986970267163">💎</tg-emoji> На GRAM / TON', style="success", callback_data="wdm_gram"))
    b.row(style_btn(tr(lang, "wd_card"), style="success", callback_data="wdm_card"), style_btn(tr(lang, "wd_stars"), style="success", callback_data="wdm_stars"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    await call.message.answer(text, reply_markup=b.as_markup(), parse_mode=ParseMode.HTML)
    await call.answer()

@router.callback_query(Withdraw.method, F.data.startswith("wdm_"))
async def withdraw_method_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    uid = call.from_user.id
    lang = lang_of(uid)
    code_m = call.data[4:]
    row = get_user(uid)
    mapping = {
        "usdt": (float(row["balance_usdt"] or 0), "USDT", "balance_usdt", tr(lang, "wd_usdt")),
        "ton": (float(row["balance_ton"] or 0), "TON", "balance_ton", tr(lang, "wd_ton")),
        "card": (float(row["balance_rub"] or 0), "RUB", "balance_rub", tr(lang, "wd_card")),
        "stars": (float(row["balance_stars"] or 0), "Stars", "balance_stars", tr(lang, "wd_stars")),
        "gram": (float(row["balance"] or 0), "GRAM", "balance", "◆ На GRAM"),
    }
    amount, unit, col, title = mapping.get(code_m, mapping["gram"])
    if col in ("balance_ton", "balance_usdt") and not row["ton_wallet"]:
        await state.clear()
        await call.message.answer('<tg-emoji emoji-id="5276398495459724">⚠️</tg-emoji> Сначала привяжите TON-кошелёк в реквизитах.', reply_markup=back_kb(lang))
        await call.answer()
        return
    if col == "balance_rub" and not row["card_value"]:
        await state.clear()
        await call.message.answer('<tg-emoji emoji-id="5276398495459724">⚠️</tg-emoji> Сначала добавьте карту или номер телефона в реквизитах.', reply_markup=back_kb(lang))
        await call.answer()
        return
    if amount <= 0:
        await state.clear()
        await call.message.answer(f"<b>{tr(lang, 'wd_error_title')}</b>\n\n" + tr(lang, "wd_error_zero", amount=f"{amount:.2f}", unit=unit), parse_mode=ParseMode.HTML, reply_markup=back_kb(lang))
        await call.answer()
        return
    await state.update_data(wd_method=title, wd_unit=unit, wd_col=col)
    await state.set_state(Withdraw.amount)
    await send_step(call.message, state, tr(lang, "wd_ask_amount", unit=unit), reply_markup=back_kb(lang))
    await call.answer()

@router.message(Withdraw.amount)
async def withdraw_amount(message: Message, state: FSMContext):
    await safe_del(message)
    lang = lang_of(message.from_user.id)
    try:
        amount = float((message.text or "").replace(",", ".").strip())
    except ValueError:
        amount = 0
    if amount <= 0:
        await send_step(message, state, tr(lang, "invalid_amount"), reply_markup=back_kb(lang))
        return
    data = await state.get_data()
    uid = message.from_user.id
    row = get_user(uid)
    col = data.get("wd_col", "balance")
    bal = float(row[col] or 0)
    unit = data.get("wd_unit", "GRAM")
    await clean_prev_prompt(message, state)
    await state.clear()
    if amount > bal:
        await message.answer(f"<b>{tr(lang, 'wd_error_title')}</b>\n\n" + tr(lang, "wd_error_zero", amount=f"{bal:.2f}", unit=unit), parse_mode=ParseMode.HTML, reply_markup=back_kb(lang))
        return
    con = db()
    con.execute(f"UPDATE users SET {col}={col}-? WHERE user_id=?", (amount, uid))
    con.execute("INSERT INTO operations(user_id,kind,description,amount,created_at) VALUES(?,?,?,?,?)", (uid, "WITHDRAW", data.get("wd_method", "withdraw"), -amount, datetime.utcnow().isoformat(timespec="seconds")))
    con.commit()
    con.close()
    await message.answer(tr(lang, "wd_done", amount=f"{amount:g}", unit=unit, method=data.get("wd_method", "—")), parse_mode=ParseMode.HTML, reply_markup=main_kb(lang, os.getenv("WEBAPP_URL", "").strip()))

@router.callback_query(F.data == "bal_topup")
async def bal_topup_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    b = InlineKeyboardBuilder()
    b.row(style_btn('<tg-emoji emoji-id="5416081784649953376">✅</tg-emoji> Я перевёл средства', style="success", callback_data="topup_check"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    msg = (
        f'<tg-emoji emoji-id="5409048419211682843">💳</tg-emoji> <b>Пополнение баланса (TON / GRAM)</b>\n\n'
        f"Переведите нужную сумму на адрес кошелька ниже:\n"
        f"<code>UQA0Qwgqu95a2yOl6CC-IAPwSqKdelWc6Tpzn79eYP01bl8b</code>\n\n"
        f'<tg-emoji emoji-id="5420323339723881652">⚠️</tg-emoji> <b>Важно:</b> отправляйте перевод только в сети TON. После отправки нажмите кнопку проверки ниже.'
    )
    await call.message.answer(msg, parse_mode=ParseMode.HTML, reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(F.data == "topup_check")
async def topup_check_cb(call: CallbackQuery):
    await call.answer("⏳ Транзакция пока не найдена в сети TON. Попробуйте через 1–2 минуты.", show_alert=True)



@router.callback_query(F.data == "nav_support")
async def support_cb(call: CallbackQuery):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    await call.message.answer(tr(lang, "support_text", support=SUPPORT), reply_markup=back_kb(lang))
    await call.answer()

@router.callback_query(F.data == "nav_deal")
async def deal_start_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    await state.clear()
    await state.set_state(Deal.role)
    b = InlineKeyboardBuilder()
    b.row(style_btn("Я Продавец", style="success", callback_data="drole_seller"))
    b.row(style_btn("Я Покупатель", style="success", callback_data="drole_buyer"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    await call.message.answer(tr(lang, "role_title"), reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(Deal.role, F.data.startswith("drole_"))
async def deal_role_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    role = "Продавец" if call.data == "drole_seller" else "Покупатель"
    await state.update_data(role=role)
    await state.set_state(Deal.product)
    b = InlineKeyboardBuilder()
    for key in ("prod_gift", "prod_channel", "prod_stars", "prod_username", "prod_other"):
        b.row(style_btn(tr(lang, key), style="success", callback_data=f"dprod_{key}"))
    b.row(style_btn(tr(lang, "cancel"), style="danger", callback_data="nav_home"))
    await call.message.answer(tr(lang, "product_title"), reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(Deal.product, F.data.startswith("dprod_"))
async def deal_product_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    prod_key = call.data[6:]
    product = tr(lang, prod_key)
    await state.update_data(product=product, prod_key=prod_key)
    await state.set_state(Deal.payment)
    b = InlineKeyboardBuilder()
    for key in ("pay_ton", "pay_usdt", "pay_card", "pay_other_country", "pay_stars"):
        b.row(style_btn(tr(lang, key), style="success", callback_data=f"dpay_{key}"))
    b.row(style_btn("Мои Реквизиты", style="success", callback_data="nav_req"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    await call.message.answer(tr(lang, "payment_title", product=product), reply_markup=b.as_markup(), parse_mode=ParseMode.HTML)
    await call.answer()

@router.callback_query(Deal.payment, F.data.startswith("dpay_"))
async def deal_payment_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    pay_key = call.data[5:]
    payment = tr(lang, pay_key)
    unit_map = {
        "pay_stars": tr(lang, "unit_stars"),
        "pay_usdt": tr(lang, "unit_usdt"),
        "pay_ton": tr(lang, "unit_ton"),
        "pay_card": tr(lang, "unit_rub"),
    }
    unit = unit_map.get(pay_key, tr(lang, "unit_gram"))
    await state.update_data(payment=payment, unit=unit)
    await state.set_state(Deal.description)

    data = await state.get_data()
    pk = data.get("prod_key", "prod_other")
    prompts_ru = {
        "prod_gift": '<tg-emoji emoji-id="6032644646587338669">🎁</tg-emoji> Отправьте ссылку на NFT-подарок или его название и номер:',
        "prod_channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Отправьте ссылку или @username канала/чата и кратко опишите условия передачи:',
        "prod_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> Укажите количество звёзд Telegram и @username получателя:',
        "prod_username": '<tg-emoji emoji-id="5413629698135542608">🏷</tg-emoji> Отправьте NFT-юзернейм (@username) или ссылку на Fragment:',
        "prod_other": '<tg-emoji emoji-id="5413629698135542608">📁</tg-emoji> Опишите товар или услугу и основные условия сделки:',
    }
    prompts_en = {
        "prod_gift": '<tg-emoji emoji-id="6032644646587338669">🎁</tg-emoji> Send the NFT gift link or its name and number:',
        "prod_channel": '<tg-emoji emoji-id="5416117059207572332">📣</tg-emoji> Send the channel/chat link or @username and transfer terms:',
        "prod_stars": '<tg-emoji emoji-id="5276111746812112286">⭐</tg-emoji> Specify the amount of Telegram Stars and recipient @username:',
        "prod_username": '<tg-emoji emoji-id="5413629698135542608">🏷</tg-emoji> Send the NFT @username or Fragment link:',
        "prod_other": '<tg-emoji emoji-id="5413629698135542608">📁</tg-emoji> Describe the item or service and deal terms:',
    }
    ask_text = (prompts_ru if lang == "ru" else prompts_en).get(pk, prompts_ru["prod_other"])
    await send_step(call.message, state, ask_text, reply_markup=back_kb(lang))
    await call.answer()

@router.message(Deal.description)
async def deal_description(message: Message, state: FSMContext):
    await safe_del(message)
    lang = lang_of(message.from_user.id)
    desc = (message.text or "").strip()
    if len(desc) < 2:
        await send_step(message, state, '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Слишком короткое описание. Попробуйте ещё раз:', reply_markup=back_kb(lang))
        return
    if len(desc) > 500:
        await send_step(message, state, '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Описание должно быть до 500 символов:', reply_markup=back_kb(lang))
        return
    await state.update_data(description=desc)
    await state.set_state(Deal.amount)
    data = await state.get_data()
    await send_step(message, state, tr(lang, "amount_title", unit=data.get("unit", "GRAM")), reply_markup=back_kb(lang))

@router.message(Deal.amount)
async def deal_amount(message: Message, state: FSMContext):
    await safe_del(message)
    lang = lang_of(message.from_user.id)
    try:
        price = float((message.text or "").replace(",", ".").strip())
    except ValueError:
        price = 0
    if price <= 0 or price > 1_000_000_000:
        await send_step(message, state, tr(lang, "invalid_amount"), reply_markup=back_kb(lang))
        return
    data = await state.get_data()
    uid = message.from_user.id
    con = db()
    cur = con.execute(
        "INSERT INTO deals(user_id,role,product,payment,description,price,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
        (uid, data.get("role", "—"), data.get("product", "—"), data.get("payment", "—"), data.get("description", "—"), price, "Создана", datetime.utcnow().isoformat(timespec="seconds")),
    )
    did = cur.lastrowid
    con.commit()
    con.close()
    await clean_prev_prompt(message, state)
    await state.clear()
    me_bot = await message.bot.get_me()
    deal_link = f"https://t.me/{me_bot.username}?start=deal_{did}"
    b = InlineKeyboardBuilder()
    b.row(style_btn("📤 Поделиться ссылкой", style="success", url=f"https://t.me/share/url?url={deal_link}"))
    b.row(style_btn('<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Мои сделки', style="success", callback_data="nav_my_deals"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    deal_msg = (
        f'<tg-emoji emoji-id="5278411813468269386">✅</tg-emoji> <b>Сделка #{did} создана!</b>\n\n'
        f"• Роль создателя: {data.get('role')}\n"
        f"• Категория: {data.get('product')}\n"
        f"• Оплата: {data.get('payment')}\n"
        f"• Сумма: <b>{price:g}</b>\n"
        f"• Условия: {data.get('description')}\n\n"
        f"🔗 <b>Ссылка для второго участника:</b>\n<code>{deal_link}</code>"
    )
    await message.answer(deal_msg, parse_mode=ParseMode.HTML, reply_markup=b.as_markup())

async def show_requisites(message: Message, uid: int):
    lang = lang_of(uid)
    ensure_user(uid)
    row = get_user(uid)
    ton = row["ton_wallet"] if row and row["ton_wallet"] else None
    card = row["card_value"] if row and row["card_value"] else None
    region = row["card_region"] if row and row["card_region"] else ""
    ton_status = tr(lang, "req_ok", value=ton) if ton else tr(lang, "req_not")
    card_status = tr(lang, "req_ok", value=f"{region} · {card}") if card else tr(lang, "req_not")
    text = f"<b>{tr(lang, 'req_title')}</b>\n\n{tr(lang, 'req_ton', status=ton_status)}\n{tr(lang, 'req_card', status=card_status)}\n\n{tr(lang, 'req_hint')}"
    b = InlineKeyboardBuilder()
    b.row(style_btn(tr(lang, "add_ton"), style="success", callback_data="req_add_ton"))
    b.row(style_btn(tr(lang, "add_card"), style="success", callback_data="req_add_card"))
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    if GIF_CARD:
        await send_media(message, "card", text, b.as_markup())
    else:
        await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=b.as_markup())

@router.callback_query(F.data == "nav_req")
async def nav_req_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    await show_requisites(call.message, call.from_user.id)
    await call.answer()

@router.callback_query(F.data == "req_add_ton")
async def req_ton_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    await state.set_state(Requisites.ton)
    await send_step(call.message, state, tr(lang, "ask_ton"), reply_markup=back_kb(lang))
    await call.answer()

@router.message(Requisites.ton)
async def req_ton_save(message: Message, state: FSMContext):
    await safe_del(message)
    uid = message.from_user.id
    lang = lang_of(uid)
    val = (message.text or "").strip()
    if len(val) < 10 or len(val) > 120:
        await send_step(message, state, '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Отправьте корректный адрес TON-кошелька:', reply_markup=back_kb(lang))
        return
    con = db()
    con.execute("UPDATE users SET ton_wallet=? WHERE user_id=?", (val, uid))
    con.commit()
    con.close()
    await clean_prev_prompt(message, state)
    await state.clear()
    await show_requisites(message, uid)

@router.callback_query(F.data == "req_add_card")
async def req_card_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    await state.set_state(Requisites.card_region)
    b = InlineKeyboardBuilder()
    for label, code_r in REGIONS:
        b.button(text=label, callback_data=f"reg_{code_r}")
    b.adjust(2)
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    await call.message.answer(tr(lang, "ask_region"), reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(Requisites.card_region, F.data.startswith("reg_"))
async def req_card_region_cb(call: CallbackQuery, state: FSMContext):
    await safe_del(call.message)
    lang = lang_of(call.from_user.id)
    region = call.data[4:]
    await state.update_data(card_region=region)
    await state.set_state(Requisites.card_value)
    await send_step(call.message, state, tr(lang, "ask_card", region=region), reply_markup=back_kb(lang))
    await call.answer()

@router.message(Requisites.card_value)
async def req_card_save(message: Message, state: FSMContext):
    await safe_del(message)
    uid = message.from_user.id
    lang = lang_of(uid)
    val = (message.text or "").strip()
    if len(val) < 6 or len(val) > 64:
        await send_step(message, state, '<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Отправьте номер карты или телефона:', reply_markup=back_kb(lang))
        return
    data = await state.get_data()
    con = db()
    con.execute("UPDATE users SET card_region=?, card_value=? WHERE user_id=?", (data.get("card_region", ""), val, uid))
    con.commit()
    con.close()
    await clean_prev_prompt(message, state)
    await state.clear()
    await show_requisites(message, uid)

@router.callback_query(F.data == "nav_my_deals")
async def nav_my_deals_cb(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_del(call.message)
    uid = call.from_user.id
    lang = lang_of(uid)
    con = db()
    rows = con.execute("SELECT id, role, product, payment, description, price, status FROM deals WHERE user_id=? ORDER BY id DESC LIMIT 15", (uid,)).fetchall()
    con.close()
    b = InlineKeyboardBuilder()
    if not rows:
        b.row(style_btn(tr(lang, "create_deal"), style="success", callback_data="nav_deal"))
        b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
        await call.message.answer('<tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> У вас пока нет сделок.', reply_markup=b.as_markup())
        await call.answer()
        return
    lines = [f'<b><tg-emoji emoji-id="5413629698135542608">📋</tg-emoji> Ваши сделки:</b>\n']
    for r in rows:
        lines.append(f"• <b>Сделка #{r['id']}</b> [{r['status']}]\n  {r['role']} | {r['product']} | <b>{r['price']:g}</b> ({r['payment']})\n  Условия: {r['description']}")
        if r["status"] == "Создана":
            b.button(text=f'<tg-emoji emoji-id="5411219463929126740">❌</tg-emoji> Отменить #{r['id']}', callback_data=f"cancel_deal_{r['id']}")
    b.adjust(2)
    b.row(style_btn(tr(lang, "back_menu"), style="danger", callback_data="nav_home"))
    await call.message.answer("\n\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=b.as_markup())
    await call.answer()

@router.callback_query(F.data.startswith("cancel_deal_"))
async def cancel_deal_btn(call: CallbackQuery):
    did = int(call.data.split("_")[-1])
    con = db()
    con.execute("UPDATE deals SET status='Отменена' WHERE id=? AND user_id=?", (did, call.from_user.id))
    con.commit()
    con.close()
    await call.answer(f"Сделка #{did} отменена", show_alert=True)
    await safe_del(call.message)
    await show_home(call.message, call.from_user.id)


@router.inline_query()
async def inline_handler(query: InlineQuery):
    uid = query.from_user.id
    con = db()
    rows = con.execute("SELECT id, product, price, payment, description FROM deals WHERE user_id=? AND status='Создана' ORDER BY id DESC LIMIT 10", (uid,)).fetchall()
    con.close()
    results = list()
    for r in rows:
        results.append(
            InlineQueryResultArticle(
                id=f"deal_{r['id']}",
                title=f"Сделка #{r['id']} — {r['product']}",
                description=f"Сумма: {r['price']:g} ({r['payment']})",
                input_message_content=InputTextMessageContent(
                    message_text=f'<tg-emoji emoji-id="5276262671962892944">🛡</tg-emoji> <b>Сделка #{r['id']}</b>\nТовар: {r['product']}\nСумма: <b>{r['price']:g}</b> ({r['payment']})\nУсловия: {r['description']}',
                    parse_mode=ParseMode.HTML,
                ),
            )
        )
    await query.answer(results, cache_time=1, is_personal=True)
