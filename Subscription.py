import asyncio
import datetime
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
import aiosqlite

TOKEN = "8694554439:AAGwCO0-3A7EuSF9BmLW1fD1YcDO3QfuxDg"  # <-- вставь сюда токен от BotFather

bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- Клавиатура ---
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Добавить подписку")],
        [KeyboardButton(text="📋 Мои подписки")],
        [KeyboardButton(text="❌ Удалить подписку")],
        [KeyboardButton(text="📊 Статистика")]
    ],
    resize_keyboard=True
)

# --- Путь к базе ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "subs.db")

# --- Инициализация базы ---
async def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT,
            price REAL,
            day INTEGER
        )
        """)
        await db.commit()

# --- /start ---
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "💳 Бот контроля подписок\n\n"
        "Я помогу следить за регулярными платежами.",
        reply_markup=keyboard
    )

# --- Добавление подписки ---
@dp.message(lambda m: m.text == "➕ Добавить подписку")
async def add_sub(message: types.Message):
    await message.answer(
        "Введите подписку в формате:\nНазвание цена день\nПример:\nNetflix 9.99 12"
    )

# --- Показ подписок ---
@dp.message(lambda m: m.text == "📋 Мои подписки")
async def list_subs(message: types.Message):
    user_id = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id,name,price,day FROM subscriptions WHERE user_id=?",
            (user_id,)
        )
        rows = await cursor.fetchall()

    if not rows:
        await message.answer("У вас нет подписок.")
        return

    text = "💳 Ваши подписки:\n\n"
    for r in rows:
        text += f"{r[0]} — {r[1]} — {r[2]}$ (день {r[3]})\n"
    await message.answer(text)

# --- Удаление подписки ---
@dp.message(lambda m: m.text == "❌ Удалить подписку")
async def delete_sub(message: types.Message):
    user_id = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT id,name FROM subscriptions WHERE user_id=?",
            (user_id,)
        )
        rows = await cursor.fetchall()

    if not rows:
        await message.answer("Удалять нечего.")
        return

    text = "Напишите ID подписки для удаления:\n"
    for r in rows:
        text += f"{r[0]} — {r[1]}\n"
    await message.answer(text)

# --- Обработка удаления по ID и добавления подписки ---
@dp.message()
async def handle_text(message: types.Message):
    user_id = message.from_user.id

    # --- Если это ID для удаления ---
    if message.text.isdigit():
        sub_id = int(message.text)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "DELETE FROM subscriptions WHERE id=? AND user_id=?",
                (sub_id, user_id)
            )
            await db.commit()
        await message.answer("🗑 Подписка удалена.")
        return

    # --- Игнорируем кнопки ---
    if message.text in ["📋 Мои подписки", "❌ Удалить подписку", "📊 Статистика", "➕ Добавить подписку"]:
        return

    # --- Добавление подписки ---
    try:
        name, price, day = message.text.split()
        price = float(price)
        day = int(day)

        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO subscriptions (user_id,name,price,day) VALUES (?,?,?,?)",
                (user_id, name, price, day)
            )
            await db.commit()
        await message.answer(f"✅ Подписка {name} добавлена!")
    except:
        await message.answer("❌ Неверный формат. Используйте: Название цена день\nПример: Netflix 9.99 12")

# --- Статистика ---
@dp.message(lambda m: m.text == "📊 Статистика")
async def stats(message: types.Message):
    user_id = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT name,price FROM subscriptions WHERE user_id=?",
            (user_id,)
        )
        rows = cursor.fetchall()
        rows = await rows

    if not rows:
        await message.answer("Подписок нет.")
        return

    total = sum(r[1] for r in rows)
    text = "📊 Ваши расходы:\n"
    for r in rows:
        text += f"{r[0]} — {r[1]}$\n"
    text += f"\n💰 В месяц: {round(total,2)}$"
    text += f"\n💰 В год: {round(total*12,2)}$"
    await message.answer(text)

# --- Напоминания о списании ---
async def reminder_loop():
    while True:
        tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).day
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute(
                "SELECT user_id,name,price FROM subscriptions WHERE day=?",
                (tomorrow,)
            )
            rows = await cursor.fetchall()

        for r in rows:
            user_id, name, price = r
            try:
                await bot.send_message(
                    user_id,
                    f"⚠️ Напоминание\nЗавтра спишется:\n{name} — {price}$"
                )
            except:
                pass
        await asyncio.sleep(86400)  # раз в 24 часа

# --- Главная функция ---
async def main():
    await init_db()
    asyncio.create_task(reminder_loop())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())