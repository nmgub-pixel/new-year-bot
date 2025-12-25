import asyncio
import json
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from datetime import datetime
import pytz

# ================= НАСТРОЙКИ =================
TOKEN = "8446663631:AAHrNx9Oje2qfxERJwE0PR4uvVsXUhKLPfM"
ADMIN_ID = 1225471294  # 🔴 ВСТАВЬ СВОЙ ID
USERS_FILE = "users.json"

BAR_LENGTH = 10
FULL = "▰"
EMPTY = "▱"

# =============================================
bot = Bot(token=TOKEN)
dp = Dispatcher()

# user_id: {"tz": str, "task": asyncio.Task, "celebrated": bool}
users_runtime = {}

# ---------- пользователи (для админа) ----------
def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users():
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(all_users, f, ensure_ascii=False, indent=2)

all_users = load_users()

# ---------- время ----------
def time_to_new_year(tz_name: str, bar: str):
    tz = pytz.timezone(tz_name)
    now = datetime.now(tz)
    new_year = tz.localize(datetime(now.year + 1, 1, 1, 0, 0, 0))
    delta = new_year - now
    total = max(0, int(delta.total_seconds()))

    d, r = divmod(total, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)

    text = (
        "🎄 **До Нового года осталось:**\n\n"
        f"{bar}\n\n"
        f"🗓 {d} дней\n"
        f"⏰ {h:02} часов\n"
        f"⌛ {m:02} минут\n"
        f"⏱ {s:02} секунд"
    )
    return text, total

# ---------- живой отсчёт ----------
async def live_countdown(uid: int, msg: types.Message):
    step = 0
    while True:
        user = users_runtime.get(uid)
        if not user:
            return

        filled = step % (BAR_LENGTH + 1)
        bar = FULL * filled + EMPTY * (BAR_LENGTH - filled)

        text, total = time_to_new_year(user["tz"], bar)

        if total <= 0 and not user["celebrated"]:
            await msg.edit_text(
                "🎆🎇🎆\n\n🎉 **С НОВЫМ ГОДОМ!!!** 🎉\n\n"
                "Пусть год будет мощным и счастливым ✨",
                parse_mode="Markdown"
            )
            user["celebrated"] = True
            return

        try:
            await msg.edit_text(text, parse_mode="Markdown")
        except:
            pass

        step += 1
        await asyncio.sleep(1)

# ================== КОМАНДЫ ==================

@dp.message(Command("start"))
async def start(message: types.Message):
    uid = message.from_user.id

    # сохраняем пользователя
    all_users[str(uid)] = {
        "username": message.from_user.username,
        "first_name": message.from_user.first_name
    }
    save_users()

    users_runtime[uid] = {
        "tz": "Europe/Moscow",
        "task": None,
        "celebrated": False
    }

    kb = types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="🎄 Запустить отсчёт")],
            [types.KeyboardButton(text="⏹ Остановить")],
            [types.KeyboardButton(text="🌍 Часовой пояс")]
        ],
        resize_keyboard=True
    )

    await message.answer(
        "Привет! Я новогодний таймер 🎄\n\n"
        "Выбирай действие 👇",
        reply_markup=kb
    )

# ---------- кнопки ----------
@dp.message(lambda m: m.text == "🎄 Запустить отсчёт")
async def start_timer(message: types.Message):
    user = users_runtime.get(message.from_user.id)
    if not user:
        return

    if user["task"]:
        user["task"].cancel()

    msg = await message.answer("⏱ Запускаю отсчёт…")
    user["task"] = asyncio.create_task(
        live_countdown(message.from_user.id, msg)
    )

@dp.message(lambda m: m.text == "⏹ Остановить")
async def stop_timer(message: types.Message):
    user = users_runtime.get(message.from_user.id)
    if user and user["task"]:
        user["task"].cancel()
        user["task"] = None
        await message.answer("⏹ Отсчёт остановлен")

@dp.message(lambda m: m.text == "🌍 Часовой пояс")
async def ask_tz(message: types.Message):
    await message.answer(
        "Напиши часовой пояс, например:\n"
        "`Europe/Moscow`\n`Europe/Berlin`",
        parse_mode="Markdown"
    )

@dp.message()
async def save_tz(message: types.Message):
    user = users_runtime.get(message.from_user.id)
    if not user:
        return
    try:
        pytz.timezone(message.text)
        user["tz"] = message.text
        user["celebrated"] = False
        await message.answer("✅ Часовой пояс сохранён")
    except:
        pass

# ---------- админ ----------
@dp.message(Command("users"))
async def users_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ Доступ запрещён")
        return

    text = "👑 **Пользователи бота:**\n\n"
    for i, (uid, data) in enumerate(all_users.items(), 1):
        uname = f"@{data['username']}" if data["username"] else "(без username)"
        text += f"{i}) {uname} | {data['first_name']} | `{uid}`\n"

    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("id"))
async def my_id(message: types.Message):
    await message.answer(f"Твой ID: `{message.from_user.id}`", parse_mode="Markdown")

# ================== ЗАПУСК ==================
async def main():
    print("БОТ ЗАПУЩЕН")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())