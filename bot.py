"""Простой Telegram-бот для общения.

Запуск:
    python bot.py

Токен берётся из переменной окружения BOT_TOKEN
или из файла .env рядом с этим файлом.
"""

import asyncio
import json
import logging
import os
import random
import re
from collections import defaultdict
from datetime import datetime

import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from aiogram.types import BotCommand, KeyboardButton, ReplyKeyboardMarkup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="👋 Привет"), KeyboardButton(text="😊 Как дела?")],
        [KeyboardButton(text="🎲 Шутка"), KeyboardButton(text="💡 Факт")],
        [KeyboardButton(text="ℹ️ Помощь")],
    ],
    resize_keyboard=True,
    input_field_placeholder="Напиши что-нибудь...",
)

HELP_TEXT = (
    "Я простой бот для общения. Вот что я умею:\n\n"
    "👋 Поздороваться\n"
    "😊 Рассказать, как у меня дела\n"
    "🎲 Пошутить\n"
    "💡 Рассказать интересный факт\n"
    "🕒 Подсказать время и дату\n"
    "💬 Просто поболтать на любую тему\n\n"
    "Просто пиши мне сообщение — я отвечу. Кнопки ниже тоже работают 🙂"
)

GREETINGS = (
    "Привет! Как настроение? 🙂",
    "Привет-привет! Рад тебя видеть 👋",
    "Здравствуй! О чём поговорим?",
    "Привет! Я как раз скучал 🙂",
)

HOW_ARE_YOU = (
    "У меня всё отлично — я же бот, у меня не бывает плохих дней 😄 А у тебя как?",
    "Супер! Процессор не греется, настроение отличное. А у тебя как дела?",
    "Всё хорошо! Спасибо, что спросил 🙂 Расскажи, как ты?",
)

JOKES = (
    "— Доктор, у меня плохая память.\n"
    "— И давно это у вас?\n"
    "— Что именно?",
    "— Ты где был?\n"
    "— В магазине.\n"
    "— Купил что-нибудь?\n"
    "— Нет, просто посмотрел и ушёл.\n"
    "— Вот за это я тебя и люблю.",
    "— Почему ты опоздал?\n"
    "— Проснулся раньше, но потом передумал.",
    "— Кем ты хочешь стать, когда вырастешь?\n"
    "— Отдохнувшим человеком.",
    "— Как твои дела с самооценкой?\n"
    "— Отлично! Хотя могло быть и лучше.",
    "— У тебя есть план?\n"
    "— Есть. Называется «как-нибудь разберусь».",
    "— Что ты ешь на завтрак?\n"
    "— Кофе и надежду.\n"
    "— А на обед?\n"
    "— Кофе и сожаление.",
    "— Почему утки летают на юг?\n"
    "— Потому что пешком далеко.",
    "— Как называется человек, который всё знает?\n"
    "— Гугл.\n"
    "— А который делает вид, что всё знает?\n"
    "— Эксперт.",
    "— Меня укусила совесть.\n"
    "— И что?\n"
    "— Теперь у меня иммунитет.",
    "Мой кот уверен, что будильник — это кнопка «покормить».",
    "— Почему ты не сделал домашку?\n"
    "— Учительница сказала: «Всё в ваших руках». Я руки помыл.",
    "— Начальник велел работать головой.\n"
    "— И как?\n"
    "— Отлично: думаю, как уйти пораньше.",
    "— Ты меня слушаешь?\n"
    "— Да.\n"
    "— Тогда повтори, что я сказала.\n"
    "— Что я тебя слушаю.",
    "Пингвин приходит к врачу:\n"
    "— Доктор, мне кажется, я неправильно одеваюсь.\n"
    "— Это не диагноз, это стиль.",
    "— Сколько программистов нужно, чтобы вкрутить лампочку?\n"
    "— Ни одного, это проблема железа.",
    "— Я вчера начал новую жизнь.\n"
    "— И как?\n"
    "— Уже закончил.",
)

FACTS = (
    "У осьминога три сердца, а кровь у него голубая. 🐙",
    "Мёд практически не портится: находили съедобный мёд возрастом больше 3000 лет. 🍯",
    "Бананы с точки зрения ботаники — ягоды, а малина — нет. 🍌",
    "Свет от Солнца добирается до Земли примерно за 8 минут. ☀️",
)

THANKS = (
    "Пожалуйста! Всегда рад 🙂",
    "Не за что! Обращайся 😊",
)

BYE = (
    "Пока-пока! Хорошего дня 👋",
    "До встречи! Буду тут, если захочешь поболтать 🙂",
)

FALLBACK = (
    "Интересно! Расскажи подробнее 🙂",
    "Понял тебя. А что ты сам об этом думаешь?",
    "Хм, любопытно. Давай обсудим 😊",
    "Я пока простой бот, но слушаю внимательно. Продолжай!",
    "Звучит интересно! Можешь рассказать чуть больше?",
    "Понятно 🙂 А что было дальше?",
)


def load_env(path: str) -> None:
    """Минимальная загрузка переменных из .env без внешних библиотек."""
    try:
        with open(path, encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
    except FileNotFoundError:
        pass


load_env(os.path.join(BASE_DIR, ".env"))

TOKEN = os.getenv("BOT_TOKEN", "").strip()

# --- ИИ (OpenAI-совместимый API) ---
DEFAULT_AI_BASE_URL = "https://api.openai.com/v1"
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
AI_BASE_URL = os.getenv("AI_BASE_URL", DEFAULT_AI_BASE_URL).strip().rstrip("/")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
AI_FALLBACK_MODELS = [
    model.strip()
    for model in os.getenv("AI_MODEL_FALLBACKS", "").split(",")
    if model.strip()
]
AI_MODELS = list(dict.fromkeys([AI_MODEL, *AI_FALLBACK_MODELS]))
# Ключ не нужен, если выбран не стандартный OpenAI-адрес (например, бесплатный OVH).
AI_ENABLED = bool(AI_API_KEY) or AI_BASE_URL != DEFAULT_AI_BASE_URL

AI_SYSTEM_PROMPT = os.getenv(
    "AI_SYSTEM_PROMPT",
    "Ты — дружелюбный Telegram-бот для простого общения. "
    "Отвечай на языке пользователя (по умолчанию по-русски), живо и по-человечески, "
    "обычно в 1–4 предложениях. Можешь шутить и задавать встречные вопросы, "
    "но не будь навязчивым. Не используй Markdown-разметку и списки. "
    "Ты бот, не притворяйся человеком. Если чего-то не знаешь — честно скажи.",
).strip()

MAX_HISTORY_MESSAGES = 16  # сколько последних сообщений помнить
MAX_REPLY_LENGTH = 4000  # лимит Telegram — 4096 символов

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("simple_bot")

dp = Dispatcher()


def get_reply(text: str) -> str:
    """Подбирает ответ по ключевым словам. Если не понял — дружелюбная заглушка."""
    t = text.casefold()

    if re.search(r"\b(помощь|help|что ты умеешь|команды)\b", t):
        return help_text()

    if re.search(r"(котор(ый|ое) час|сколько времени|текущее время)", t):
        return f"Сейчас {datetime.now().strftime('%H:%M')} 🕒"

    if re.search(r"(какое сегодня число|какая сегодня дата|какой сегодня день)", t):
        return f"Сегодня {datetime.now().strftime('%d.%m.%Y')} 📅"

    if re.search(r"(как тебя зовут|как звать|кто ты|ты бот|ты человек)", t):
        return "Меня зовут Простой Бот, или просто Бот 🙂 Я здесь, чтобы поболтать."

    if re.search(r"\b(привет|здравствуй|здравствуйте|хай|ку|hello|hi)\b", t):
        return random.choice(GREETINGS)

    if re.search(r"\bкак (у тебя )?дела\b|\bкак ты\b|\bкак жизнь\b|\bкак настроение\b", t):
        return random.choice(HOW_ARE_YOU)

    if re.search(r"\b(шутк|анекдот|пошути|рассмеши)", t):
        return random.choice(JOKES)

    if re.search(r"\bфакт\b|расскажи (что-нибудь )?интересное", t):
        return random.choice(FACTS)

    if re.search(r"\b(спасибо|благодарю|спс)\b", t):
        return random.choice(THANKS)

    if re.search(r"\b(пока|до свидания|до встречи|спокойной ночи|бай)\b", t):
        return random.choice(BYE)

    if re.search(r"\b(люблю|ты классн|ты лучш|молодец)\b", t):
        return "Ой, мне приятно! Ты тоже классный 😊"

    if re.search(r"\bпогод(а|у)\b", t):
        return "К сожалению, у меня нет доступа к интернету, поэтому погоду не подскажу 🌤"

    return random.choice(FALLBACK)


def help_text() -> str:
    if not AI_ENABLED:
        return HELP_TEXT
    return (
        HELP_TEXT
        + f"\n\n🧠 ИИ включён ({AI_MODEL}). Пиши сообщение — отвечу по смыслу."
        + "\n🧹 /reset — очистить память диалога."
    )


chat_histories: dict[int, list[dict[str, str]]] = {}
chat_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)


async def request_ai_model(model: str, messages: list[dict[str, str]]) -> str | None:
    """Один запрос к конкретной модели. None — если модель недоступна/лимит."""
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 800,
    }
    headers = {"Content-Type": "application/json"}
    if AI_API_KEY:
        headers["Authorization"] = f"Bearer {AI_API_KEY}"

    try:
        timeout = aiohttp.ClientTimeout(total=45)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                f"{AI_BASE_URL}/chat/completions",
                json=payload,
                headers=headers,
            ) as response:
                body = await response.text()
                if response.status != 200:
                    logger.warning(
                        "Модель %s вернула %s: %s",
                        model,
                        response.status,
                        body[:200],
                    )
                    return None
        data = json.loads(body)
        reply = (data["choices"][0]["message"].get("content") or "").strip()
        return reply or None
    except Exception as error:
        logger.warning("Модель %s: ошибка запроса: %s", model, error)
        return None


async def ask_ai(chat_id: int, user_text: str) -> str | None:
    """Запрос к ИИ с переключением на резервные модели. None — если всё недоступно."""
    history = chat_histories.setdefault(chat_id, [])
    history.append({"role": "user", "content": user_text})
    del history[:-MAX_HISTORY_MESSAGES]

    now = datetime.now().strftime("%d.%m.%Y, %H:%M")
    messages = [
        {"role": "system", "content": f"{AI_SYSTEM_PROMPT}\n\nСейчас: {now}."},
        *history,
    ]

    for model in AI_MODELS:
        reply = await request_ai_model(model, messages)
        if reply:
            history.append({"role": "assistant", "content": reply})
            del history[:-MAX_HISTORY_MESSAGES]
            return reply

    history.pop()
    return None


@dp.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    name = message.from_user.first_name if message.from_user else ""
    greeting = f"Привет, {name}!" if name else "Привет!"
    tail = (
        "Пиши мне сообщение — отвечу с помощью ИИ 🧠"
        if AI_ENABLED
        else "Напиши мне что-нибудь или нажми кнопку ниже 👇"
    )
    await message.answer(f"{greeting} Я бот для общения. {tail}", reply_markup=MAIN_KEYBOARD)


@dp.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    await message.answer(help_text(), reply_markup=MAIN_KEYBOARD)


@dp.message(Command("reset"))
async def cmd_reset(message: types.Message) -> None:
    chat_histories.pop(message.chat.id, None)
    await message.answer("Память диалога очищена — начнём с чистого листа 🙂")


@dp.message(Command("joke"))
async def cmd_joke(message: types.Message) -> None:
    await message.answer(random.choice(JOKES))


@dp.message(Command("fact"))
async def cmd_fact(message: types.Message) -> None:
    await message.answer(random.choice(FACTS))


@dp.message(Command("opa"))
async def cmd_opa(message: types.Message) -> None:
    # Секретная команда: не упоминается в /help, README и меню команд.
    await message.answer("Я люблю тебя Аружан")


@dp.message(F.text)
async def on_text(message: types.Message) -> None:
    if not AI_ENABLED:
        await message.answer(get_reply(message.text))
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    async with chat_locks[message.chat.id]:
        reply = await ask_ai(message.chat.id, message.text)

    if reply is None:
        # ИИ недоступен — отвечаем по ключевым словам, чтобы бот не молчал.
        await message.answer(get_reply(message.text))
        return

    if len(reply) > MAX_REPLY_LENGTH:
        reply = reply[:MAX_REPLY_LENGTH].rstrip() + "…"
    await message.answer(reply)


@dp.message()
async def on_other(message: types.Message) -> None:
    await message.answer("Я понимаю только текстовые сообщения 🙂 Напиши что-нибудь словами.")


async def main() -> None:
    if not TOKEN:
        raise SystemExit(
            "Не найден токен бота.\n"
            "Создай файл .env рядом с bot.py и добавь строку:\n"
            "BOT_TOKEN=123456:AA..."
        )

    bot = Bot(token=TOKEN)
    # Публичное меню команд. Секретной /opa здесь нет — она не отображается.
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Начать общение"),
            BotCommand(command="help", description="Что я умею"),
            BotCommand(command="reset", description="Очистить память диалога"),
            BotCommand(command="joke", description="Шутка"),
            BotCommand(command="fact", description="Интересный факт"),
        ]
    )
    if AI_ENABLED:
        logger.info("ИИ включён: %s (%s)", AI_MODEL, AI_BASE_URL)
    else:
        logger.info("ИИ отключён: добавь AI_API_KEY в .env, чтобы включить.")
    logger.info("Бот запущен. Остановить — Ctrl+C.")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as error:
        if str(error):
            print(error)
