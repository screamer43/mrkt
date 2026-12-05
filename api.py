import os
import json
import hmac
import hashlib
import urllib.parse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import httpx
import uuid
import base64

ROOT = Path(__file__).parent
DB = os.getenv("DB_PATH", "notcoin_demo.sqlite3")
TOKEN = os.getenv("BOT_TOKEN", "")
START_BALANCE = float(os.getenv("DEMO_START_BALANCE", "1000"))

# Адрес кошелька заказчика для приема TON
RECIPIENT_TON_ADDRESS = "UQA0Qwgqu95a2yOI6CC-lAPwSqKdeIWc6Tpzn79eYP01bI8b"

PRODUCTS = [
    {"id": "libertyfigure-65496", "name": "Liberty Figure", "slug": "libertyfigure", "number": 65496, "price": 12.0},
    {"id": "snoopdogg-8970", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 8970, "price": 7.0},
    {"id": "instantramen-135703", "name": "Instant Ramen", "slug": "instantramen", "number": 135703, "price": 10.0},
    {"id": "swagbag-137326", "name": "Swag Bag", "slug": "swagbag", "number": 137326, "price": 14.0},
    {"id": "mythmask-175706", "name": "Myth Mask", "slug": "mythmask", "number": 175706, "price": 18.0},
    {"id": "hexpot-5524", "name": "Hex Pot", "slug": "hexpot", "number": 5524, "price": 14.0},
    {"id": "madpumpkin-8019", "name": "Mad Pumpkin", "slug": "madpumpkin", "number": 8019, "price": 24.0},
    {"id": "vicecream-181149", "name": "Vice Cream", "slug": "vicecream", "number": 181149, "price": 5.0},
    {"id": "vicecream-331530", "name": "Vice Cream", "slug": "vicecream", "number": 331530, "price": 5.0},
    {"id": "vicecream-331637", "name": "Vice Cream", "slug": "vicecream", "number": 331637, "price": 5.0},
    {"id": "snoopdogg-400129", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 400129, "price": 7.0},
    {"id": "snoopdogg-93918", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 93918, "price": 7.0},
    {"id": "snoopdogg-246861", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 246861, "price": 7.0},
    {"id": "snoopdogg-327547", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 327547, "price": 7.0},
    {"id": "snoopdogg-399840", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 399840, "price": 7.0},
    {"id": "snoopdogg-582611", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 582611, "price": 7.0},
    {"id": "snoopdogg-371867", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 371867, "price": 7.0},
    {"id": "snoopdogg-216535", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 216535, "price": 7.0},
    {"id": "snoopdogg-207856", "name": "Snoop Dogg", "slug": "snoopdogg", "number": 207856, "price": 7.0},
    {"id": "candycane-208664", "name": "Candy Cane", "slug": "candycane", "number": 208664, "price": 15.0},
    {"id": "snoopcigar-48936", "name": "Snoop Cigar", "slug": "snoopcigar", "number": 48936, "price": 20.0},
    {"id": "snoopcigar-35572", "name": "Snoop Cigar", "slug": "snoopcigar", "number": 35572, "price": 20.0},
    {"id": "tamagadget-95698", "name": "Tama Gadget", "slug": "tamagadget", "number": 95698, "price": 6.0},
    {"id": "tamagadget-51469", "name": "Tama Gadget", "slug": "tamagadget", "number": 51469, "price": 6.0},
    {"id": "hoarsehorse-885", "name": "Hoarse Horse", "slug": "hoarsehorse", "number": 885, "price": 230.0},
    {"id": "nekohelmet-15093", "name": "Neko Helmet", "slug": "nekohelmet", "number": 15093, "price": 54.0},
    {"id": "heroichelmet-2769", "name": "Heroic Helmet", "slug": "heroichelmet", "number": 2769, "price": 200.0},
    {"id": "plushpepe-1596", "name": "Plush Pepe", "slug": "plushpepe", "number": 1596, "price": 6166.0},
    {"id": "durovscap-3166", "name": "Durov's Cap", "slug": "durovscap", "number": 3166, "price": 421.0},
    {"id": "lowrider-18429", "name": "Low Rider", "slug": "lowrider", "number": 18429, "price": 162.0},
    {"id": "lowrider-19416", "name": "Low Rider", "slug": "lowrider", "number": 19416, "price": 162.0},
    {"id": "lowrider-20628", "name": "Low Rider", "slug": "lowrider", "number": 20628, "price": 162.0},
    {"id": "freshsocks-12725", "name": "Fresh Socks", "slug": "freshsocks", "number": 12725, "price": 10.0},
    {"id": "freshsocks-52127", "name": "Fresh Socks", "slug": "freshsocks", "number": 52127, "price": 10.0},
    {"id": "victorymedal-29586", "name": "Victory Medal", "slug": "victorymedal", "number": 29586, "price": 16.0},
    {"id": "victorymedal-50943", "name": "Victory Medal", "slug": "victorymedal", "number": 50943, "price": 16.0},
    {"id": "moonpendant-90594", "name": "Moon Pendant", "slug": "moonpendant", "number": 90594, "price": 14.0},
    {"id": "starnotepad-73730", "name": "Star Notepad", "slug": "starnotepad", "number": 73730, "price": 9500.0},
    {"id": "minioscar-593", "name": "Mini Oscar", "slug": "minioscar", "number": 593, "price": 95.0},
    {"id": "scaredcat-11850", "name": "Scared Cat", "slug": "scaredcat", "number": 11850, "price": 110.0},
    {"id": "diamondring-25060", "name": "Diamond Ring", "slug": "diamondring", "number": 25060, "price": 35.0},
    {"id": "witchhat-31320", "name": "Witch Hat", "slug": "witchhat", "number": 31320, "price": 18.0},
]

PRODUCT_BY_ID = {p["id"]: p for p in PRODUCTS}

app = FastAPI(title="NotCoin Market API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def ensure_schema():
    c = conn()
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            lang TEXT NOT NULL DEFAULT 'ru',
            balance REAL NOT NULL DEFAULT 1000
        );
        CREATE TABLE IF NOT EXISTS operations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            kind TEXT,
            description TEXT,
            amount REAL,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS gifts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id TEXT,
            name TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS deals(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            product TEXT,
            payment TEXT,
            description TEXT,
            price REAL,
            status TEXT,
            created_at TEXT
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
    cols = {r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()}
    for col, typ, default in [
        ("balance_rub", "REAL", "0"),
        ("balance_ton", "REAL", "0"),
        ("balance_stars", "REAL", "0"),
        ("balance_usdt", "REAL", "0"),
        ("ton_wallet", "TEXT", "NULL"),
        ("card_region", "TEXT", "NULL"),
        ("card_value", "TEXT", "NULL"),
        ("is_team", "INTEGER", "0"),
        ("success_deals", "INTEGER", "0"),
    ]:
        if col not in cols:
            c.execute(f"ALTER TABLE users ADD COLUMN {col} {typ} DEFAULT {default}")
            
    c.commit()
    c.close()

ensure_schema()

def verify(data: str):
    if not TOKEN:
        raise HTTPException(503, "BOT_TOKEN не настроен")
    if not data:
        raise HTTPException(401, "Откройте приложение через Telegram")
    try:
        vals = dict(urllib.parse.parse_qsl(data, strict_parsing=True))
        received = vals.pop("hash")
        check = "\n".join(f"{k}={v}" for k, v in sorted(vals.items()))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received):
            raise ValueError("bad hash")
        user = json.loads(vals["user"])
        return int(user["id"]), user
    except Exception:
        raise HTTPException(401, "Не удалось подтвердить Telegram-пользователя")

def user_id(x_telegram_init_data: str):
    uid, user = verify(x_telegram_init_data)
    c = conn()
    c.execute(
        "INSERT OR IGNORE INTO users(user_id, lang, balance) VALUES(?,?,?)",
        (uid, "ru", START_BALANCE),
    )
    c.commit()
    c.close()
    return uid, user

def rows_to_dicts(rows):
    return [dict(x) for x in rows]

def product_image(p: dict) -> str:
    return f"https://nft.fragment.com/gift/{p['slug']}-{p['number']}.medium.jpg"

@app.get("/")
def index():
    return FileResponse(ROOT / "webapp" / "index.html")

@app.get("/api/me")
def me(x_telegram_init_data: str = Header(default="")):
    uid, u = user_id(x_telegram_init_data)
    c = conn()
    r = c.execute("SELECT lang, balance FROM users WHERE user_id=?", (uid,)).fetchone()
    c.close()
    names = {
        "ru": "Русский", "en": "English", "de": "Deutsch",
        "es": "Español", "fr": "Français", "ko": "한국어",
    }
    return {
        "user": u,
        "lang": r["lang"],
        "lang_name": names.get(r["lang"], r["lang"]),
        "balance": float(r["balance"] or 0),
    }

@app.get("/api/products")
def products(x_telegram_init_data: str = Header(default="")):
    if x_telegram_init_data:
        try:
            user_id(x_telegram_init_data)
        except Exception:
            pass
    items = []
    for p in PRODUCTS:
        items.append(
            {
                "id": p["id"],
                "name": p["name"],
                "slug": p["slug"],
                "number": p["number"],
                "price": p["price"],
                "image": product_image(p),
            }
        )
    return {"items": items}

class Payload(BaseModel):
    product_id: str | None = None
    lang: str | None = None
    role: str | None = None
    product: str | None = None
    payment: str | None = None
    description: str | None = None
    price: float | None = None

@app.post("/api/language")
def language(p: Payload, x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    if p.lang not in {"ru", "en", "de", "es", "fr", "ko"}:
        raise HTTPException(400, "Неизвестный язык")
    c = conn()
    c.execute("UPDATE users SET lang=? WHERE user_id=?", (p.lang, uid))
    c.commit()
    c.close()
    return {"ok": True}

@app.post("/api/buy")
def buy(p: Payload, x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    item = PRODUCT_BY_ID.get(p.product_id or "")
    if not item:
        raise HTTPException(404, "Подарок не найден")
    
    c = conn()
    r = c.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
    bal = float(r["balance"] or 0)
    
    if bal < item["price"]:
        c.close()
        raise HTTPException(400, f"Недостаточно GRAM. Баланс: {bal:.2f}")
    
    bal = round(bal - item["price"], 4)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    label = f"{item['name']} #{item['number']}"
    
    c.execute("UPDATE users SET balance=? WHERE user_id=?", (bal, uid))
    c.execute(
        "INSERT INTO operations(user_id, kind, description, amount, created_at) VALUES(?,?,?,?,?)",
        (uid, "PURCHASE", label, -item["price"], now),
    )
    c.execute(
        "INSERT INTO gifts(user_id, product_id, name, created_at) VALUES(?,?,?,?)",
        (uid, item["id"], label, now),
    )
    c.commit()
    c.close()
    return {"ok": True, "balance": bal, "item": label}

@app.post("/api/topup")
def topup(x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    c = conn()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    c.execute("UPDATE users SET balance=balance+500 WHERE user_id=?", (uid,))
    c.execute(
        "INSERT INTO operations(user_id, kind, description, amount, created_at) VALUES(?,?,?,?,?)",
        (uid, "CREDIT", "Пополнение", 500, now),
    )
    r = c.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
    c.commit()
    c.close()
    return {"balance": float(r["balance"] or 0)}

@app.get("/api/gifts")
def gifts(x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    c = conn()
    r = c.execute(
        "SELECT product_id, name, created_at FROM gifts WHERE user_id=? ORDER BY id DESC",
        (uid,),
    ).fetchall()
    c.close()
    return {"items": rows_to_dicts(r)}

@app.get("/api/history")
def history(x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    c = conn()
    r = c.execute(
        "SELECT kind, description, amount, created_at FROM operations WHERE user_id=? ORDER BY id DESC LIMIT 50",
        (uid,),
    ).fetchall()
    c.close()
    return {"items": rows_to_dicts(r)}

@app.post("/api/ton/check")
async def check_ton_payment(payload: dict, x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    
    expected_ton = float(payload.get("amount", 0))
    if expected_ton <= 0:
        raise HTTPException(400, "Неверная сумма")
    
    gram_to_credit = expected_ton * 100 
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"https://tonapi.io/v2/accounts/{RECIPIENT_TON_ADDRESS}/events",
                params={"limit": 10},
                timeout=15
            )
            if resp.status_code != 200:
                raise HTTPException(500, "Ошибка TON API")
            
            data = resp.json()
            found = False
            for event in data.get("events", []):
                for action in event.get("actions", []):
                    if action.get("type") == "TonTransfer":
                        ton_transfer = action.get("TonTransfer", {})
                        amount_nano = ton_transfer.get("amount", 0)
                        value_ton = amount_nano / 1e9
                        if abs(value_ton - expected_ton) < 0.01:
                            found = True
                            break
                if found: break
            
            if not found:
                raise HTTPException(400, "Транзакция не найдена. Попробуйте через минуту.")
            
            c = conn()
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            c.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (gram_to_credit, uid))
            c.execute(
                "INSERT INTO operations(user_id, kind, description, amount, created_at) VALUES(?,?,?,?,?)",
                (uid, "TOPUP_TON", f"Покупка GRAM за {expected_ton} TON", gram_to_credit, now),
            )
            r = c.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
            c.commit()
            c.close()
            
            return {"ok": True, "balance": float(r["balance"] or 0), "credited": gram_to_credit}
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Ошибка проверки TON: {str(e)}")

class WalletData(BaseModel):
    wallet: str | None = None

@app.post("/api/wallet")
def save_wallet(p: WalletData, x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    c = conn()
    c.execute("UPDATE users SET ton_wallet=? WHERE user_id=?", (p.wallet, uid))
    c.commit()
    c.close()
    return {"ok": True}
