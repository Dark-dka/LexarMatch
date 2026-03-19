from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from bot.keyboards.reply import main_menu_keyboard
from bot.keyboards.inline import vip_keyboard
from bot.texts import VIP_INFO, MAIN_MENU

router = Router(name="vip")


@router.message(F.text == "⭐️ VIP")
async def vip_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(VIP_INFO, parse_mode="HTML", reply_markup=vip_keyboard())


@router.message(F.text == "⚙️ Настройки")
async def settings_menu(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "⚙️ <b>Настройки</b>\n\nИспользуй раздел <b>👤 Мой профиль</b> для редактирования анкеты.",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "💬 Мои чаты")
async def my_chats(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "💬 <b>Мои чаты</b>\n\n"
        "Активный чат начинается автоматически после взаимного лайка (💑 Матч).\n"
        "Используй /stop для завершения чата и /report для жалобы.",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )
