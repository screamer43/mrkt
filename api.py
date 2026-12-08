# [PATCHED:p06_topup]
# [PATCHED:p05_buy]
# [PATCHED:p04_ton_check]
# [PATCHED:p03_recipient]
# [PATCHED:p02_wal]
# [PATCHED:p01_api_consts]
import time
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
RECIPIENT_TON_ADDRESS = os.getenv("RECIPIENT_TON_ADDRESS", "UQA0Qwgqu95a2yOI6CC-lAPwSqKdeIWc6Tpzn79eYP01bI8b")
TONAPI = os.getenv("TONAPI", "https://tonapi.io/v2")

GRAM_PER_TON = float(os.getenv("GRAM_PER_TON", "100"))
TOPUP_AMOUNT = int(os.getenv("TOPUP_AMOUNT", "500"))
TOPUP_COOLDOWN = int(os.getenv("TOPUP_COOLDOWN", "0"))


def now():
    return int(time.time())


def balance_of(uid: int) -> float:
    row = conn.execute("SELECT balance FROM users WHERE user_id=?", (uid,)).fetchone()
    return (row[0] if row and row[0] is not None else 0)

PRODUCTS = [
    {"id": "durovscap-205", "name": "Durovs Cap", "slug": "durovscap", "number": 205, "price": 321.5},
    {"id": "santahat-16050", "name": "Santa Hat", "slug": "santahat", "number": 16050, "price": 38.0},
    {"id": "jellybunny-9145", "name": "Jelly Bunny", "slug": "jellybunny", "number": 9145, "price": 52.0},
    {"id": "durovscap-4468", "name": "Durovs Cap", "slug": "durovscap", "number": 4468, "price": 341.0},
    {"id": "durovscap-3457", "name": "Durovs Cap", "slug": "durovscap", "number": 3457, "price": 329.0},
    {"id": "plushpepe-123", "name": "Plush Pepe", "slug": "plushpepe", "number": 123, "price": 486.0},
    {"id": "durovscap-1792", "name": "Durovs Cap", "slug": "durovscap", "number": 1792, "price": 330.5},
    {"id": "jellybunny-33119", "name": "Jelly Bunny", "slug": "jellybunny", "number": 33119, "price": 32.5},
    {"id": "astralshard-218", "name": "Astral Shard", "slug": "astralshard", "number": 218, "price": 166.0},
    {"id": "lootbag-3258", "name": "Loot Bag", "slug": "lootbag", "number": 3258, "price": 91.5},
    {"id": "lootbag-6874", "name": "Loot Bag", "slug": "lootbag", "number": 6874, "price": 84.0},
    {"id": "jellybunny-29440", "name": "Jelly Bunny", "slug": "jellybunny", "number": 29440, "price": 47.5},
    {"id": "astralshard-2279", "name": "Astral Shard", "slug": "astralshard", "number": 2279, "price": 146.5},
    {"id": "plushpepe-654", "name": "Plush Pepe", "slug": "plushpepe", "number": 654, "price": 492.0},
    {"id": "preciouspeach-1394", "name": "Precious Peach", "slug": "preciouspeach", "number": 1394, "price": 190.0},
    {"id": "santahat-10190", "name": "Santa Hat", "slug": "santahat", "number": 10190, "price": 45.5},
    {"id": "jellybunny-22060", "name": "Jelly Bunny", "slug": "jellybunny", "number": 22060, "price": 44.5},
    {"id": "durovscap-760", "name": "Durovs Cap", "slug": "durovscap", "number": 760, "price": 338.0},
    {"id": "preciouspeach-397", "name": "Precious Peach", "slug": "preciouspeach", "number": 397, "price": 199.0},
    {"id": "scaredcat-13886", "name": "Scared Cat", "slug": "scaredcat", "number": 13886, "price": 151.0},
    {"id": "scaredcat-9892", "name": "Scared Cat", "slug": "scaredcat", "number": 9892, "price": 152.5},
    {"id": "santahat-2848", "name": "Santa Hat", "slug": "santahat", "number": 2848, "price": 48.5},
    {"id": "signetring-8786", "name": "Signet Ring", "slug": "signetring", "number": 8786, "price": 76.0},
    {"id": "durovscap-3101", "name": "Durovs Cap", "slug": "durovscap", "number": 3101, "price": 330.5},
    {"id": "durovscap-2402", "name": "Durovs Cap", "slug": "durovscap", "number": 2402, "price": 327.5},
    {"id": "astralshard-2963", "name": "Astral Shard", "slug": "astralshard", "number": 2963, "price": 152.5},
    {"id": "astralshard-1576", "name": "Astral Shard", "slug": "astralshard", "number": 1576, "price": 163.0},
    {"id": "durovscap-376", "name": "Durovs Cap", "slug": "durovscap", "number": 376, "price": 323.0},
    {"id": "jellybunny-18966", "name": "Jelly Bunny", "slug": "jellybunny", "number": 18966, "price": 44.5},
    {"id": "durovscap-1908", "name": "Durovs Cap", "slug": "durovscap", "number": 1908, "price": 326.0},
    {"id": "durovscap-3114", "name": "Durovs Cap", "slug": "durovscap", "number": 3114, "price": 324.5},
    {"id": "santahat-29715", "name": "Santa Hat", "slug": "santahat", "number": 29715, "price": 59.0},
    {"id": "scaredcat-2665", "name": "Scared Cat", "slug": "scaredcat", "number": 2665, "price": 149.5},
    {"id": "scaredcat-5821", "name": "Scared Cat", "slug": "scaredcat", "number": 5821, "price": 140.5},
    {"id": "jellybunny-43921", "name": "Jelly Bunny", "slug": "jellybunny", "number": 43921, "price": 43.0},
    {"id": "santahat-45995", "name": "Santa Hat", "slug": "santahat", "number": 45995, "price": 50.0},
    {"id": "durovscap-1402", "name": "Durovs Cap", "slug": "durovscap", "number": 1402, "price": 332.0},
    {"id": "lootbag-4011", "name": "Loot Bag", "slug": "lootbag", "number": 4011, "price": 99.0},
    {"id": "homemadecake-121179", "name": "Homemade Cake", "slug": "homemadecake", "number": 121179, "price": 22.5},
    {"id": "preciouspeach-1106", "name": "Precious Peach", "slug": "preciouspeach", "number": 1106, "price": 191.5},
    {"id": "lootbag-3599", "name": "Loot Bag", "slug": "lootbag", "number": 3599, "price": 93.0},
    {"id": "scaredcat-13810", "name": "Scared Cat", "slug": "scaredcat", "number": 13810, "price": 139.0},
    {"id": "plushpepe-939", "name": "Plush Pepe", "slug": "plushpepe", "number": 939, "price": 486.0},
    {"id": "plushpepe-1293", "name": "Plush Pepe", "slug": "plushpepe", "number": 1293, "price": 481.5},
    {"id": "preciouspeach-1097", "name": "Precious Peach", "slug": "preciouspeach", "number": 1097, "price": 203.5},
    {"id": "durovscap-1729", "name": "Durovs Cap", "slug": "durovscap", "number": 1729, "price": 338.0},
    {"id": "astralshard-2578", "name": "Astral Shard", "slug": "astralshard", "number": 2578, "price": 161.5},
    {"id": "jellybunny-42955", "name": "Jelly Bunny", "slug": "jellybunny", "number": 42955, "price": 47.5},
    {"id": "signetring-6483", "name": "Signet Ring", "slug": "signetring", "number": 6483, "price": 64.0},
    {"id": "signetring-2341", "name": "Signet Ring", "slug": "signetring", "number": 2341, "price": 73.0},
    {"id": "santahat-9151", "name": "Santa Hat", "slug": "santahat", "number": 9151, "price": 42.5},
    {"id": "jellybunny-48824", "name": "Jelly Bunny", "slug": "jellybunny", "number": 48824, "price": 28.0},
    {"id": "lootbag-8831", "name": "Loot Bag", "slug": "lootbag", "number": 8831, "price": 87.0},
    {"id": "santahat-48957", "name": "Santa Hat", "slug": "santahat", "number": 48957, "price": 56.0},
    {"id": "astralshard-3510", "name": "Astral Shard", "slug": "astralshard", "number": 3510, "price": 157.0},
    {"id": "astralshard-3272", "name": "Astral Shard", "slug": "astralshard", "number": 3272, "price": 157.0},
    {"id": "scaredcat-3594", "name": "Scared Cat", "slug": "scaredcat", "number": 3594, "price": 140.5},
    {"id": "homemadecake-133570", "name": "Homemade Cake", "slug": "homemadecake", "number": 133570, "price": 19.5},
    {"id": "signetring-1490", "name": "Signet Ring", "slug": "signetring", "number": 1490, "price": 71.5},
    {"id": "plushpepe-450", "name": "Plush Pepe", "slug": "plushpepe", "number": 450, "price": 492.0},
    {"id": "homemadecake-164482", "name": "Homemade Cake", "slug": "homemadecake", "number": 164482, "price": 28.5},
    {"id": "homemadecake-178385", "name": "Homemade Cake", "slug": "homemadecake", "number": 178385, "price": 24.0},
    {"id": "preciouspeach-2443", "name": "Precious Peach", "slug": "preciouspeach", "number": 2443, "price": 208.0},
    {"id": "durovscap-3153", "name": "Durovs Cap", "slug": "durovscap", "number": 3153, "price": 332.0},
    {"id": "preciouspeach-2441", "name": "Precious Peach", "slug": "preciouspeach", "number": 2441, "price": 205.0},
    {"id": "signetring-8670", "name": "Signet Ring", "slug": "signetring", "number": 8670, "price": 55.0},
    {"id": "santahat-36257", "name": "Santa Hat", "slug": "santahat", "number": 36257, "price": 54.5},
    {"id": "plushpepe-2787", "name": "Plush Pepe", "slug": "plushpepe", "number": 2787, "price": 504.0},
    {"id": "durovscap-4399", "name": "Durovs Cap", "slug": "durovscap", "number": 4399, "price": 339.5},
    {"id": "santahat-42007", "name": "Santa Hat", "slug": "santahat", "number": 42007, "price": 35.0},
    {"id": "scaredcat-1828", "name": "Scared Cat", "slug": "scaredcat", "number": 1828, "price": 143.5},
    {"id": "santahat-28493", "name": "Santa Hat", "slug": "santahat", "number": 28493, "price": 36.5},
    {"id": "homemadecake-118941", "name": "Homemade Cake", "slug": "homemadecake", "number": 118941, "price": 31.5},
    {"id": "plushpepe-1079", "name": "Plush Pepe", "slug": "plushpepe", "number": 1079, "price": 492.0},
    {"id": "lootbag-2928", "name": "Loot Bag", "slug": "lootbag", "number": 2928, "price": 81.0},
    {"id": "lootbag-1744", "name": "Loot Bag", "slug": "lootbag", "number": 1744, "price": 90.0},
    {"id": "santahat-41875", "name": "Santa Hat", "slug": "santahat", "number": 41875, "price": 41.0},
    {"id": "lootbag-9978", "name": "Loot Bag", "slug": "lootbag", "number": 9978, "price": 99.0},
    {"id": "jellybunny-10017", "name": "Jelly Bunny", "slug": "jellybunny", "number": 10017, "price": 34.0},
    {"id": "scaredcat-12493", "name": "Scared Cat", "slug": "scaredcat", "number": 12493, "price": 152.5},
    {"id": "homemadecake-141395", "name": "Homemade Cake", "slug": "homemadecake", "number": 141395, "price": 27.0},
    {"id": "lootbag-10", "name": "Loot Bag", "slug": "lootbag", "number": 10, "price": 90.0},
    {"id": "astralshard-2656", "name": "Astral Shard", "slug": "astralshard", "number": 2656, "price": 151.0},
    {"id": "signetring-320", "name": "Signet Ring", "slug": "signetring", "number": 320, "price": 76.0},
    {"id": "durovscap-2974", "name": "Durovs Cap", "slug": "durovscap", "number": 2974, "price": 344.0},
    {"id": "santahat-15693", "name": "Santa Hat", "slug": "santahat", "number": 15693, "price": 38.0},
    {"id": "plushpepe-987", "name": "Plush Pepe", "slug": "plushpepe", "number": 987, "price": 481.5},
    {"id": "astralshard-646", "name": "Astral Shard", "slug": "astralshard", "number": 646, "price": 145.0},
    {"id": "durovscap-3982", "name": "Durovs Cap", "slug": "durovscap", "number": 3982, "price": 326.0},
    {"id": "durovscap-4364", "name": "Durovs Cap", "slug": "durovscap", "number": 4364, "price": 338.0},
    {"id": "homemadecake-33658", "name": "Homemade Cake", "slug": "homemadecake", "number": 33658, "price": 40.5},
    {"id": "signetring-9008", "name": "Signet Ring", "slug": "signetring", "number": 9008, "price": 77.5},
    {"id": "homemadecake-69484", "name": "Homemade Cake", "slug": "homemadecake", "number": 69484, "price": 25.5},
    {"id": "lootbag-9939", "name": "Loot Bag", "slug": "lootbag", "number": 9939, "price": 91.5},
    {"id": "preciouspeach-868", "name": "Precious Peach", "slug": "preciouspeach", "number": 868, "price": 191.5},
    {"id": "lootbag-3296", "name": "Loot Bag", "slug": "lootbag", "number": 3296, "price": 97.5},
    {"id": "santahat-26149", "name": "Santa Hat", "slug": "santahat", "number": 26149, "price": 39.5},
    {"id": "scaredcat-7178", "name": "Scared Cat", "slug": "scaredcat", "number": 7178, "price": 136.0},
    {"id": "lootbag-7398", "name": "Loot Bag", "slug": "lootbag", "number": 7398, "price": 79.5},
    {"id": "durovscap-2031", "name": "Durovs Cap", "slug": "durovscap", "number": 2031, "price": 332.0},
    {"id": "jellybunny-4197", "name": "Jelly Bunny", "slug": "jellybunny", "number": 4197, "price": 50.5},
    {"id": "scaredcat-345", "name": "Scared Cat", "slug": "scaredcat", "number": 345, "price": 137.5},
    {"id": "astralshard-4538", "name": "Astral Shard", "slug": "astralshard", "number": 4538, "price": 169.0},
    {"id": "jellybunny-38565", "name": "Jelly Bunny", "slug": "jellybunny", "number": 38565, "price": 41.5},
    {"id": "jellybunny-472", "name": "Jelly Bunny", "slug": "jellybunny", "number": 472, "price": 47.5},
    {"id": "durovscap-483", "name": "Durovs Cap", "slug": "durovscap", "number": 483, "price": 330.5},
    {"id": "jellybunny-4418", "name": "Jelly Bunny", "slug": "jellybunny", "number": 4418, "price": 50.5},
    {"id": "plushpepe-1354", "name": "Plush Pepe", "slug": "plushpepe", "number": 1354, "price": 496.5},
    {"id": "durovscap-4212", "name": "Durovs Cap", "slug": "durovscap", "number": 4212, "price": 339.5},
    {"id": "jellybunny-18251", "name": "Jelly Bunny", "slug": "jellybunny", "number": 18251, "price": 43.0},
    {"id": "signetring-3511", "name": "Signet Ring", "slug": "signetring", "number": 3511, "price": 68.5},
    {"id": "lootbag-2168", "name": "Loot Bag", "slug": "lootbag", "number": 2168, "price": 88.5},
    {"id": "astralshard-4721", "name": "Astral Shard", "slug": "astralshard", "number": 4721, "price": 163.0},
    {"id": "signetring-3982", "name": "Signet Ring", "slug": "signetring", "number": 3982, "price": 61.0},
    {"id": "signetring-13231", "name": "Signet Ring", "slug": "signetring", "number": 13231, "price": 62.5},
    {"id": "preciouspeach-780", "name": "Precious Peach", "slug": "preciouspeach", "number": 780, "price": 212.5},
    {"id": "durovscap-795", "name": "Durovs Cap", "slug": "durovscap", "number": 795, "price": 339.5},
    {"id": "preciouspeach-1452", "name": "Precious Peach", "slug": "preciouspeach", "number": 1452, "price": 200.5},
    {"id": "preciouspeach-1684", "name": "Precious Peach", "slug": "preciouspeach", "number": 1684, "price": 191.5},
    {"id": "signetring-14154", "name": "Signet Ring", "slug": "signetring", "number": 14154, "price": 70.0},
    {"id": "plushpepe-2759", "name": "Plush Pepe", "slug": "plushpepe", "number": 2759, "price": 487.5},
    {"id": "durovscap-497", "name": "Durovs Cap", "slug": "durovscap", "number": 497, "price": 326.0},
    {"id": "preciouspeach-2983", "name": "Precious Peach", "slug": "preciouspeach", "number": 2983, "price": 202.0},
    {"id": "scaredcat-13117", "name": "Scared Cat", "slug": "scaredcat", "number": 13117, "price": 145.0},
    {"id": "durovscap-2037", "name": "Durovs Cap", "slug": "durovscap", "number": 2037, "price": 341.0},
    {"id": "jellybunny-12466", "name": "Jelly Bunny", "slug": "jellybunny", "number": 12466, "price": 35.5},
    {"id": "lootbag-7351", "name": "Loot Bag", "slug": "lootbag", "number": 7351, "price": 85.5},
    {"id": "homemadecake-110594", "name": "Homemade Cake", "slug": "homemadecake", "number": 110594, "price": 31.5},
    {"id": "homemadecake-73019", "name": "Homemade Cake", "slug": "homemadecake", "number": 73019, "price": 24.0},
    {"id": "signetring-4093", "name": "Signet Ring", "slug": "signetring", "number": 4093, "price": 74.5},
    {"id": "durovscap-3631", "name": "Durovs Cap", "slug": "durovscap", "number": 3631, "price": 335.0},
    {"id": "lootbag-1605", "name": "Loot Bag", "slug": "lootbag", "number": 1605, "price": 85.5},
    {"id": "plushpepe-2672", "name": "Plush Pepe", "slug": "plushpepe", "number": 2672, "price": 484.5},
    {"id": "lootbag-242", "name": "Loot Bag", "slug": "lootbag", "number": 242, "price": 81.0},
    {"id": "durovscap-1937", "name": "Durovs Cap", "slug": "durovscap", "number": 1937, "price": 344.0},
    {"id": "homemadecake-106540", "name": "Homemade Cake", "slug": "homemadecake", "number": 106540, "price": 19.5},
    {"id": "signetring-7887", "name": "Signet Ring", "slug": "signetring", "number": 7887, "price": 79.0},
    {"id": "jellybunny-26283", "name": "Jelly Bunny", "slug": "jellybunny", "number": 26283, "price": 29.5},
    {"id": "plushpepe-675", "name": "Plush Pepe", "slug": "plushpepe", "number": 675, "price": 498.0},
    {"id": "preciouspeach-9", "name": "Precious Peach", "slug": "preciouspeach", "number": 9, "price": 203.5},
    {"id": "preciouspeach-1087", "name": "Precious Peach", "slug": "preciouspeach", "number": 1087, "price": 214.0},
    {"id": "signetring-4674", "name": "Signet Ring", "slug": "signetring", "number": 4674, "price": 79.0},
    {"id": "preciouspeach-2854", "name": "Precious Peach", "slug": "preciouspeach", "number": 2854, "price": 212.5},
    {"id": "lootbag-7974", "name": "Loot Bag", "slug": "lootbag", "number": 7974, "price": 76.5},
    {"id": "homemadecake-49781", "name": "Homemade Cake", "slug": "homemadecake", "number": 49781, "price": 25.5},
    {"id": "santahat-14268", "name": "Santa Hat", "slug": "santahat", "number": 14268, "price": 42.5},
    {"id": "plushpepe-2373", "name": "Plush Pepe", "slug": "plushpepe", "number": 2373, "price": 495.0},
    {"id": "lootbag-999", "name": "Loot Bag", "slug": "lootbag", "number": 999, "price": 94.5},
    {"id": "scaredcat-937", "name": "Scared Cat", "slug": "scaredcat", "number": 937, "price": 133.0},
    {"id": "plushpepe-2393", "name": "Plush Pepe", "slug": "plushpepe", "number": 2393, "price": 499.5},
    {"id": "signetring-8239", "name": "Signet Ring", "slug": "signetring", "number": 8239, "price": 71.5},
    {"id": "lootbag-2580", "name": "Loot Bag", "slug": "lootbag", "number": 2580, "price": 94.5},
    {"id": "plushpepe-2081", "name": "Plush Pepe", "slug": "plushpepe", "number": 2081, "price": 490.5},
    {"id": "durovscap-1523", "name": "Durovs Cap", "slug": "durovscap", "number": 1523, "price": 335.0},
    {"id": "durovscap-557", "name": "Durovs Cap", "slug": "durovscap", "number": 557, "price": 339.5},
    {"id": "jellybunny-26462", "name": "Jelly Bunny", "slug": "jellybunny", "number": 26462, "price": 43.0},
    {"id": "durovscap-2017", "name": "Durovs Cap", "slug": "durovscap", "number": 2017, "price": 336.5},
    {"id": "astralshard-4871", "name": "Astral Shard", "slug": "astralshard", "number": 4871, "price": 158.5},
    {"id": "plushpepe-2537", "name": "Plush Pepe", "slug": "plushpepe", "number": 2537, "price": 486.0},
    {"id": "durovscap-3435", "name": "Durovs Cap", "slug": "durovscap", "number": 3435, "price": 321.5},
    {"id": "astralshard-4631", "name": "Astral Shard", "slug": "astralshard", "number": 4631, "price": 155.5},
    {"id": "lootbag-5184", "name": "Loot Bag", "slug": "lootbag", "number": 5184, "price": 99.0},
    {"id": "santahat-13387", "name": "Santa Hat", "slug": "santahat", "number": 13387, "price": 47.0},
    {"id": "scaredcat-3911", "name": "Scared Cat", "slug": "scaredcat", "number": 3911, "price": 131.5},
    {"id": "santahat-25939", "name": "Santa Hat", "slug": "santahat", "number": 25939, "price": 56.0},
    {"id": "homemadecake-176080", "name": "Homemade Cake", "slug": "homemadecake", "number": 176080, "price": 34.5},
    {"id": "santahat-29965", "name": "Santa Hat", "slug": "santahat", "number": 29965, "price": 51.5},
    {"id": "scaredcat-12319", "name": "Scared Cat", "slug": "scaredcat", "number": 12319, "price": 146.5},
    {"id": "durovscap-77", "name": "Durovs Cap", "slug": "durovscap", "number": 77, "price": 333.5},
    {"id": "signetring-10178", "name": "Signet Ring", "slug": "signetring", "number": 10178, "price": 73.0},
    {"id": "astralshard-820", "name": "Astral Shard", "slug": "astralshard", "number": 820, "price": 151.0},
    {"id": "durovscap-4405", "name": "Durovs Cap", "slug": "durovscap", "number": 4405, "price": 323.0},
    {"id": "jellybunny-33154", "name": "Jelly Bunny", "slug": "jellybunny", "number": 33154, "price": 34.0},
    {"id": "santahat-8681", "name": "Santa Hat", "slug": "santahat", "number": 8681, "price": 51.5},
    {"id": "scaredcat-14433", "name": "Scared Cat", "slug": "scaredcat", "number": 14433, "price": 130.0},
    {"id": "durovscap-2002", "name": "Durovs Cap", "slug": "durovscap", "number": 2002, "price": 339.5},
    {"id": "scaredcat-4670", "name": "Scared Cat", "slug": "scaredcat", "number": 4670, "price": 148.0},
    {"id": "homemadecake-114868", "name": "Homemade Cake", "slug": "homemadecake", "number": 114868, "price": 42.0},
    {"id": "lootbag-4957", "name": "Loot Bag", "slug": "lootbag", "number": 4957, "price": 90.0},
    {"id": "astralshard-4334", "name": "Astral Shard", "slug": "astralshard", "number": 4334, "price": 169.0},
    {"id": "plushpepe-2736", "name": "Plush Pepe", "slug": "plushpepe", "number": 2736, "price": 504.0},
    {"id": "lootbag-4906", "name": "Loot Bag", "slug": "lootbag", "number": 4906, "price": 90.0},
    {"id": "durovscap-1101", "name": "Durovs Cap", "slug": "durovscap", "number": 1101, "price": 339.5},
    {"id": "santahat-7565", "name": "Santa Hat", "slug": "santahat", "number": 7565, "price": 35.0},
    {"id": "durovscap-1274", "name": "Durovs Cap", "slug": "durovscap", "number": 1274, "price": 344.0},
    {"id": "santahat-18466", "name": "Santa Hat", "slug": "santahat", "number": 18466, "price": 41.0},
    {"id": "astralshard-1726", "name": "Astral Shard", "slug": "astralshard", "number": 1726, "price": 158.5},
    {"id": "scaredcat-3336", "name": "Scared Cat", "slug": "scaredcat", "number": 3336, "price": 136.0},
    {"id": "santahat-33123", "name": "Santa Hat", "slug": "santahat", "number": 33123, "price": 45.5},
    {"id": "signetring-4115", "name": "Signet Ring", "slug": "signetring", "number": 4115, "price": 56.5},
    {"id": "plushpepe-379", "name": "Plush Pepe", "slug": "plushpepe", "number": 379, "price": 487.5},
    {"id": "preciouspeach-1134", "name": "Precious Peach", "slug": "preciouspeach", "number": 1134, "price": 208.0},
    {"id": "plushpepe-15", "name": "Plush Pepe", "slug": "plushpepe", "number": 15, "price": 502.5},
    {"id": "scaredcat-12635", "name": "Scared Cat", "slug": "scaredcat", "number": 12635, "price": 136.0},
    {"id": "homemadecake-167016", "name": "Homemade Cake", "slug": "homemadecake", "number": 167016, "price": 30.0},
    {"id": "santahat-10590", "name": "Santa Hat", "slug": "santahat", "number": 10590, "price": 59.0},
    {"id": "signetring-9039", "name": "Signet Ring", "slug": "signetring", "number": 9039, "price": 73.0},
    {"id": "preciouspeach-2298", "name": "Precious Peach", "slug": "preciouspeach", "number": 2298, "price": 194.5},
    {"id": "plushpepe-459", "name": "Plush Pepe", "slug": "plushpepe", "number": 459, "price": 480.0},
    {"id": "durovscap-1222", "name": "Durovs Cap", "slug": "durovscap", "number": 1222, "price": 342.5},
    {"id": "swisswatch-1309", "name": "Swiss Watch", "slug": "swisswatch", "number": 1309, "price": 159.7},
    {"id": "starnotepad-841", "name": "Star Notepad", "slug": "starnotepad", "number": 841, "price": 62.0},
    {"id": "skullflower-4560", "name": "Skull Flower", "slug": "skullflower", "number": 4560, "price": 44.5},
    {"id": "magicpotion-2244", "name": "Magic Potion", "slug": "magicpotion", "number": 2244, "price": 82.6},
    {"id": "witchhat-4805", "name": "Witch Hat", "slug": "witchhat", "number": 4805, "price": 21.4},
    {"id": "plushpepe-1258", "name": "Plush Pepe", "slug": "plushpepe", "number": 1258, "price": 400.7},
    {"id": "voodoodoll-804", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 804, "price": 64.5},
    {"id": "witchhat-5566", "name": "Witch Hat", "slug": "witchhat", "number": 5566, "price": 20.1},
    {"id": "victorymedal-2061", "name": "Victory Medal", "slug": "victorymedal", "number": 2061, "price": 18.4},
    {"id": "minioscar-1542", "name": "Mini Oscar", "slug": "minioscar", "number": 1542, "price": 124.2},
    {"id": "starnotepad-626", "name": "Star Notepad", "slug": "starnotepad", "number": 626, "price": 58.2},
    {"id": "scaredcat-2284", "name": "Scared Cat", "slug": "scaredcat", "number": 2284, "price": 139.9},
    {"id": "voodoodoll-3748", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 3748, "price": 55.2},
    {"id": "magicpotion-1266", "name": "Magic Potion", "slug": "magicpotion", "number": 1266, "price": 56.1},
    {"id": "minioscar-1490", "name": "Mini Oscar", "slug": "minioscar", "number": 1490, "price": 99.4},
    {"id": "scaredcat-1634", "name": "Scared Cat", "slug": "scaredcat", "number": 1634, "price": 161.9},
    {"id": "iongem-2042", "name": "Ion Gem", "slug": "iongem", "number": 2042, "price": 218.2},
    {"id": "freshsocks-4149", "name": "Fresh Socks", "slug": "freshsocks", "number": 4149, "price": 13.8},
    {"id": "skullflower-4023", "name": "Skull Flower", "slug": "skullflower", "number": 4023, "price": 44.1},
    {"id": "starnotepad-2119", "name": "Star Notepad", "slug": "starnotepad", "number": 2119, "price": 61.1},
    {"id": "magicpotion-3794", "name": "Magic Potion", "slug": "magicpotion", "number": 3794, "price": 87.2},
    {"id": "starnotepad-4244", "name": "Star Notepad", "slug": "starnotepad", "number": 4244, "price": 60.1},
    {"id": "magicpotion-920", "name": "Magic Potion", "slug": "magicpotion", "number": 920, "price": 80.1},
    {"id": "durovscap-2144", "name": "Durov's Cap", "slug": "durovscap", "number": 2144, "price": 401.0},
    {"id": "swisswatch-2939", "name": "Swiss Watch", "slug": "swisswatch", "number": 2939, "price": 168.4},
    {"id": "witchhat-1167", "name": "Witch Hat", "slug": "witchhat", "number": 1167, "price": 21.8},
    {"id": "perfumebottle-3481", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 3481, "price": 109.9},
    {"id": "moonpendant-5524", "name": "Moon Pendant", "slug": "moonpendant", "number": 5524, "price": 16.3},
    {"id": "iongem-1029", "name": "Ion Gem", "slug": "iongem", "number": 1029, "price": 192.1},
    {"id": "voodoodoll-4491", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 4491, "price": 75.0},
    {"id": "starnotepad-3924", "name": "Star Notepad", "slug": "starnotepad", "number": 3924, "price": 60.1},
    {"id": "victorymedal-3548", "name": "Victory Medal", "slug": "victorymedal", "number": 3548, "price": 17.1},
    {"id": "toybear-76", "name": "Toy Bear", "slug": "toybear", "number": 76, "price": 45.1},
    {"id": "skullflower-3754", "name": "Skull Flower", "slug": "skullflower", "number": 3754, "price": 52.6},
    {"id": "witchhat-2949", "name": "Witch Hat", "slug": "witchhat", "number": 2949, "price": 26.2},
    {"id": "toybear-3978", "name": "Toy Bear", "slug": "toybear", "number": 3978, "price": 56.3},
    {"id": "witchhat-3558", "name": "Witch Hat", "slug": "witchhat", "number": 3558, "price": 22.6},
    {"id": "durovscap-1189", "name": "Durov's Cap", "slug": "durovscap", "number": 1189, "price": 312.6},
    {"id": "swisswatch-1796", "name": "Swiss Watch", "slug": "swisswatch", "number": 1796, "price": 173.2},
    {"id": "starnotepad-2121", "name": "Star Notepad", "slug": "starnotepad", "number": 2121, "price": 51.7},
    {"id": "heartlocket-872", "name": "Heart Locket", "slug": "heartlocket", "number": 872, "price": 260.6},
    {"id": "witchhat-527", "name": "Witch Hat", "slug": "witchhat", "number": 527, "price": 23.5},
    {"id": "witchhat-3033", "name": "Witch Hat", "slug": "witchhat", "number": 3033, "price": 18.0},
    {"id": "freshsocks-1199", "name": "Fresh Socks", "slug": "freshsocks", "number": 1199, "price": 11.8},
    {"id": "plushpepe-189", "name": "Plush Pepe", "slug": "plushpepe", "number": 189, "price": 382.5},
    {"id": "magicpotion-2239", "name": "Magic Potion", "slug": "magicpotion", "number": 2239, "price": 85.5},
    {"id": "scaredcat-2500", "name": "Scared Cat", "slug": "scaredcat", "number": 2500, "price": 155.9},
    {"id": "perfumebottle-495", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 495, "price": 98.6},
    {"id": "iongem-1100", "name": "Ion Gem", "slug": "iongem", "number": 1100, "price": 201.3},
    {"id": "minioscar-634", "name": "Mini Oscar", "slug": "minioscar", "number": 634, "price": 78.4},
    {"id": "magicpotion-2353", "name": "Magic Potion", "slug": "magicpotion", "number": 2353, "price": 80.3},
    {"id": "witchhat-5651", "name": "Witch Hat", "slug": "witchhat", "number": 5651, "price": 24.2},
    {"id": "preciouspeach-2236", "name": "Precious Peach", "slug": "preciouspeach", "number": 2236, "price": 173.1},
    {"id": "magicpotion-538", "name": "Magic Potion", "slug": "magicpotion", "number": 538, "price": 86.4},
    {"id": "starnotepad-2382", "name": "Star Notepad", "slug": "starnotepad", "number": 2382, "price": 42.8},
    {"id": "heartlocket-278", "name": "Heart Locket", "slug": "heartlocket", "number": 278, "price": 254.6},
    {"id": "magicpotion-1254", "name": "Magic Potion", "slug": "magicpotion", "number": 1254, "price": 71.8},
    {"id": "victorymedal-1217", "name": "Victory Medal", "slug": "victorymedal", "number": 1217, "price": 20.0},
    {"id": "astralshard-1541", "name": "Astral Shard", "slug": "astralshard", "number": 1541, "price": 115.7},
    {"id": "swisswatch-1595", "name": "Swiss Watch", "slug": "swisswatch", "number": 1595, "price": 187.6},
    {"id": "durovscap-1422", "name": "Durov's Cap", "slug": "durovscap", "number": 1422, "price": 363.7},
    {"id": "plushpepe-53", "name": "Plush Pepe", "slug": "plushpepe", "number": 53, "price": 497.3},
    {"id": "diamondring-5594", "name": "Diamond Ring", "slug": "diamondring", "number": 5594, "price": 38.1},
    {"id": "diamondring-995", "name": "Diamond Ring", "slug": "diamondring", "number": 995, "price": 41.8},
    {"id": "moonpendant-4683", "name": "Moon Pendant", "slug": "moonpendant", "number": 4683, "price": 17.4},
    {"id": "heartlocket-316", "name": "Heart Locket", "slug": "heartlocket", "number": 316, "price": 234.9},
    {"id": "astralshard-1777", "name": "Astral Shard", "slug": "astralshard", "number": 1777, "price": 156.8},
    {"id": "moonpendant-4901", "name": "Moon Pendant", "slug": "moonpendant", "number": 4901, "price": 14.5},
    {"id": "scaredcat-2242", "name": "Scared Cat", "slug": "scaredcat", "number": 2242, "price": 131.2},
    {"id": "astralshard-2652", "name": "Astral Shard", "slug": "astralshard", "number": 2652, "price": 176.9},
    {"id": "durovscap-2232", "name": "Durov's Cap", "slug": "durovscap", "number": 2232, "price": 407.8},
    {"id": "durovscap-1851", "name": "Durov's Cap", "slug": "durovscap", "number": 1851, "price": 398.1},
    {"id": "astralshard-1982", "name": "Astral Shard", "slug": "astralshard", "number": 1982, "price": 162.7},
    {"id": "plushpepe-265", "name": "Plush Pepe", "slug": "plushpepe", "number": 265, "price": 527.8},
    {"id": "astralshard-2118", "name": "Astral Shard", "slug": "astralshard", "number": 2118, "price": 175.1},
    {"id": "preciouspeach-657", "name": "Precious Peach", "slug": "preciouspeach", "number": 657, "price": 212.5},
    {"id": "heartlocket-799", "name": "Heart Locket", "slug": "heartlocket", "number": 799, "price": 202.2},
    {"id": "iongem-1697", "name": "Ion Gem", "slug": "iongem", "number": 1697, "price": 218.3},
    {"id": "victorymedal-2498", "name": "Victory Medal", "slug": "victorymedal", "number": 2498, "price": 17.0},
    {"id": "heartlocket-540", "name": "Heart Locket", "slug": "heartlocket", "number": 540, "price": 221.8},
    {"id": "freshsocks-2357", "name": "Fresh Socks", "slug": "freshsocks", "number": 2357, "price": 11.9},
    {"id": "diamondring-4255", "name": "Diamond Ring", "slug": "diamondring", "number": 4255, "price": 41.5},
    {"id": "swisswatch-2160", "name": "Swiss Watch", "slug": "swisswatch", "number": 2160, "price": 181.0},
    {"id": "toybear-775", "name": "Toy Bear", "slug": "toybear", "number": 775, "price": 66.2},
    {"id": "perfumebottle-21", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 21, "price": 112.8},
    {"id": "moonpendant-5290", "name": "Moon Pendant", "slug": "moonpendant", "number": 5290, "price": 15.2},
    {"id": "iongem-748", "name": "Ion Gem", "slug": "iongem", "number": 748, "price": 226.2},
    {"id": "minioscar-643", "name": "Mini Oscar", "slug": "minioscar", "number": 643, "price": 94.4},
    {"id": "magicpotion-3244", "name": "Magic Potion", "slug": "magicpotion", "number": 3244, "price": 72.7},
    {"id": "swisswatch-2543", "name": "Swiss Watch", "slug": "swisswatch", "number": 2543, "price": 175.2},
    {"id": "iongem-2327", "name": "Ion Gem", "slug": "iongem", "number": 2327, "price": 206.6},
    {"id": "magicpotion-1208", "name": "Magic Potion", "slug": "magicpotion", "number": 1208, "price": 73.5},
    {"id": "iongem-544", "name": "Ion Gem", "slug": "iongem", "number": 544, "price": 153.1},
    {"id": "toybear-790", "name": "Toy Bear", "slug": "toybear", "number": 790, "price": 69.0},
    {"id": "heartlocket-218", "name": "Heart Locket", "slug": "heartlocket", "number": 218, "price": 244.4},
    {"id": "minioscar-2959", "name": "Mini Oscar", "slug": "minioscar", "number": 2959, "price": 115.1},
    {"id": "swisswatch-2076", "name": "Swiss Watch", "slug": "swisswatch", "number": 2076, "price": 146.0},
    {"id": "magicpotion-3430", "name": "Magic Potion", "slug": "magicpotion", "number": 3430, "price": 57.3},
    {"id": "diamondring-1323", "name": "Diamond Ring", "slug": "diamondring", "number": 1323, "price": 37.3},
    {"id": "scaredcat-57", "name": "Scared Cat", "slug": "scaredcat", "number": 57, "price": 132.0},
    {"id": "toybear-3396", "name": "Toy Bear", "slug": "toybear", "number": 3396, "price": 69.3},
    {"id": "durovscap-396", "name": "Durov's Cap", "slug": "durovscap", "number": 396, "price": 300.0},
    {"id": "voodoodoll-1008", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 1008, "price": 53.8},
    {"id": "iongem-2362", "name": "Ion Gem", "slug": "iongem", "number": 2362, "price": 228.5},
    {"id": "minioscar-1291", "name": "Mini Oscar", "slug": "minioscar", "number": 1291, "price": 114.1},
    {"id": "skullflower-312", "name": "Skull Flower", "slug": "skullflower", "number": 312, "price": 55.1},
    {"id": "diamondring-4979", "name": "Diamond Ring", "slug": "diamondring", "number": 4979, "price": 36.4},
    {"id": "moonpendant-3491", "name": "Moon Pendant", "slug": "moonpendant", "number": 3491, "price": 20.1},
    {"id": "swisswatch-2812", "name": "Swiss Watch", "slug": "swisswatch", "number": 2812, "price": 150.4},
    {"id": "starnotepad-2061", "name": "Star Notepad", "slug": "starnotepad", "number": 2061, "price": 50.1},
    {"id": "minioscar-237", "name": "Mini Oscar", "slug": "minioscar", "number": 237, "price": 112.0},
    {"id": "freshsocks-194", "name": "Fresh Socks", "slug": "freshsocks", "number": 194, "price": 10.9},
    {"id": "diamondring-2373", "name": "Diamond Ring", "slug": "diamondring", "number": 2373, "price": 46.1},
    {"id": "swisswatch-1217", "name": "Swiss Watch", "slug": "swisswatch", "number": 1217, "price": 178.9},
    {"id": "diamondring-4798", "name": "Diamond Ring", "slug": "diamondring", "number": 4798, "price": 49.5},
    {"id": "iongem-1403", "name": "Ion Gem", "slug": "iongem", "number": 1403, "price": 161.3},
    {"id": "durovscap-462", "name": "Durov's Cap", "slug": "durovscap", "number": 462, "price": 288.6},
    {"id": "swisswatch-485", "name": "Swiss Watch", "slug": "swisswatch", "number": 485, "price": 126.0},
    {"id": "starnotepad-2901", "name": "Star Notepad", "slug": "starnotepad", "number": 2901, "price": 55.1},
    {"id": "voodoodoll-236", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 236, "price": 63.7},
    {"id": "preciouspeach-1459", "name": "Precious Peach", "slug": "preciouspeach", "number": 1459, "price": 190.4},
    {"id": "victorymedal-1961", "name": "Victory Medal", "slug": "victorymedal", "number": 1961, "price": 22.3},
    {"id": "perfumebottle-3175", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 3175, "price": 77.6},
    {"id": "iongem-117", "name": "Ion Gem", "slug": "iongem", "number": 117, "price": 200.7},
    {"id": "iongem-2273", "name": "Ion Gem", "slug": "iongem", "number": 2273, "price": 178.2},
    {"id": "toybear-1210", "name": "Toy Bear", "slug": "toybear", "number": 1210, "price": 50.1},
    {"id": "plushpepe-567", "name": "Plush Pepe", "slug": "plushpepe", "number": 567, "price": 504.3},
    {"id": "freshsocks-2162", "name": "Fresh Socks", "slug": "freshsocks", "number": 2162, "price": 14.6},
    {"id": "preciouspeach-2432", "name": "Precious Peach", "slug": "preciouspeach", "number": 2432, "price": 161.1},
    {"id": "heartlocket-1133", "name": "Heart Locket", "slug": "heartlocket", "number": 1133, "price": 178.1},
    {"id": "starnotepad-2173", "name": "Star Notepad", "slug": "starnotepad", "number": 2173, "price": 49.0},
    {"id": "starnotepad-2601", "name": "Star Notepad", "slug": "starnotepad", "number": 2601, "price": 42.2},
    {"id": "plushpepe-1286", "name": "Plush Pepe", "slug": "plushpepe", "number": 1286, "price": 602.6},
    {"id": "witchhat-478", "name": "Witch Hat", "slug": "witchhat", "number": 478, "price": 26.7},
    {"id": "starnotepad-1236", "name": "Star Notepad", "slug": "starnotepad", "number": 1236, "price": 63.1},
    {"id": "victorymedal-5794", "name": "Victory Medal", "slug": "victorymedal", "number": 5794, "price": 24.1},
    {"id": "perfumebottle-2301", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 2301, "price": 107.5},
    {"id": "diamondring-1647", "name": "Diamond Ring", "slug": "diamondring", "number": 1647, "price": 39.4},
    {"id": "moonpendant-5219", "name": "Moon Pendant", "slug": "moonpendant", "number": 5219, "price": 16.2},
    {"id": "witchhat-5517", "name": "Witch Hat", "slug": "witchhat", "number": 5517, "price": 22.8},
    {"id": "astralshard-649", "name": "Astral Shard", "slug": "astralshard", "number": 649, "price": 157.1},
    {"id": "preciouspeach-1986", "name": "Precious Peach", "slug": "preciouspeach", "number": 1986, "price": 233.4},
    {"id": "minioscar-2144", "name": "Mini Oscar", "slug": "minioscar", "number": 2144, "price": 110.5},
    {"id": "durovscap-707", "name": "Durov's Cap", "slug": "durovscap", "number": 707, "price": 276.6},
    {"id": "minioscar-2240", "name": "Mini Oscar", "slug": "minioscar", "number": 2240, "price": 111.8},
    {"id": "preciouspeach-413", "name": "Precious Peach", "slug": "preciouspeach", "number": 413, "price": 242.9},
    {"id": "plushpepe-1093", "name": "Plush Pepe", "slug": "plushpepe", "number": 1093, "price": 431.4},
    {"id": "magicpotion-1257", "name": "Magic Potion", "slug": "magicpotion", "number": 1257, "price": 73.9},
    {"id": "victorymedal-3118", "name": "Victory Medal", "slug": "victorymedal", "number": 3118, "price": 20.2},
    {"id": "starnotepad-1295", "name": "Star Notepad", "slug": "starnotepad", "number": 1295, "price": 64.0},
    {"id": "swisswatch-351", "name": "Swiss Watch", "slug": "swisswatch", "number": 351, "price": 133.5},
    {"id": "victorymedal-2733", "name": "Victory Medal", "slug": "victorymedal", "number": 2733, "price": 20.2},
    {"id": "voodoodoll-341", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 341, "price": 73.1},
    {"id": "astralshard-665", "name": "Astral Shard", "slug": "astralshard", "number": 665, "price": 175.4},
    {"id": "voodoodoll-4434", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 4434, "price": 59.6},
    {"id": "preciouspeach-1592", "name": "Precious Peach", "slug": "preciouspeach", "number": 1592, "price": 170.0},
    {"id": "plushpepe-1736", "name": "Plush Pepe", "slug": "plushpepe", "number": 1736, "price": 518.8},
    {"id": "witchhat-3463", "name": "Witch Hat", "slug": "witchhat", "number": 3463, "price": 20.6},
    {"id": "iongem-700", "name": "Ion Gem", "slug": "iongem", "number": 700, "price": 205.9},
    {"id": "plushpepe-368", "name": "Plush Pepe", "slug": "plushpepe", "number": 368, "price": 453.3},
    {"id": "preciouspeach-672", "name": "Precious Peach", "slug": "preciouspeach", "number": 672, "price": 155.6},
    {"id": "swisswatch-2110", "name": "Swiss Watch", "slug": "swisswatch", "number": 2110, "price": 171.7},
    {"id": "plushpepe-1725", "name": "Plush Pepe", "slug": "plushpepe", "number": 1725, "price": 466.8},
    {"id": "minioscar-1240", "name": "Mini Oscar", "slug": "minioscar", "number": 1240, "price": 88.1},
    {"id": "preciouspeach-2456", "name": "Precious Peach", "slug": "preciouspeach", "number": 2456, "price": 207.9},
    {"id": "preciouspeach-436", "name": "Precious Peach", "slug": "preciouspeach", "number": 436, "price": 241.7},
    {"id": "witchhat-880", "name": "Witch Hat", "slug": "witchhat", "number": 880, "price": 25.7},
    {"id": "scaredcat-1562", "name": "Scared Cat", "slug": "scaredcat", "number": 1562, "price": 122.7},
    {"id": "voodoodoll-963", "name": "Voodoo Doll", "slug": "voodoodoll", "number": 963, "price": 61.4},
    {"id": "witchhat-991", "name": "Witch Hat", "slug": "witchhat", "number": 991, "price": 22.6},
    {"id": "perfumebottle-3395", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 3395, "price": 87.5},
    {"id": "moonpendant-4795", "name": "Moon Pendant", "slug": "moonpendant", "number": 4795, "price": 15.3},
    {"id": "scaredcat-3191", "name": "Scared Cat", "slug": "scaredcat", "number": 3191, "price": 167.2},
    {"id": "witchhat-2557", "name": "Witch Hat", "slug": "witchhat", "number": 2557, "price": 19.7},
    {"id": "perfumebottle-690", "name": "Perfume Bottle", "slug": "perfumebottle", "number": 690, "price": 86.1},
    {"id": "starnotepad-4601", "name": "Star Notepad", "slug": "starnotepad", "number": 4601, "price": 48.8},
    {"id": "witchhat-3302", "name": "Witch Hat", "slug": "witchhat", "number": 3302, "price": 20.1},
    {"id": "astralshard-1897", "name": "Astral Shard", "slug": "astralshard", "number": 1897, "price": 129.6},
    {"id": "minioscar-1435", "name": "Mini Oscar", "slug": "minioscar", "number": 1435, "price": 97.0},
    {"id": "magicpotion-1564", "name": "Magic Potion", "slug": "magicpotion", "number": 1564, "price": 62.2},
    {"id": "moonpendant-4642", "name": "Moon Pendant", "slug": "moonpendant", "number": 4642, "price": 17.7},
    {"id": "preciouspeach-1767", "name": "Precious Peach", "slug": "preciouspeach", "number": 1767, "price": 177.1},
    {"id": "swisswatch-1311", "name": "Swiss Watch", "slug": "swisswatch", "number": 1311, "price": 142.6},
    {"id": "moonpendant-2160", "name": "Moon Pendant", "slug": "moonpendant", "number": 2160, "price": 13.8},
    {"id": "toybear-1920", "name": "Toy Bear", "slug": "toybear", "number": 1920, "price": 52.8},
    {"id": "preciouspeach-2300", "name": "Precious Peach", "slug": "preciouspeach", "number": 2300, "price": 222.5},
    {"id": "toybear-2405", "name": "Toy Bear", "slug": "toybear", "number": 2405, "price": 59.1},
    {"id": "victorymedal-3273", "name": "Victory Medal", "slug": "victorymedal", "number": 3273, "price": 15.5},
    {"id": "diamondring-5523", "name": "Diamond Ring", "slug": "diamondring", "number": 5523, "price": 40.1},
    {"id": "swisswatch-2782", "name": "Swiss Watch", "slug": "swisswatch", "number": 2782, "price": 178.9},
    {"id": "witchhat-5556", "name": "Witch Hat", "slug": "witchhat", "number": 5556, "price": 25.5},
    {"id": "iongem-2117", "name": "Ion Gem", "slug": "iongem", "number": 2117, "price": 162.3},
    {"id": "minioscar-2656", "name": "Mini Oscar", "slug": "minioscar", "number": 2656, "price": 93.4},
    {"id": "victorymedal-5935", "name": "Victory Medal", "slug": "victorymedal", "number": 5935, "price": 16.9},
    {"id": "toybear-4579", "name": "Toy Bear", "slug": "toybear", "number": 4579, "price": 62.4},
    {"id": "preciouspeach-1369", "name": "Precious Peach", "slug": "preciouspeach", "number": 1369, "price": 205.1},
    {"id": "skullflower-3397", "name": "Skull Flower", "slug": "skullflower", "number": 3397, "price": 53.2},
    {"id": "witchhat-3957", "name": "Witch Hat", "slug": "witchhat", "number": 3957, "price": 20.4},
    {"id": "durovscap-901", "name": "Durov's Cap", "slug": "durovscap", "number": 901, "price": 362.1},
    {"id": "toybear-2676", "name": "Toy Bear", "slug": "toybear", "number": 2676, "price": 44.7},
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
    {"id": "lowrider-18429", "name": "Low Rider", "slug": "lowrider", "number": 18429, "price": 162.0},
    {"id": "lowrider-19416", "name": "Low Rider", "slug": "lowrider", "number": 19416, "price": 162.0},
    {"id": "lowrider-20628", "name": "Low Rider", "slug": "lowrider", "number": 20628, "price": 162.0},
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
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=5000")
    c.execute("PRAGMA synchronous=NORMAL")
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
def buy(payload: dict, x_telegram_init_data: str = Header(None)):
    uid = user_id(x_telegram_init_data)
    p = PRODUCT_BY_ID.get(payload.get("product_id"))
    if not p:
        raise HTTPException(404, "Товар не найден")

    with conn:
        cur = conn.execute(
            "UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?",
            (p["price"], uid, p["price"]))
        if cur.rowcount == 0:
            raise HTTPException(400, "Недостаточно GRAM")
        conn.execute("INSERT INTO gifts(user_id, product_id, name, created_at) VALUES(?,?,?,?)",
                     (uid, p["id"], p["name"], now()))
        conn.execute("INSERT INTO operations(user_id, kind, description, amount, created_at)"
                     " VALUES(?,?,?,?,?)", (uid, "PURCHASE", p["name"], -p["price"], now()))

    return {"ok": True, "balance": balance_of(uid)}

@app.post("/api/topup")
def topup(x_telegram_init_data: str = Header(None)):
    uid = user_id(x_telegram_init_data)
    if TOPUP_COOLDOWN:
        row = conn.execute(
            "SELECT created_at FROM operations WHERE user_id=? AND kind='CREDIT' "
            "ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        last = 0.0
        if row:
            try:
                last = float(row[0])
            except (TypeError, ValueError):
                last = 0.0
        if last and time.time() - last < TOPUP_COOLDOWN:
            raise HTTPException(429, "Рано, попробуй позже")
    with conn:
        conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                     (TOPUP_AMOUNT, uid))
        conn.execute("INSERT INTO operations(user_id, kind, description, amount, created_at)"
                     " VALUES(?,?,?,?,?)", (uid, "CREDIT", "Пополнение", TOPUP_AMOUNT, now()))
    return {"ok": True, "balance": balance_of(uid)}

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
def ton_check(payload: dict, x_telegram_init_data: str = Header(None)):
    uid = user_id(x_telegram_init_data)
    try:
        want_ton = float(payload.get("amount") or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "amount")
    if want_ton <= 0:
        raise HTTPException(400, "amount > 0")
    want_nano = int(round(want_ton * 1e9))

    try:
        import json as _json, urllib.parse as _up, urllib.request as _ur
        _q = _up.urlencode({"limit": 100})
        _req = _ur.Request(f"{TONAPI}/accounts/{RECIPIENT_TON_ADDRESS}/events?{_q}",
                          headers={"User-Agent": "mrkt/1.0"})
        with _ur.urlopen(_req, timeout=15) as _r:
            events = _json.loads(_r.read().decode()).get("events", [])
    except Exception:
        raise HTTPException(502, "TON API недоступен")
    except Exception:
        raise HTTPException(502, "TON API недоступен")

    event_id = None
    for ev in events:
        for act in ev.get("actions", []):
            tt = act.get("TonTransfer") or {}
            if (tt.get("recipient") or {}).get("address") != RECIPIENT_TON_ADDRESS:
                continue
            if int(tt.get("amount") or 0) == want_nano:
                event_id = ev.get("event_id")
                break
        if event_id:
            break

    if not event_id:
        raise HTTPException(400, "Платёж не найден")

    with conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO payments"
            "(user_id, provider, provider_payment_id, amount, currency, status, created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (uid, "ton", event_id, want_ton, "TON", "pending", now()))
        if cur.rowcount == 0:
            return {"ok": True, "already": True, "balance": balance_of(uid)}
        credit = int(want_ton * GRAM_PER_TON)
        conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                     (credit, uid))
        conn.execute("UPDATE payments SET status='paid', paid_at=? "
                     "WHERE provider_payment_id=?", (now(), event_id))
        conn.execute("INSERT INTO operations(user_id, kind, description, amount, created_at)"
                     " VALUES(?,?,?,?,?)", (uid, "TOPUP_TON", f"{want_ton} TON", credit, now()))

    return {"ok": True, "balance": balance_of(uid)}

@app.post("/api/wallet")
def save_wallet(p: WalletData, x_telegram_init_data: str = Header(default="")):
    uid, _ = user_id(x_telegram_init_data)
    c = conn()
    c.execute("UPDATE users SET ton_wallet=? WHERE user_id=?", (p.wallet, uid))
    c.commit()
    c.close()
    return {"ok": True}
