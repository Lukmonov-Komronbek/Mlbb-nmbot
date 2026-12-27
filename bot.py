import asyncio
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
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

TOKEN = os.getenv("BOT_TOKEN", "TOKEN_BU_YERGA")

# Kengaytirilgan geroylar bazasi (20 ta mashhur geroy)
HEROES = {
    "yu_zhong": {
        "name": "Yu Zhong",
        "role": "Fighter",
        "aliases": ["yu zhong", "yuzhong", "chong", "чонг", "ю чжун", "ajdar"],
        "counters": [
            "Dyrroth — zirhni keskin kamaytiradi, 1v1 da yutadi.",
            "Baxia — passivkasi bilan jon tiklashni 50% ga tushiradi.",
            "X.Borg — masofadan true damage bilan qiynaydi."
        ],
        "items": ["Dominance Ice", "Sea Halberd", "Glowing Wand"],
        "tip": "Erta o‘yinda uning passivkasi to‘lguncha uzoq jang qilmang. Qisqa zarbalar berib qoching."
    },
    "paquito": {
        "name": "Paquito",
        "role": "Fighter",
        "aliases": ["paquito", "pako", "pakito", "пакито", "пако"],
        "counters": [
            "Phoveus — Paquito har sakraganda Phoveusning ultasi ishlaydi.",
            "Esmeralda — qalqonlarini o‘ziga yutib oladi.",
            "Khufra — dashlarini to‘xtatib qoladi."
        ],
        "items": ["Antique Cuirass", "Dominance Ice", "Blade Armor"],
        "tip": "U bilan uzoq 1v1 jang qilmang. Skillarini behuda sarflagach hujumga o‘ting."
    },
    "phoveus": {
        "name": "Phoveus",
        "role": "Fighter",
        "aliases": ["phoveus", "foveus", "фовеус", "фови"],
        "counters": [
            "Esmeralda — qalqonini yutib, 1v1 da bosim o‘tkazadi.",
            "Dyrroth — dash qilmasdan ham katta zarar yetkazadi.",
            "Karrie — true damage bilan tez eritadi."
        ],
        "items": ["Sea Halberd", "Dominance Ice", "Radiant Armor"],
        "tip": "Phoveusga qarshi iloji boricha sakrash/dash ko‘p bo‘lgan geroylar olmang."
    },
    "dyrroth": {
        "name": "Dyrroth",
        "role": "Fighter",
        "aliases": ["dyrroth", "dirot", "дирот", "дыррот"],
        "counters": [
            "Argus — ultasi paytida o‘lmaydi va Dyrrothni qayta o‘ldiradi.",
            "Guinevere — tezda havoga ko‘tarib kombo bilan yo‘q qiladi.",
            "Minsitthar — ultasi ichida 2-skillini bloklaydi."
        ],
        "items": ["Dominance Ice", "Antique Cuirass", "Wind of Nature"],
        "tip": "Erta o‘yinda 1v1 chiqmang. Uning 2-skilli (zirh sindirishi) o‘tib ketgach hujum qiling."
    },
    "aldous": {
        "name": "Aldous",
        "role": "Fighter",
        "aliases": ["aldous", "aldos", "алдоус", "алдос"],
        "counters": [
            "Lunox — ultasi bilan zarbasidan qochib, o‘zini tez o‘ldiradi.",
            "Masha — qalin HP bilan zarbasini ko‘taradi.",
            "Akai — Aldous uchib kelishi bilan devorga qisib qo‘yadi."
        ],
        "items": ["Wind of Nature", "Winter Crown", "Twilight Armor"],
        "tip": "Erta o‘yinda uning stek yig‘ishiga yo‘l qo‘ymang, laynidan siqib chiqaring."
    },
    "chou": {
        "name": "Chou",
        "role": "Fighter",
        "aliases": ["chou", "chou", "чоу", "шу"],
        "counters": [
            "Phoveus — dashlari tufayli doim ustunlik qiladi.",
            "Diggie — ultasi bilan Chouning ultasini bekor qiladi.",
            "Minsitthar — ultasi ichida Chou sakray olmaydi."
        ],
        "items": ["Antique Cuirass", "Tough Boots", "Immortality"],
        "tip": "Erta o‘yinda minorangizga (turret) yaqin turing — sizni tepib kirgiza olmasin."
    },
    "fanny": {
        "name": "Fanny",
        "role": "Assassin",
        "aliases": ["fanny", "fanni", "фанни", "фани"],
        "counters": [
            "Khufra — to‘pi bilan troslarini (kabelini) uzib qo‘yadi.",
            "Franco — ultasi bilan qotirib qo‘yadi (Suppress).",
            "Saber — bir kombo bilan yo‘q qiladi."
        ],
        "items": ["Antique Cuirass", "Wind of Nature", "Winter Crown"],
        "tip": "Erta o‘yinda uning Moviy Baffini (Blue Buff) olib qo‘ysangiz, energiyasiz kuchsizlanadi."
    },
    "gusion": {
        "name": "Gusion",
        "role": "Assassin",
        "aliases": ["gusion", "gushon", "гусион", "гусь"],
        "counters": [
            "Minsitthar — ultasi bilan Gusionning sakrashini to‘xtatadi.",
            "Khufra — kombinatsiyasini buzib qo‘yadi.",
            "Lolita — qalqoni bilan pichoqlarini qaytaradi."
        ],
        "items": ["Athena's Shield", "Radiant Armor", "Winter Crown"],
        "tip": "Pichoqlari tegsa, to‘g‘ri chiziqdan chetga (yon tomonga) qoching."
    },
    "hayabusa": {
        "name": "Hayabusa",
        "role": "Assassin",
        "aliases": ["hayabusa", "xayabusa", "хаябуса", "хая"],
        "counters": [
            "Saber — soyasidan chiqishi bilan ultasini beradi.",
            "Khufra — soyalarga sakrashini to‘xtatadi.",
            "Minsitthar — ultasi ichida soyasiga sakray olmaydi."
        ],
        "items": ["Wind of Nature", "Winter Crown", "Antique Cuirass"],
        "tip": "Ultasini bosganda minionlar yoki jamoadoshlaringiz yonida turing — zarar bo‘linadi."
    },
    "ling": {
        "name": "Ling",
        "role": "Assassin",
        "aliases": ["ling", "линг"],
        "counters": [
            "Kaja / Franco — ultasi bilan bir zumda to‘xtatadi.",
            "Khufra — devordan sakraganda ushlab qoladi.",
            "Saber — qilichlarini terishga ulgurmasdan yo‘q qiladi."
        ],
        "items": ["Antique Cuirass", "Wind of Nature", "Winter Crown"],
        "tip": "Fanny kabi, Ling ham Moviy Baffga (Blue Buff) juda bog‘liq."
    },
    "saber": {
        "name": "Saber",
        "role": "Assassin",
        "aliases": ["saber", "seyber", "сабер", "сейбер"],
        "counters": [
            "Diggie — ultasi bilan Saberdan qutqaradi.",
            "Argus — ultasi bilan tirik qoladi.",
            "Benedetta — 2-skilli bilan ultasidan himoyalanadi."
        ],
        "items": ["Antique Cuirass", "Wind of Nature", "Immortality"],
        "tip": "Yolg‘iz yurmang va butazorlardan uzoqroq turing."
    },
    "tigreal": {
        "name": "Tigreal",
        "role": "Tank",
        "aliases": ["tigreal", "tigril", "тигрил", "тигр"],
        "counters": [
            "Diggie — ultasi bilan hamma nazoratini (CC) bekor qiladi.",
            "Valir — 2-skilli bilan itarib yuborib, kombosini buzadi.",
            "Akai — ultasi bilan jangdan chiqarib tashlaydi."
        ],
        "items": ["Tough Boots", "Purify (spell)", "Immortality"],
        "tip": "Bir joyda to‘planib turmang va butazorlarga ehtiyotkorlik bilan kiring."
    },
    "franco": {
        "name": "Franco",
        "role": "Tank",
        "aliases": ["franco", "franko", "франко", "франк"],
        "counters": [
            "Diggie — hookdan tashqari boshqa CC lardan qutqaradi.",
            "Tigreal — o‘zi ilmog‘iga tushib, raqib jamoasiga ultasini beradi.",
            "Wanwan — 2-skilli bilan tez harakatlanib hookdan qochadi."
        ],
        "items": ["Tough Boots", "Immortality", "Antique Cuirass"],
        "tip": "Minionlar ortida yuring va to‘g‘ri chiziq bo‘ylab harakatlanmang."
    },
    "layla": {
        "name": "Layla",
        "role": "Marksman",
        "aliases": ["layla", "leyla", "лайла", "лейла"],
        "counters": [
            "Hayabusa — bir zumda yaqinlashib yo‘q qiladi.",
            "Saber — butazor ichidan chiqib ultasi bilan oladi.",
            "Natalia — ko‘rinmas bo‘lib orqasidan hujum qiladi."
        ],
        "items": ["Blade Armor", "Dominance Ice", "Twilight Armor"],
        "tip": "O‘yinni kech (late game) bosqichga cho‘zmang. Erta o‘yinda bosim o‘tkazing."
    },
    "miya": {
        "name": "Miya",
        "role": "Marksman",
        "aliases": ["miya", "мия", "miyya"],
        "counters": [
            "Belerick — passivkasi bilan Miyaning o‘z zarbasini o‘ziga qaytaradi.",
            "Saber — ultasi bilan bir zumda yo‘q qiladi.",
            "Karina — 1-skilli bilan oddiy zarbalarga immunitet oladi."
        ],
        "items": ["Blade Armor", "Dominance Ice", "Wind of Nature"],
        "tip": "Qochish uchun ultasini ishlatgandan keyin hujum qiling, oldin nazorat (stun) saqlang."
    },
    "granger": {
        "name": "Granger",
        "role": "Marksman",
        "aliases": ["granger", "grenjer", "грейнджер"],
        "counters": [
            "Lolita — qalqoni bilan hamma o‘qlarini qaytaradi.",
            "Hayabusa — orqasiga o‘tib bir kombo bilan oladi.",
            "Chou — yaqinlashib kombo bilan yo‘q qiladi."
        ],
        "items": ["Antique Cuirass", "Blade Armor", "Wind of Nature"],
        "tip": "1-skilli o‘qlari tugashini kutib, keyin hujum qiling."
    },
    "brody": {
        "name": "Brody",
        "role": "Marksman",
        "aliases": ["brody", "brodi", "броди"],
        "counters": [
            "Hayabusa — tez yaqinlashib ultasini beradi.",
            "Karrie — tez hujumi bilan ustunlik qiladi.",
            "Natalia — ko‘rinmas bo‘lib qiynaydi."
        ],
        "items": ["Antique Cuirass", "Dominance Ice", "Wind of Nature"],
        "tip": "Uning 4 ta belgisi (mark) yig‘ilmasdan jangdan chiqishga harakat qiling."
    },
    "wanwan": {
        "name": "Wanwan",
        "role": "Marksman",
        "aliases": ["wanwan", "vanvan", "ванван"],
        "counters": [
            "Phoveus — Wanwanning sakrashlari Phoveusga juda qulay.",
            "Khufra — harakatlarini to‘xtatadi.",
            "Franco — ultasi bilan ushlab qoladi."
        ],
        "items": ["Wind of Nature", "Winter Crown", "Dominance Ice"],
        "tip": "Zaif tomoningizni (weakness) unga qaratmang va ultasi ochilganda Winter Crown bosing."
    },
    "kagura": {
        "name": "Kagura",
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
    
