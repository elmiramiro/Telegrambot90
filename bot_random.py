# bot_random.py
# Telegram бот "Бот-рандом" (один файл): число 1..100, монетка (орёл/решка),
# выбор из 2 вариантов + статистика в SQLite (random_stats).
#
# Установка:
#   pip install pytelegrambotapi
#
# Запуск:
#   python bot_random.py
#
# ВАЖНО: вставьте свой токен ниже.

import random
import sqlite3
import telebot
from telebot import types

# ======= 1) ВСТАВЬТЕ ТОКЕН ОТ BotFather =======
TOKEN = "свой токен"
bot = telebot.TeleBot(TOKEN)

# ======= 2) БАЗА ДАННЫХ SQLite =======
# Создаст файл random_stats.db рядом с этим файлом
conn = sqlite3.connect("random_stats.db", check_same_thread=False)
cursor = conn.cursor()

# Таблица строго по заданию
cursor.execute("""
CREATE TABLE IF NOT EXISTS random_stats (
    user_id INTEGER PRIMARY KEY,
    coins_flipped INTEGER DEFAULT 0,
    numbers_generated INTEGER DEFAULT 0
);
""")
conn.commit()


def ensure_user(user_id: int) -> None:
    """Создаёт строку для пользователя, если её нет."""
    cursor.execute("SELECT user_id FROM random_stats WHERE user_id = ?", (user_id,))
    if cursor.fetchone() is None:
        cursor.execute("INSERT INTO random_stats (user_id) VALUES (?)", (user_id,))
        conn.commit()


def inc_numbers_generated(user_id: int) -> None:
    cursor.execute(
        "UPDATE random_stats SET numbers_generated = numbers_generated + 1 WHERE user_id = ?",
        (user_id,)
    )
    conn.commit()


def inc_coins_flipped(user_id: int) -> None:
    cursor.execute(
        "UPDATE random_stats SET coins_flipped = coins_flipped + 1 WHERE user_id = ?",
        (user_id,)
    )
    conn.commit()


def get_stats(user_id: int):
    """Возвращает (coins_flipped, numbers_generated)."""
    ensure_user(user_id)
    cursor.execute(
        "SELECT coins_flipped, numbers_generated FROM random_stats WHERE user_id = ?",
        (user_id,)
    )
    return cursor.fetchone()


# ======= 3) КНОПКИ =======
def main_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🎲 Число", callback_data="number"),
        types.InlineKeyboardButton("🪙 Монетка", callback_data="coin"),
        types.InlineKeyboardButton("🤔 Выбрать", callback_data="choose"),
        types.InlineKeyboardButton("📊 Статистика", callback_data="stats"),
    )
    return kb


# ======= 4) СОСТОЯНИЕ ДЛЯ ВЫБОРА 2 ВАРИАНТОВ =======
# Если пользователь нажал "🤔 Выбрать", бот ждёт сообщение с 2 вариантами.
waiting_choice = set()


# ======= 5) /start =======
@bot.message_handler(commands=["start"])
def start(message):
    user_id = message.from_user.id
    ensure_user(user_id)

    bot.send_message(
        message.chat.id,
        "Привет! Я бот-рандом.\n\n"
        "Выбирай действие кнопками:\n"
        "🎲 Число — случайное число 1..100\n"
        "🪙 Монетка — орёл или решка\n"
        "🤔 Выбрать — выбор из 2 вариантов (напишешь ты)\n"
        "📊 Статистика — сколько раз ты пользовался функциями",
        reply_markup=main_keyboard()
    )


# ======= 6) ОБРАБОТКА КНОПОК =======
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    ensure_user(user_id)

    if call.data == "number":
        num = random.randint(1, 100)
        inc_numbers_generated(user_id)
        bot.answer_callback_query(call.id)
        bot.send_message(
            chat_id,
            f"🎲 Случайное число: *{num}*",
            parse_mode="Markdown",
            reply_markup=main_keyboard()
        )

    elif call.data == "coin":
        side = random.choice(["Орёл", "Решка"])
        inc_coins_flipped(user_id)
        bot.answer_callback_query(call.id)
        bot.send_message(
            chat_id,
            f"🪙 Выпало: *{side}*",
            parse_mode="Markdown",
            reply_markup=main_keyboard()
        )

    elif call.data == "choose":
        waiting_choice.add(user_id)
        bot.answer_callback_query(call.id)
        bot.send_message(
            chat_id,
            "Напиши *2 варианта* через запятую.\n"
            "Пример: `чай, кофе`",
            parse_mode="Markdown"
        )

    elif call.data == "stats":
        coins, nums = get_stats(user_id)
        bot.answer_callback_query(call.id)
        bot.send_message(
            chat_id,
            "📊 *Твоя статистика*\n"
            f"🪙 Монетка: {coins}\n"
            f"🎲 Число: {nums}",
            parse_mode="Markdown",
            reply_markup=main_keyboard()
        )


# ======= 7) ОБРАБОТКА ВВОДА ДЛЯ 'ВЫБРАТЬ' =======
@bot.message_handler(func=lambda m: m.from_user.id in waiting_choice)
def choose_handler(message):
    user_id = message.from_user.id
    text = (message.text or "").strip()

    # разделяем по запятой (как в задании "2 варианта")
    variants = [v.strip() for v in text.split(",") if v.strip()]

    if len(variants) < 2:
        bot.send_message(
            message.chat.id,
            "Нужно *2 варианта* через запятую.\n"
            "Пример: `кофе, чай`",
            parse_mode="Markdown"
        )
        return

    # Если пользователь прислал 3+ варианта — берём первые два (строго под задание)
    variants = variants[:2]

    choice = random.choice(variants)
    waiting_choice.discard(user_id)

    bot.send_message(
        message.chat.id,
        f"🤔 Я выбираю: *{choice}*\n\n"
        f"Варианты были: {variants[0]} / {variants[1]}",
        parse_mode="Markdown",
        reply_markup=main_keyboard()
    )


# ======= 8) ЗАПУСК =======
if __name__ == "__main__":
    print("Bot-random запущен... (нажмите Ctrl+C для остановки)")
    bot.polling(none_stop=True)
