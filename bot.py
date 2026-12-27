import asyncio
import json
import logging
import os
import random
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    WebAppInfo,
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN", "TOKEN_BU_YERGA")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://mlbb-nmbot.onrender.com/")

# 100+ geroy bazasini JSON fayldan yuklash
with open("heroes_data.json", "r", encoding="utf-8") as f:
    HEROES = json.load(f)

ROLES = ["Fighter", "Assassin", "Mage", "Marksman", "Tank", "Support"]

TEAM_MODES = {
    "solo": (
        "👤 <b>SOLO RANK uchun eng yaxshi geroylar:</b>\n"
        "<i>(O‘zingiz o‘yinni ko‘tarish — carry qilish — uchun)</i>\n\n"
        "⚔️ <b>Jungler:</b> Hayabusa, Ling, Nolan, Julian, Aamon, Saber\n"
        "🛡 <b>EXP Lane:</b> Yu Zhong, Dyrroth, Arlott, X.Borg, Lapu-Lapu, Terizla\n"
        "🏹 <b>Gold Lane:</b> Brody, Granger, Wanwan, Beatrix, Clint, Melissa\n"
        "🔮 <b>Mid Lane:</b> Kagura, Vexana, Nana, Xavier, Lunox, Cecilion\n\n"
        "💡 <b>Maslahat:</b> Solo’da jamoaga kamroq bog‘liq bo‘ladigan va minorani tez sindira oladigan geroylar oling."
    ),
    "duo": (
        "👥 <b>DUO (2 kishi) uchun eng kuchli bog‘lamalar:</b>\n\n"
        "• <b>Angela + Ling / Hayabusa / Yu Zhong</b> — o‘ldirib bo‘lmaydigan hujum.\n"
        "• <b>Tigreal / Atlas + Vexana / Odette / Guinevere</b> — jangni bitta komboda yutish.\n"
        "• <b>Floryn / Estes + Brody / Miya / Karrie</b> — doimiy jon tiklash va himoya.\n"
        "• <b>Franco / Kaja + Saber / Eudora</b> — raqibning eng kuchli geroyini bir zumda o‘chirish.\n\n"
        "💡 <b>Maslahat:</b> Biringiz Roam (yordamchi), ikkinchingiz Jungler yoki Gold Lane oling."
    ),
    "squad": (
        "🏆 <b>SQUAD (5 kishi) uchun muvozanatli jamoa tarkibi:</b>\n\n"
        "1️⃣ <b>Meta Combo (Teamfight):</b>\n"
        "• EXP: Terizla / Yu Zhong\n"
        "• Jungle: Hayabusa / Ling / Fredrinn\n"
        "• Mid: Vexana / Novaria / Valentina\n"
        "• Gold: Brody / Claude / Beatrix\n"
        "• Roam: Tigreal / Atlas / Diggie / Mathilda\n\n"
        "2️⃣ <b>Tez bosim (Early Aggression):</b>\n"
        "• EXP: Dyrroth / Arlott\n"
        "• Jungle: Nolan / Fanny / Martis\n"
        "• Mid: Kagura / Lylia / Pharsa\n"
        "• Gold: Wanwan / Brody / Karrie\n"
        "• Roam: Khufra / Franco / Chou\n\n"
        "💡 <b>Maslahat:</b> Squad o‘yinida albatta 1 ta kuchli tank/CC, 1 ta anti-heal va Lord/Turtle ustida sinxron harakat bo‘lsin."
    ),
}


def find_hero(query: str):
    q = query.strip().lower()
    for hero_id, data in HEROES.items():
        if q == hero_id or q == data["name"].lower() or q in data.get("aliases", []):
            return hero_id, data
    for hero_id, data in HEROES.items():
        if q in hero_id or any(q in a for a in data.get("aliases", [])):
            return hero_id, data
    return None, None


def format_hero_text(data: dict) -> str:
    counters = "\n".join([f"• {c}" for c in data["counters"]])
    items = ", ".join(data["items"])
    return (
        f"🛡 <b>{data['name']}</b> ({data['role']}) — Counter Pick\n\n"
        f"⚔️ <b>Qarshi eng yaxshi geroylar:</b>\n{counters}\n\n"
        f"🎒 <b>Tavsiya etilgan predmetlar:</b>\n{items}\n\n"
        f"💡 <b>Maslahat:</b>\n{data['tip']}"
    )


def get_main_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="📱 Mini App ochish", web_app=WebAppInfo(url=WEBAPP_URL))],
        [
            InlineKeyboardButton(text="👤 Solo", callback_data="team:solo"),
            InlineKeyboardButton(text="👥 Duo", callback_data="team:duo"),
            InlineKeyboardButton(text="🏆 Squad", callback_data="team:squad"),
        ],
    ]
    for r in ROLES:
        buttons.append([InlineKeyboardButton(text=f"🎭 {r}", callback_data=f"role:{r}")])
    buttons.append([InlineKeyboardButton(text="🎲 Tasodifiy geroy", callback_data="random_hero")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_team_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👤 Solo", callback_data="team:solo"),
            InlineKeyboardButton(text="👥 Duo", callback_data="team:duo"),
            InlineKeyboardButton(text="🏆 Squad", callback_data="team:squad"),
        ],
        [InlineKeyboardButton(text="⬅️ Asosiy menyu", callback_data="back_roles")]
    ])


def get_heroes_by_role_keyboard(role: str) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for hero_id, data in HEROES.items():
        if data["role"] == role:
            row.append(InlineKeyboardButton(text=data["name"], callback_data=f"hero:{hero_id}"))
            if len(row) == 2:
                buttons.append(row)
                row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="⬅️ Asosiy menyu", callback_data="back_roles")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        f"Assalomu alaykum! 🎮 <b>MLBB Counter Pick</b> botiga xush kelibsiz.\n"
        f"Bazada jami <b>{len(HEROES)} ta</b> geroy mavjud!\n\n"
        "• Raqib geroy nomini yozing (masalan: <i>chong</i>, <i>pako</i>, <i>ling</i>)\n"
        "• Yoki quyidagi tugmalardan foydalaning:",
        reply_markup=get_main_keyboard()
    )


@dp.message(Command("team"))
async def cmd_team(message: Message):
    await message.answer("Qaysi rejim uchun geroy tavsiyasini ko‘rmoqchisiz?", reply_markup=get_team_keyboard())


@dp.message(Command("roles"))
async def cmd_roles(message: Message):
    await message.answer("Geroy rolini tanlang:", reply_markup=get_main_keyboard())


@dp.message(Command("random"))
async def cmd_random(message: Message):
    _, data = random.choice(list(HEROES.items()))
    await message.answer(format_hero_text(data))


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📖 <b>Botdan foydalanish:</b>\n\n"
        "1. Geroy nomini oddiy xabar qilib yozing (lotin yoki kirillda).\n"
        "2. /team — Solo, Duo va Squad uchun tavsiyalar.\n"
        "3. /roles — rollar bo‘yicha ko‘rish.\n"
        "4. /random — tasodifiy geroy tahlili.\n"
        "5. <b>Guruhlarda ishlash:</b> Istalgan guruhda <code>@bot_nomi chong</code> deb yozsangiz ham ishlaydi."
    )


@dp.callback_query(F.data == "back_roles")
async def back_roles(call: CallbackQuery):
    await call.message.edit_text("Asosiy menyu:", reply_markup=get_main_keyboard())
    await call.answer()


@dp.callback_query(F.data.startswith("team:"))
async def team_callback(call: CallbackQuery):
    mode = call.data.split(":")[1]
    text = TEAM_MODES.get(mode, "Ma’lumot topilmadi.")
    await call.message.edit_text(text, reply_markup=get_team_keyboard())
    await call.answer()


@dp.callback_query(F.data == "random_hero")
async def random_hero_cb(call: CallbackQuery):
    _, data = random.choice(list(HEROES.items()))
    await call.message.answer(format_hero_text(data))
    await call.answer()


@dp.callback_query(F.data.startswith("role:"))
async def role_callback(call: CallbackQuery):
    role = call.data.split(":")[1]
    await call.message.edit_text(
        f"🎭 <b>{role}</b> geroylari:",
        reply_markup=get_heroes_by_role_keyboard(role)
    )
    await call.answer()


@dp.callback_query(F.data.startswith("hero:"))
async def hero_callback(call: CallbackQuery):
    hero_id = call.data.split(":")[1]
    data = HEROES.get(hero_id)
    if data:
        await call.message.answer(format_hero_text(data))
    await call.answer()


@dp.inline_query()
async def inline_search(query: InlineQuery):
    q = query.query.strip().lower()
    results = []
    for hero_id, data in HEROES.items():
        if not q or q in hero_id or q in data["name"].lower() or any(q in a for a in data.get("aliases", [])):
            results.append(
                InlineQueryResultArticle(
                    id=hero_id,
                    title=f"{data['name']} ({data['role']})",
                    description=f"Qarshi: {', '.join(c.split('—')[0].strip() for c in data['counters'])}",
                    input_message_content=InputTextMessageContent(
                        message_text=format_hero_text(data),
                        parse_mode=ParseMode.HTML
                    ),
                )
            )
        if len(results) >= 15:
            break
    await query.answer(results, cache_time=60)


@dp.message(F.text)
async def search_hero(message: Message):
    hero_id, data = find_hero(message.text)
    if data:
        await message.answer(format_hero_text(data))
    else:
        await message.answer(
            "Bu geroy bazada hozircha topilmadi.\n"
            "Rollar yoki Mini App orqali qidirib ko‘ring:",
            reply_markup=get_main_keyboard()
        )


async def handle_health(request):
    if os.path.exists("index.html"):
        return web.FileResponse("index.html")
    return web.Response(text="Bot ishlayapti!")


async def handle_api_heroes(request):
    return web.json_response(HEROES)


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/api/heroes", handle_api_heroes)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    logging.basicConfig(level=logging.INFO)
    await start_web_server()
    bot = Bot(
        token=TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    print(f"Bot {len(HEROES)} ta geroy bilan ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
,
        "role": "Mage",
        "aliases": ["kagura", "кагура"],
        "counters": [
            "Gusion — soyabonini ishlatishga ulgurmasdan yo‘q qiladi.",
            "Hayabusa — bir kombo bilan o‘ldiradi.",
            "Athena's Shield — hamma zararini keskin kamaytiradi."
        ],
        "items": ["Athena's Shield", "Radiant Armor", "Tough Boots"],
        "tip": "Soyaboni qo‘lida bo‘lmagan paytda unga hujum qilish osonroq."
    },
    "nana": {
        "name": "Nana",
        "role": "Mage",
        "aliases": ["nana", "нана"],
        "counters": [
            "Hayabusa — passivkasini tushirib, keyin o‘ldiradi.",
            "Lancelot — 2-skilli bilan Molinadan qochadi.",
            "Kagura — masofadan bosim o‘tkazadi."
        ],
        "items": ["Athena's Shield", "Tough Boots", "Winter Crown"],
        "tip": "Molina (mushuk) ga tushmaslik uchun uni boshqa narsaga sarflashini kuting."
    }
}

ROLES = ["Fighter", "Assassin", "Mage", "Marksman", "Tank"]


def find_hero(query: str):
    q = query.strip().lower()
    for hero_id, data in HEROES.items():
        if q == hero_id or q == data["name"].lower() or q in data["aliases"]:
            return hero_id, data
    for hero_id, data in HEROES.items():
        if q in hero_id or any(q in a for a in data["aliases"]):
            return hero_id, data
    return None, None


def format_hero_text(data: dict) -> str:
    counters = "\n".join([f"• {c}" for c in data["counters"]])
    items = ", ".join(data["items"])
    return (
        f"🛡 <b>{data['name']}</b> ({data['role']}) — Counter Pick\n\n"
        f"⚔️ <b>Qarshi eng yaxshi geroylar:</b>\n{counters}\n\n"
        f"🎒 <b>Tavsiya etilgan predmetlar:</b>\n{items}\n\n"
        f"💡 <b>Maslahat:</b>\n{data['tip']}"
    )


def get_roles_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"🎭 {r}", callback_data=f"role:{r}")]
        for r in ROLES
    ]
    buttons.append([InlineKeyboardButton(text="🎲 Tasodifiy geroy", callback_data="random_hero")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_heroes_by_role_keyboard(role: str) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for hero_id, data in HEROES.items():
        if data["role"] == role:
            row.append(InlineKeyboardButton(text=data["name"], callback_data=f"hero:{hero_id}"))
            if len(row) == 2:
                buttons.append(row)
                row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="⬅️ Rollarga qaytish", callback_data="back_roles")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Assalomu alaykum! 🎮 <b>MLBB Counter Pick</b> botiga xush kelibsiz.\n\n"
        "• Raqib geroy nomini yozing (masalan: <i>chong</i>, <i>pako</i>, <i>ling</i>)\n"
        "• Yoki quyidagi rollardan birini tanlang:",
        reply_markup=get_roles_keyboard()
    )


@dp.message(Command("roles"))
async def cmd_roles(message: Message):
    await message.answer("Geroy rolini tanlang:", reply_markup=get_roles_keyboard())


@dp.message(Command("random"))
async def cmd_random(message: Message):
    _, data = random.choice(list(HEROES.items()))
    await message.answer(format_hero_text(data))


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📖 <b>Botdan foydalanish:</b>\n\n"
        "1. Geroy nomini oddiy xabar qilib yozing (lotin yoki kirillda).\n"
        "2. /roles — rollar bo‘yicha ko‘rish.\n"
        "3. /random — tasodifiy geroy tahlili.\n"
        "4. <b>Guruhlarda ishlash:</b> Istalgan guruhda <code>@bot_nomi chong</code> deb yozsangiz ham ishlaydi (BotFather’da Inline mode yoqilgan bo‘lishi kerak)."
    )


@dp.callback_query(F.data == "back_roles")
async def back_roles(call: CallbackQuery):
    await call.message.edit_text("Geroy rolini tanlang:", reply_markup=get_roles_keyboard())
    await call.answer()


@dp.callback_query(F.data == "random_hero")
async def random_hero_cb(call: CallbackQuery):
    _, data = random.choice(list(HEROES.items()))
    await call.message.answer(format_hero_text(data))
    await call.answer()


@dp.callback_query(F.data.startswith("role:"))
async def role_callback(call: CallbackQuery):
    role = call.data.split(":")[1]
    await call.message.edit_text(
        f"🎭 <b>{role}</b> geroylari:",
        reply_markup=get_heroes_by_role_keyboard(role)
    )
    await call.answer()


@dp.callback_query(F.data.startswith("hero:"))
async def hero_callback(call: CallbackQuery):
    hero_id = call.data.split(":")[1]
    data = HEROES.get(hero_id)
    if data:
        await call.message.answer(format_hero_text(data))
    await call.answer()


# Guruhlarda ishlash uchun Inline Mode
@dp.inline_query()
async def inline_search(query: InlineQuery):
    q = query.query.strip().lower()
    results = []
    for hero_id, data in HEROES.items():
        if not q or q in hero_id or q in data["name"].lower() or any(q in a for a in data["aliases"]):
            results.append(
                InlineQueryResultArticle(
                    id=hero_id,
                    title=f"{data['name']} ({data['role']})",
                    description=f"Qarshi: {', '.join(c.split('—')[0].strip() for c in data['counters'])}",
                    input_message_content=InputTextMessageContent(
                        message_text=format_hero_text(data),
                        parse_mode=ParseMode.HTML
                    ),
                )
            )
        if len(results) >= 15:
            break
    await query.answer(results, cache_time=60)


@dp.message(F.text)
async def search_hero(message: Message):
    hero_id, data = find_hero(message.text)
    if data:
        await message.answer(format_hero_text(data))
    else:
        await message.answer(
            "Bu geroy bazada hozircha topilmadi.\n"
            "Rollar orqali qidirib ko‘ring:",
            reply_markup=get_roles_keyboard()
        )


async def handle_health(request):
    return web.Response(text="Bot ishlayapti!")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    logging.basicConfig(level=logging.INFO)
    await start_web_server()
    bot = Bot(
        token=TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    print("Bot Render serverida muvaffaqiyatli ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
    
