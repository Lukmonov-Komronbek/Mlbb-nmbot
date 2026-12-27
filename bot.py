import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Tokenni Render Environment Variables dan oladi (xavfsiz usul)
# Agar lokal test qilmoqchi bo'lsangiz, TOKEN o'rniga to'g'ridan-to'g'ri yozishingiz ham mumkin
TOKEN = os.getenv("BOT_TOKEN", "TOKEN_BU_YERGA")

# Hamma geroylar bazasi
HEROES = {
    "yu_zhong": {
        "name": "Yu Zhong",
        "aliases": ["yu zhong", "yuzhong", "chong", "чонг", "ю чжун", "ajdar"],
        "counters": [
            "Dyrroth — zirhni keskin kamaytiradi, 1v1 da yutadi.",
            "Baxia — passivkasi bilan jon tiklashni (vampirizmni) 50% ga tushiradi.",
            "X.Borg — masofadan true damage bilan qiynaydi."
        ],
        "items": ["Dominance Ice", "Sea Halberd", "Glowing Wand"],
        "tip": "Erta o‘yinda uning passivkasi to‘lguncha uzoq jang qilmang. Qisqa zarbalar berib qoching."
    },
    "paquito": {
        "name": "Paquito",
        "aliases": ["paquito", "pako", "pakito", "пакито", "пако"],
        "counters": [
            "Phoveus — Paquito har sakraganda Phoveusning ultasi ishlaydi.",
            "Esmeralda — Paquitoning qalqonlarini o‘ziga yutib oladi.",
            "Khufra — dashlarini to‘xtatib qoladi."
        ],
        "items": ["Antique Cuirass", "Dominance Ice", "Blade Armor"],
        "tip": "U bilan uzoq 1v1 jang qilmang. Skillarini behuda sarflagach hujumga o‘ting."
    },
    "phoveus": {
        "name": "Phoveus",
        "aliases": ["phoveus", "foveus", "фовеус", "фови"],
        "counters": [
            "Esmeralda — qalqonini yutib, 1v1 da bosim o‘tkazadi.",
            "Dyrroth — dash qilmasdan ham katta zarar yetkazadi.",
            "Karrie — true damage bilan tez eritadi."
        ],
        "items": ["Sea Halberd", "Dominance Ice", "Radiant Armor"],
        "tip": "Phoveusga qarshi iloji boricha sakrash/dash ko‘p bo‘lgan geroylar olmang."
    },
    "fanny": {
        "name": "Fanny",
        "aliases": ["fanny", "fanni", "фанни", "фани"],
        "counters": [
            "Khufra — to‘pi bilan troslarini (kabelini) uzib qo‘yadi.",
            "Franco — ultasi bilan qotirib qo‘yadi (Suppress).",
            "Saber — bir kombo bilan yo‘q qiladi."
        ],
        "items": ["Antique Cuirass", "Wind of Nature", "Winter Crown"],
        "tip": "Erta o‘yinda uning Moviy Baffini (Blue Buff) olib qo‘ysangiz, energiyasiz kuchsizlanadi."
    },
    "dyrroth": {
        "name": "Dyrroth",
        "aliases": ["dyrroth", "dirot", "дирот", "дыррот"],
        "counters": [
            "Argus — ultasi paytida o‘lmaydi va Dyrrothni qayta o‘ldiradi.",
            "Guinevere — tezda havoga ko‘tarib kombo bilan yo‘q qiladi.",
            "Minsitthar — ultasi ichida Dyrrothning 2-skillini bloklaydi."
        ],
        "items": ["Dominance Ice", "Antique Cuirass", "Wind of Nature"],
        "tip": "Erta o‘yinda 1v1 chiqmang. Uning 2-skilli (zirh sindirishi) o‘tib ketgach hujum qiling."
    },
    "gusion": {
        "name": "Gusion",
        "aliases": ["gusion", "gushon", "гусион", "гусь"],
        "counters": [
            "Minsitthar — ultasi bilan Gusionning sakrashini to‘xtatadi.",
            "Khufra — kombinatsiyasini buzib qo‘yadi.",
            "Lolita — qalqoni bilan Gusionning pichoqlarini qaytaradi."
        ],
        "items": ["Athena's Shield", "Radiant Armor", "Winter Crown"],
        "tip": "Pichoqlari tegsa, to‘g‘ri chiziqdan chetga (yon tomonga) qochishga harakat qiling."
    },
    "tigreal": {
        "name": "Tigreal",
        "aliases": ["tigreal", "tigril", "тигрил", "тигр"],
        "counters": [
            "Diggie — ultasi bilan Tigrealning hamma nazoratini (CC) bekor qiladi.",
            "Valir — 2-skilli bilan itarib yuborib, kombosini buzadi.",
            "Akai — ultasi bilan uni jangdan chiqarib tashlaydi."
        ],
        "items": ["Tough Boots", "Purify (spell)", "Immortality"],
        "tip": "Bir joyda to‘planib turmang va butazorlarga (kustlarga) ehtiyotkorlik bilan kiring."
    },
    "layla": {
        "name": "Layla",
        "aliases": ["layla", "leyla", "лайла", "лейла"],
        "counters": [
            "Hayabusa — bir zumda yaqinlashib yo‘q qiladi.",
            "Saber — butazor ichidan chiqib ultasi bilan oladi.",
            "Natalia — ko‘rinmas bo‘lib orqasidan hujum qiladi."
        ],
        "items": ["Blade Armor", "Dominance Ice", "Twilight Armor"],
        "tip": "O‘yinni kech (late game) bosqichga cho‘zmang. Erta o‘yinda unga bosim o‘tkazing."
    },
    "miya": {
        "name": "Miya",
        "aliases": ["miya", "мия", "miyya"],
        "counters": [
            "Belerick — passivkasi bilan Miyaning o‘z zarbasini o‘ziga qaytaradi.",
            "Saber — ultasi bilan bir zumda yo‘q qiladi.",
            "Karina — 1-skilli bilan oddiy zarbalarga immunitet oladi."
        ],
        "items": ["Blade Armor", "Dominance Ice", "Wind of Nature"],
        "tip": "Qochish uchun ultasini ishlatgandan keyin hujum qiling, oldin nazorat (stun) saqlab turing."
    },
    "franco": {
        "name": "Franco",
        "aliases": ["franco", "franko", "франко", "франк"],
        "counters": [
            "Diggie — ilmog‘idan (hook) tashqari boshqa CC lardan qutqaradi.",
            "Tigreal — o‘zi ilmog‘iga tushib, raqib jamoasiga ultasini beradi.",
            "Wanwan — 2-skilli bilan tez harakatlanib hookdan qochadi."
        ],
        "items": ["Tough Boots", "Immortality", "Antique Cuirass"],
        "tip": "Minionlar ortida yuring va to‘g‘ri chiziq bo‘ylab harakatlanmang."
    },
    "aldous": {
        "name": "Aldous",
        "aliases": ["aldous", "aldos", "алдоус", "алдос"],
        "counters": [
            "Lunox — ultasi bilan zarbasidan qochib, o‘zini tez o‘ldiradi.",
            "Masha — qalin HP bilan zarbasini ko‘taradi.",
            "Akai — Aldous uchib kelishi bilan devorga qisib qo‘yadi."
        ],
        "items": ["Wind of Nature", "Winter Crown", "Twilight Armor"],
        "tip": "Erta o‘yinda uning stek (stack) yig‘ishiga yo‘l qo‘ymang, laynidan siqib chiqaring."
    },
    "hayabusa": {
        "name": "Hayabusa",
        "aliases": ["hayabusa", "xayabusa", "хаябуса", "хая"],
        "counters": [
            "Saber — soyasidan chiqishi bilan ultasini beradi.",
            "Khufra — soyalarga sakrashini to‘xtatadi.",
            "Minsitthar — ultasi ichida soyasiga sakray olmaydi."
        ],
        "items": ["Wind of Nature", "Winter Crown", "Antique Cuirass"],
        "tip": "Ultasini bosganda minionlar yoki jamoadoshlaringiz yonida turing — zarar bo‘linadi."
    }
}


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
        f"🛡 <b>{data['name']} — Counter Pick tahlili</b>\n\n"
        f"⚔️ <b>Qarshi eng yaxshi geroylar:</b>\n{counters}\n\n"
        f"🎒 <b>Tavsiya etilgan predmetlar:</b>\n{items}\n\n"
        f"💡 <b>Maslahat:</b>\n{data['tip']}"
    )


def get_quick_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for hero_id, data in HEROES.items():
        row.append(InlineKeyboardButton(text=data["name"], callback_data=f"hero:{hero_id}"))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Assalomu alaykum! 🎮 <b>MLBB Counter Pick</b> botiga xush kelibsiz.\n\n"
        "Raqib olgan geroy nomini yozing (masalan: <i>chong</i>, <i>pako</i>, <i>dirot</i>) "
        "yoki quyidagi tugmalardan birini tanlang:",
        reply_markup=get_quick_keyboard()
    )


@dp.callback_query(F.data.startswith("hero:"))
async def hero_callback(call: CallbackQuery):
    hero_id = call.data.split(":")[1]
    data = HEROES.get(hero_id)
    if data:
        await call.message.answer(format_hero_text(data))
    await call.answer()


@dp.message(F.text)
async def search_hero(message: Message):
    hero_id, data = find_hero(message.text)
    if data:
        await message.answer(format_hero_text(data))
    else:
        await message.answer(
            "Bu geroy bazada hozircha topilmadi.\n"
            "Mavjud geroylardan birini tanlab ko‘ring:",
            reply_markup=get_quick_keyboard()
        )


# Render uxlab qolmasligi uchun kichik veb-server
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
    
