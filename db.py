import aiosqlite


async def create_table():
    '''Создаем соединение с базой данных (если она не существует, то она будет создана) и создаём таблицы'''
    async with aiosqlite.connect('quiz_bot.db') as db:
        await db.execute(
            '''CREATE TABLE IF NOT EXISTS quiz_state (user_id INTEGER PRIMARY KEY, question_index INTEGER, correct_answers INTEGER)''')

        await db.commit()


async def update_quiz_index(user_id, index, correct_answers):
    '''Сохранение или обновление записи для заданного пользователя в таблицу базы данных'''
    async with aiosqlite.connect('quiz_bot.db') as db:
        await db.execute(
            'INSERT OR REPLACE INTO quiz_state (user_id, question_index, correct_answers) VALUES (?, ?, ?)',
            (user_id, index, correct_answers))
        await db.commit()


async def get_quiz_index(user_id):
    '''Получение записи для заданного пользователя'''
    async with aiosqlite.connect('quiz_bot.db') as db:
        async with db.execute('SELECT question_index FROM quiz_state WHERE user_id = (?)', (user_id,)) as cursor:
            results = await cursor.fetchone()
            if results is not None:
                return results[0]
            else:
                return 0


async def get_sorted_quiz_results():
    '''Получение отсортированной статистики всех игроков по правильным ответам'''
    async with aiosqlite.connect('quiz_bot.db') as db:
        async with db.execute('SELECT user_id, correct_answers FROM quiz_state') as cursor:
            results = await cursor.fetchall()
            sorted_results = sorted(results, key=lambda x: x[1], reverse=True)
            return sorted_results


async def get_correct_answers(user_id):
    '''Получение записи для заданного пользователя'''
    async with aiosqlite.connect('quiz_bot.db') as db:
        async with db.execute('SELECT correct_answers FROM quiz_state WHERE user_id = (?)', (user_id,)) as cursor:
            results = await cursor.fetchone()
            if results is not None:
                return results[0]
            else:
                return 0
