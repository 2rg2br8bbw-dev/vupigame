import os, json, hmac, hashlib, urllib.parse, sqlite3, random, time
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

DB = os.getenv("DB_PATH", "vupigame.db")
TOKEN = os.getenv("BOT_TOKEN", "")
app = FastAPI(title="VUPIGAME API")
app.mount("/static", StaticFiles(directory="web"), name="static")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            user_id TEXT PRIMARY KEY, username TEXT, coins INTEGER NOT NULL DEFAULT 1000,
            created_at INTEGER NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS inventory(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, gift TEXT,
            rarity TEXT, created_at INTEGER)""")
        c.execute("""CREATE TABLE IF NOT EXISTS actions(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, action TEXT,
            detail TEXT, created_at INTEGER)""")

@app.on_event("startup")
def startup():
    init_db()

def verify_init_data(raw: str):
    if not TOKEN:
        raise HTTPException(503, "BOT_TOKEN is not configured")
    data = dict(urllib.parse.parse_qsl(raw, keep_blank_values=True))
    received = data.pop("hash", None)
    if not received:
        raise HTTPException(401, "Telegram initData hash missing")
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received):
        raise HTTPException(401, "Invalid Telegram initData")
    auth_date = int(data.get("auth_date", "0"))
    if time.time() - auth_date > 86400:
        raise HTTPException(401, "Telegram session expired")
    user = json.loads(data.get("user", "{}"))
    if not user.get("id"):
        raise HTTPException(401, "Telegram user missing")
    return str(user["id"]), user.get("username", "Игрок")

def get_user(request: Request):
    raw = request.headers.get("X-Telegram-Init-Data", "")
    # Local demo mode is intentionally disabled by default.
    if os.getenv("DEMO_MODE") == "true" and not raw:
        return "demo-user", "demo"
    return verify_init_data(raw)

def ensure_user(uid, username):
    with db() as c:
        c.execute("INSERT OR IGNORE INTO users(user_id,username,coins,created_at) VALUES(?,?,1000,?)",
                  (uid, username, int(time.time())))
        c.execute("UPDATE users SET username=? WHERE user_id=?", (username, uid))

@app.get("/")
def index():
    return FileResponse("web/index.html")

@app.get("/api/me")
def me(request: Request):
    uid, username = get_user(request)
    ensure_user(uid, username)
    with db() as c:
        u = c.execute("SELECT coins FROM users WHERE user_id=?", (uid,)).fetchone()
        gifts = c.execute("SELECT id,gift,rarity FROM inventory WHERE user_id=? ORDER BY id DESC", (uid,)).fetchall()
    return {"username": username, "coins": u["coins"], "inventory": [dict(x) for x in gifts]}

class Action(BaseModel):
    gift_id: int | None = None

@app.post("/api/daily")
def daily(request: Request):
    uid, username = get_user(request); ensure_user(uid, username)
    now = int(time.time())
    with db() as c:
        last = c.execute("SELECT created_at FROM actions WHERE user_id=? AND action='daily' ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        if last and now - last["created_at"] < 86400:
            raise HTTPException(400, "Бонус уже получен. Возвращайся завтра!")
        c.execute("UPDATE users SET coins=coins+250 WHERE user_id=?", (uid,))
        c.execute("INSERT INTO actions(user_id,action,detail,created_at) VALUES(?,?,?,?)", (uid,"daily","250",now))
    return {"ok": True, "reward": 250}

@app.post("/api/case")
def open_case(request: Request):
    uid, username = get_user(request); ensure_user(uid, username)
    cost = 100
    prizes = [
        ("Маленький подарок","Обычный",55),
        ("Звёздный шар","Редкий",28),
        ("Аметистовый сундук","Эпический",13),
        ("Королевский подарок","Легендарный",4)
    ]
    with db() as c:
        u = c.execute("SELECT coins FROM users WHERE user_id=?", (uid,)).fetchone()
        if u["coins"] < cost: raise HTTPException(400, "Недостаточно демо-монет")
        c.execute("UPDATE users SET coins=coins-? WHERE user_id=?", (cost,uid))
        gift, rarity, _ = random.choices(prizes, weights=[p[2] for p in prizes])[0]
        c.execute("INSERT INTO inventory(user_id,gift,rarity,created_at) VALUES(?,?,?,?)",(uid,gift,rarity,int(time.time())))
        c.execute("INSERT INTO actions(user_id,action,detail,created_at) VALUES(?,?,?,?)",(uid,"case",gift,int(time.time())))
        coins = c.execute("SELECT coins FROM users WHERE user_id=?", (uid,)).fetchone()["coins"]
    return {"gift":gift,"rarity":rarity,"coins":coins}

@app.post("/api/upgrade")
def upgrade(request: Request, body: Action):
    uid, username = get_user(request); ensure_user(uid, username)
    with db() as c:
        gift = c.execute("SELECT * FROM inventory WHERE id=? AND user_id=?", (body.gift_id,uid)).fetchone()
        if not gift: raise HTTPException(404, "Подарок не найден")
        c.execute("DELETE FROM inventory WHERE id=?", (body.gift_id,))
        success = random.random() < 0.35
        if success:
            new_gift, rarity = "Улучшенный подарок", "Эпический"
            c.execute("INSERT INTO inventory(user_id,gift,rarity,created_at) VALUES(?,?,?,?)",(uid,new_gift,rarity,int(time.time())))
        c.execute("INSERT INTO actions(user_id,action,detail,created_at) VALUES(?,?,?,?)",(uid,"upgrade","success" if success else "fail",int(time.time())))
        coins = c.execute("SELECT coins FROM users WHERE user_id=?", (uid,)).fetchone()["coins"]
    return {"success":success,"coins":coins,"message":"Улучшение удалось!" if success else "Не получилось. Подарок использован в демо-игре."}

@app.get("/api/leaderboard")
def leaderboard(request: Request):
    uid, username = get_user(request)
    with db() as c:
        rows = c.execute("SELECT username,coins FROM users ORDER BY coins DESC LIMIT 10").fetchall()
    return [dict(x) for x in rows]
