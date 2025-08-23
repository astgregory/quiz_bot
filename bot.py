import asyncio
import logging

from db import *
from config_reader import config
from aiogram import F
from aiogram import Bot, Dispatcher, types
from aiogram.filters.command import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from questions import quiz_data

logging.basicConfig(level=logging.INFO)

bot = Bot(token=config.bot_token.get_secret_value())
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = ReplyKeyboardBuilder()
    builder.add(types.KeyboardButton(text="Начать игру"))
    await message.answer("Добро пожаловать в квиз!", reply_markup=builder.as_markup(resize_keyboard=True))


@dp.message(F.text == "Начать игру")
@dp.message(Command("quiz"))
async def cmd_quiz(message: types.Message):
    await message.answer(f"Давайте начнем квиз!")
    await new_quiz(message)


async def new_quiz(message):
    '''Создание нового квиза'''
    user_id = message.from_user.id
    current_question_index = 0
    correct_answers = 0
    await update_quiz_index(user_id, current_question_index, correct_answers)
    await get_question(message, user_id)


async def get_question(message, user_id):
    '''Получение вопроса из базы данных и вывод вариантов на экран'''
    current_question_index = await get_quiz_index(user_id)
    correct_index = quiz_data[current_question_index]['correct_option']
    opts = quiz_data[current_question_index]['options']
    kb = generate_options_keyboard(opts, opts[correct_index])
    await message.answer(f"{quiz_data[current_question_index]['question']}", reply_markup=kb)


def generate_options_keyboard(answer_options, right_answer):
    '''Создание вариантной клавиатуры с формированием ответов'''
    builder = InlineKeyboardBuilder()
    for option in answer_options:
        builder.add(types.InlineKeyboardButton(
            text=option,
            callback_data="right_answer" if option == right_answer else "wrong_answer")
        )
    builder.adjust(1)
    return builder.as_markup()


@dp.callback_query(F.data == "right_answer")
async def right_answer(callback: types.CallbackQuery):
    await callback.bot.edit_message_reply_markup(
        chat_id=callback.from_user.id,
        message_id=callback.message.message_id,
        reply_markup=None
    )
    current_question_index = await get_quiz_index(callback.from_user.id)
    correct_answers = await get_correct_answers(callback.from_user.id)
    selected_option = callback.message.reply_markup.inline_keyboard[0][0].text
    await callback.message.answer(f"Вы выбрали: {selected_option}\nВерно!")
    correct_answers += 1
    current_question_index += 1
    await update_quiz_index(callback.from_user.id, current_question_index, correct_answers)
    if current_question_index < len(quiz_data):
        await get_question(callback.message, callback.from_user.id)
    else:
        builder = InlineKeyboardBuilder()
        builder.add(types.InlineKeyboardButton(text="Посмотреть статистику", callback_data="show_stats"))
        await callback.message.answer("Это был последний вопрос. Квиз завершен!",
                                      reply_markup=builder.as_markup(resize_keyboard=True))


@dp.callback_query(F.data == "wrong_answer")
async def wrong_answer(callback: types.CallbackQuery):
    await callback.bot.edit_message_reply_markup(
        chat_id=callback.from_user.id,
        message_id=callback.message.message_id,
        reply_markup=None
    )
    current_question_index = await get_quiz_index(callback.from_user.id)
    correct_answers = await get_correct_answers(callback.from_user.id)
    selected_option = callback.message.reply_markup.inline_keyboard[0][0].text
    correct_option = quiz_data[current_question_index]['correct_option']
    await callback.message.answer(
        f"Вы выбрали: {selected_option}\nНеправильно.\nПравильный ответ: {quiz_data[current_question_index]['options'][correct_option]}"
    )
    current_question_index += 1
    await update_quiz_index(callback.from_user.id, current_question_index, correct_answers)
    if current_question_index < len(quiz_data):
        await get_question(callback.message, callback.from_user.id)
    else:
        builder = InlineKeyboardBuilder()
        builder.add(types.InlineKeyboardButton(text="Посмотреть статистику", callback_data="show_stats"))
        await callback.message.answer("Это был последний вопрос. Квиз завершен!",
                                      reply_markup=builder.as_markup(resize_keyboard=True))


@dp.callback_query(F.data == "show_stats")
async def show_stats(callback: types.CallbackQuery):
    await cmd_stats(callback.message)


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    results = await get_sorted_quiz_results()
    if results:
        stats_message = "Статистика по квизу:\n"
        for rank, (user_id, correct_answers) in enumerate(results, start=1):
            stats_message += f"{rank}. Пользователь {user_id}: {correct_answers} правильных ответов\n"
    else:
        stats_message = "Нет данных о результатах квиза."

    await message.answer(stats_message)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(create_table())
    asyncio.run(main())
