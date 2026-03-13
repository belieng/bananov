import asyncio
import json
import os
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import FSInputFile

# --- НАСТРОЙКИ ---
TOKEN = "ТВОЙ_ТОКЕН"
ADMIN_ID = 123456789  # Твой ID
DB_FILE = "banana_db.json"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- ЛОГИКА БАЗЫ ДАННЫХ ---
def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {int(k): v for k, v in data.items()}
        except Exception:
            return {}
    return {}

users = load_db()

def save_db():
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=4)

def get_user_data(user_id: int, username: str = None):
    clean_username = username.lower() if username else None
    if user_id not in users:
        users[user_id] = {"balance": 100.0, "banned": False, "prefix": "Игрок", "username": clean_username}
        save_db()
    return users[user_id]

class CasinoStates(StatesGroup):
    wait_bet = State()

class AdminStates(StatesGroup):
    wait_balance = State()

# --- АДМИНКА ---
@dp.message(Command("admin"))
async def open_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    b = InlineKeyboardBuilder()
    b.button(text="💵 Изменить баланс", callback_data="admin_balance")
    await message.answer("🛠 Админ-панель", reply_markup=b.as_markup())

@dp.callback_query(F.data == "admin_balance")
async def adm_bal_1(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите: `@username сумма`")
    await state.set_state(AdminStates.wait_balance)
    await callback.answer()

@dp.message(AdminStates.wait_balance)
async def adm_bal_2(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split()
        target_name = parts[0].replace("@", "").lower()
        amount = float(parts[1])
        for uid, data in users.items():
            if data.get("username") == target_name:
                users[uid]["balance"] += amount
                save_db()
                await message.answer(f"✅ Готово! Новый баланс: {users[uid]['balance']}")
                break
    except:
        await message.answer("Ошибка формата")
    await state.clear()

# --- КАЗИНО (ЛОГИКА) ---
@dp.message(F.text == "🎰 Казино")
async def casino_menu(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="🎰 Слот-машина (10$)", callback_data="game_slots")
    kb.button(text="🎲 Кости (20$)", callback_data="game_dice")
    kb.adjust(1)
    await message.answer("Добро пожаловать в подпольное казино 🍌\nВыбирай игру:", reply_markup=kb.as_markup())

@dp.callback_query(F.data.startswith("game_"))
async def play_game(callback: types.CallbackQuery):
    user = get_user_data(callback.from_user.id, callback.from_user.username)
    game = callback.data.split("_")[1]
    
    # Стоимость игр
    costs = {"slots": 10, "dice": 20}
    cost = costs.get(game, 0)

    if user["balance"] < cost:
        return await callback.answer("У тебя не хватает банано-баксов! 🍌", show_alert=True)

    user["balance"] -= cost
    
    if game == "slots":
        msg = await callback.message.answer_dice(emoji="🎰")
        # Значения выигрыша в слотах (777, три одинаковых и т.д.)
        # У Telegram dice value для слотов: 1, 22, 43, 64 - выигрышные
        await asyncio.sleep(4) # Ждем анимацию
        if msg.dice.value in [1, 22, 43, 64]:
            win = cost * 10
            user["balance"] += win
            await callback.message.answer(f"💰 ДЖЕКПОТ! Ты выиграл {win}$!")
        else:
            await callback.message.answer("Эх, мимо. Повезет в другой раз!")

    elif game == "dice":
        user_dice = await callback.message.answer_dice(emoji="🎲")
        await asyncio.sleep(3)
        if user_dice.dice.value >= 4:
            win = cost * 2
            user["balance"] += win
            await callback.message.answer(f"📈 Выпало {user_dice.dice.value}! Ты удвоил ставку: +{win}$")
        else:
            await callback.message.answer(f"📉 Выпало {user_dice.dice.value}. Проигрыш.")

    save_db()
    await callback.answer()

# --- СТАРТ И ПРОФИЛЬ ---
@dp.message(Command("start"))
async def start(message: types.Message):
    get_user_data(message.from_user.id, message.from_user.username)
    kb = ReplyKeyboardBuilder()
    kb.button(text="💰 Профиль")
    kb.button(text="🎰 Казино")
    kb.adjust(2)
    await message.answer("🍌 Банана-Бот готов!", reply_markup=kb.as_markup(resize_keyboard=True))

@dp.message(F.text == "💰 Профиль")
async def profile(message: types.Message):
    user = get_user_data(message.from_user.id, message.from_user.username)
    await message.answer(f"👤 Игрок: @{user['username']}\n💵 Баланс: {user['balance']}$")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
