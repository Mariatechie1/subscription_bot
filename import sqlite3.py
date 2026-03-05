import sqlite3
import os

# --- путь к базе такой же, как у бота ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "subs.db")

# --- создаём базу, если её нет ---
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT,
    price REAL,
    day INTEGER
)
""")
conn.commit()

# --- тестовые данные ---
user_id = 123456  # можно поставить свой Telegram ID для проверки
subscriptions = [
    ("Netflix", 9.99, 12),
    ("Spotify", 4.99, 20),
    ("Dropbox", 5.00, 15)
]

# --- добавление подписок ---
for sub in subscriptions:
    cur.execute(
        "INSERT INTO subscriptions (user_id,name,price,day) VALUES (?,?,?,?)",
        (user_id, sub[0], sub[1], sub[2])
    )

conn.commit()

# --- проверка данных ---
cur.execute("SELECT * FROM subscriptions WHERE user_id=?", (user_id,))
rows = cur.fetchall()

print("Подписки пользователя с ID", user_id)
for r in rows:
    print(r)

conn.close()