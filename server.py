from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3

app = FastAPI()

# -------- МОДЕЛЬ --------
class UserData(BaseModel):
    text: str = ""
    link: str = ""

# -------- БАЗА --------
def get_db():
    return sqlite3.connect("db.db", check_same_thread=False)

@app.on_event("startup")
def startup():
    db = get_db()
    db.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        coins INTEGER DEFAULT 0,
        rank INTEGER,
        text TEXT DEFAULT '',
        link TEXT DEFAULT ''
    )
    """)
    db.commit()

# -------- СОЗДАТЬ/ПОЛУЧИТЬ ПОЛЬЗОВАТЕЛЯ --------
@app.get("/user/{user_id}")
def get_user(user_id: int):
    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()

    # новый пользователь → в конец рейтинга
    if not user:
        cur.execute("SELECT COUNT(*) FROM users")
        count = cur.fetchone()[0] + 1

        cur.execute(
            "INSERT INTO users (user_id, coins, rank) VALUES (?, 0, ?)",
            (user_id, count)
        )
        db.commit()

    cur.execute("SELECT coins, rank, text, link FROM users WHERE user_id=?", (user_id,))
    result = cur.fetchone()

    return list(result)

# -------- СОХРАНЕНИЕ ДАННЫХ --------
@app.post("/set_data/{user_id}")
def set_data(user_id: int, data: UserData):
    db = get_db()

    db.execute(
        "UPDATE users SET text=?, link=? WHERE user_id=?",
        (data.text, data.link, user_id)
    )

    db.commit()
    return {"status": "ok"}

# -------- ЗАРАБОТОК --------
@app.post("/earn/{user_id}")
def earn(user_id: int):
    db = get_db()

    db.execute(
        "UPDATE users SET coins = coins + 1 WHERE user_id=?",
        (user_id,)
    )

    db.commit()
    return {"status": "ok"}

# -------- ПОДНЯТЬСЯ В РЕЙТИНГЕ --------
@app.post("/buy_top/{user_id}")
def buy_top(user_id: int):
    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT coins, rank FROM users WHERE user_id=?", (user_id,))
    user = cur.fetchone()

    if not user:
        return {"error": "user not found"}

    coins, rank = user

    # цена = 1 монета
    if coins < 1:
        return {"error": "not enough coins"}

    # списываем монету
    db.execute(
        "UPDATE users SET coins = coins - 1 WHERE user_id=?",
        (user_id,)
    )

    # если уже #1
    if rank == 1:
        db.commit()
        return {"status": "already top"}

    # меняем местами с верхним
    cur.execute("SELECT user_id FROM users WHERE rank=?", (rank - 1,))
    upper = cur.fetchone()

    if upper:
        upper_id = upper[0]

        db.execute("UPDATE users SET rank=? WHERE user_id=?", (rank, upper_id))
        db.execute("UPDATE users SET rank=? WHERE user_id=?", (rank - 1, user_id))

    db.commit()
    return {"status": "moved"}

# -------- РЕЙТИНГ --------
@app.get("/rating")
def rating():
    db = get_db()
    cur = db.cursor()

    cur.execute("""
        SELECT user_id, text, link 
        FROM users 
        ORDER BY rank ASC
    """)

    rows = cur.fetchall()

    return [list(row) for row in rows]