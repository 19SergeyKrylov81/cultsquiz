import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# --- Настройки ---
TOKEN = "ТОКЕН_ОТ_BOTFATHER"   # <-- вставь сюда свой токен
ADMIN_ID = 123456789            # <-- сюда твой Telegram ID (чтобы получать результаты)

# --- Вопросы (сюда вставим 25 вопросов) ---
QUIZ = [
    {
        "q": "Кто был основателем движения Свидетелей Иеговы?",
        "options": ["Джозеф Смит", "Чарльз Рассел", "Уильям Миллер", "Сергей Тороп"],
        "answer": 2
    },
    # ... (сюда пойдут все 25 вопросов по конспектам)
]

# --- Состояния ---
QUIZ_STATE = range(1)

# --- Лог ---
logging.basicConfig(level=logging.INFO)

# --- Хранилище ответов ---
user_data = {}

# --- Команда /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rules = (
        "📘 *Правила викторины*\n\n"
        "Вам будет задано 25 вопросов.\n"
        "У каждого вопроса 4 варианта ответа, только один правильный.\n"
        "За каждый правильный ответ вы получаете 4 балла.\n\n"
        "🏆 Оценка:\n"
        "- 70–79 баллов: Удовлетворительно\n"
        "- 80–89 баллов: Хорошо\n"
        "- 90–100 баллов: Отлично\n\n"
        "После прохождения вы увидите свой результат и список ошибок.\n\n"
        "👉 Чтобы начать, напишите *Поехали*"
    )
    await update.message.reply_text(rules, parse_mode="Markdown")

# --- Начало викторины ---
async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_data[chat_id] = {"score": 0, "q_index": 0, "mistakes": []}
    await ask_question(update, context)
    return QUIZ_STATE

# --- Задаём вопрос ---
async def ask_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    q_index = user_data[chat_id]["q_index"]

    if q_index >= len(QUIZ):
        await finish_quiz(update, context)
        return ConversationHandler.END

    question = QUIZ[q_index]
    reply_markup = ReplyKeyboardMarkup(
        [[str(i+1) for i in range(len(question["options"]))]], one_time_keyboard=True
    )
    text = f"❓ Вопрос {q_index+1}/{len(QUIZ)}:\n{question['q']}\n"
    for i, opt in enumerate(question["options"], 1):
        text += f"{i}. {opt}\n"
    await update.message.reply_text(text, reply_markup=reply_markup)

# --- Обработка ответа ---
async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    q_index = user_data[chat_id]["q_index"]
    answer = update.message.text.strip()

    if not answer.isdigit():
        await update.message.reply_text("Введите цифру от 1 до 4.")
        return QUIZ_STATE

    answer = int(answer)
    correct = QUIZ[q_index]["answer"]

    if answer == correct:
        user_data[chat_id]["score"] += 4
    else:
        user_data[chat_id]["mistakes"].append(QUIZ[q_index]["q"])

    user_data[chat_id]["q_index"] += 1
    await ask_question(update, context)
    return QUIZ_STATE

# --- Завершение ---
async def finish_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    score = user_data[chat_id]["score"]
    mistakes = user_data[chat_id]["mistakes"]

    if score >= 90:
        grade = "🌟 Отлично"
    elif score >= 80:
        grade = "👍 Хорошо"
    elif score >= 70:
        grade = "👌 Удовлетворительно"
    else:
        grade = "😔 Нужно повторить материал"

    result = f"✅ Викторина завершена!\nВаш результат: {score}/100\nОценка: {grade}\n"

    if mistakes:
        result += "\nВы ошиблись в вопросах:\n" + "\n".join([f"- {m}" for m in mistakes])

    await update.message.reply_text(result)

    # Отправка админу
    await context.bot.send_message(ADMIN_ID, f"Пользователь {chat_id} прошёл тест: {score}/100")

# --- Основной код ---
def main():
    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("(?i)поехали"), start_quiz)],
        states={QUIZ_STATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_answer)]},
        fallbacks=[],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv)

    app.run_polling()

if __name__ == "__main__":
    main()

