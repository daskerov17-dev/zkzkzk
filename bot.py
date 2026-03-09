import asyncio
import logging
import os
from html import escape

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

BOT_TOKEN = os.getenv("BOT_TOKEN", "8623241896:AAHziC-IEIv2dp038Pfqg52JyhjFwxPuLRc")
ADMIN_ID = int(os.getenv("ADMIN_ID", "1726516667"))
TASK_ARTICLE_URL = "https://telegra.ph/II-chellendzh-dlya-ZK-Mart-2026-03-09"

logging.basicConfig(level=logging.INFO)
router = Router()


class UploadStates(StatesGroup):
    waiting_full_name = State()
    waiting_task_choice = State()
    waiting_photo_task_1 = State()
    waiting_photo_task_2 = State()
    waiting_photo_task_3 = State()


def task_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📎 Прикрепить фото с задания №1", callback_data="task_1")],
            [InlineKeyboardButton(text="📎 Прикрепить фото с задания №2", callback_data="task_2")],
            [InlineKeyboardButton(text="📎 Прикрепить фото с задания №3", callback_data="task_3")],
        ]
    )


async def send_welcome_and_ask_name(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "✨ <b>Добро пожаловать в ИИ-челлендж!</b>\n\n"
        f"Сначала ознакомьтесь с заданием: {TASK_ARTICLE_URL}\n\n"
        "После этого отправьте, пожалуйста, свои <b>ФИО</b> одним сообщением.",
        disable_web_page_preview=True,
    )
    await state.set_state(UploadStates.waiting_full_name)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await send_welcome_and_ask_name(message, state)


@router.message(UploadStates.waiting_full_name)
async def get_full_name(message: Message, state: FSMContext) -> None:
    full_name = (message.text or "").strip()
    if len(full_name.split()) < 2:
        await message.answer(
            "Пожалуйста, укажите ФИО полностью. Например: <b>Иванов Иван Иванович</b>"
        )
        return

    await state.update_data(full_name=full_name)
    await state.set_state(UploadStates.waiting_task_choice)
    await message.answer(
        "Спасибо! Теперь выберите, фото к какому заданию хотите отправить:",
        reply_markup=task_keyboard(),
    )


@router.callback_query(F.data.in_({"task_1", "task_2", "task_3"}))
async def choose_task(callback: CallbackQuery, state: FSMContext) -> None:
    mapping = {
        "task_1": (UploadStates.waiting_photo_task_1, "№1"),
        "task_2": (UploadStates.waiting_photo_task_2, "№2"),
        "task_3": (UploadStates.waiting_photo_task_3, "№3"),
    }
    next_state, task_number = mapping[callback.data]
    await state.set_state(next_state)
    await callback.message.answer(
        f"Отправьте, пожалуйста, <b>фото с заданием {task_number}</b> одним сообщением."
    )
    await callback.answer()


async def process_photo_submission(message: Message, state: FSMContext, task_number: str) -> None:
    if not message.photo:
        await message.answer("Пожалуйста, отправьте именно фото, а не файл другого типа.")
        return

    data = await state.get_data()
    full_name = data.get("full_name", "ФИО не указаны")

    lines = [
        "🏆 <b>Новая работа участника</b>",
        "",
        f"<b>ФИО:</b> {escape(full_name)}",
        f"<b>Задание:</b> {task_number}",
    ]
    if message.from_user:
        lines.append(f"<b>Telegram ID:</b> <code>{message.from_user.id}</code>")
        if message.from_user.username:
            lines.append(f"<b>Username:</b> @{message.from_user.username}")
    admin_caption = "\n".join(lines)

    largest_photo = message.photo[-1]
    await message.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=largest_photo.file_id,
        caption=admin_caption,
    )

    await message.answer(
        "✅ Ваше задание передано админам, ожидайте результатов по окончанию конкурса, желаем только победы!"
    )
    await state.set_state(UploadStates.waiting_task_choice)
    await message.answer(
        "Если хотите, можете отправить фото и по другому заданию:",
        reply_markup=task_keyboard(),
    )


@router.message(UploadStates.waiting_photo_task_1, F.photo)
async def upload_task_1(message: Message, state: FSMContext) -> None:
    await process_photo_submission(message, state, "№1")


@router.message(UploadStates.waiting_photo_task_2, F.photo)
async def upload_task_2(message: Message, state: FSMContext) -> None:
    await process_photo_submission(message, state, "№2")


@router.message(UploadStates.waiting_photo_task_3, F.photo)
async def upload_task_3(message: Message, state: FSMContext) -> None:
    await process_photo_submission(message, state, "№3")


@router.message(
    UploadStates.waiting_photo_task_1,
    UploadStates.waiting_photo_task_2,
    UploadStates.waiting_photo_task_3,
)
async def wrong_content_type(message: Message) -> None:
    await message.answer("Сейчас ожидаю именно фотографию. Пришлите фото одним сообщением.")


async def main() -> None:
    if BOT_TOKEN == "PASTE_BOT_TOKEN_HERE":
        raise ValueError("Укажите BOT_TOKEN через переменную окружения или в файле .env")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
