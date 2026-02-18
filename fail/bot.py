import logging
import os
import re
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from collections import defaultdict

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot_log.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Константы
TELEGRAM_TOKEN = "8518067083:AAFsZk11i5Y3DM0zK-RPPJ0cnp2ZFP3GYT8"  # Получите токен у @BotFather
WORKING_DIRECTORY = './temp_files/'

# Создаем рабочую директорию
Path(WORKING_DIRECTORY).mkdir(parents=True, exist_ok=True)

# База данных для хранения выбора пользователей (в реальном приложении используйте БД)
user_choices = defaultdict(lambda: '.exe')

# Список доступных расширений с эмодзи и описанием
EXTENSION_CATEGORIES = {
    "📁 Архивы": {
        ".zip": "ZIP архив",
        ".rar": "RAR архив",
        ".7z": "7-Zip архив",
        ".tar": "TAR архив",
        ".gz": "GZIP архив"
    },
    "📄 Документы": {
        ".pdf": "PDF документ",
        ".docx": "Word документ",
        ".txt": "Текстовый файл",
        ".rtf": "Rich Text Format"
    },
    "🖼️ Изображения": {
        ".jpg": "JPEG изображение",
        ".png": "PNG изображение",
        ".gif": "GIF изображение",
        ".bmp": "Bitmap изображение"
    },
    "🎵 Аудио": {
        ".mp3": "MP3 аудио",
        ".wav": "WAV аудио",
        ".ogg": "OGG аудио"
    },
    "🎬 Видео": {
        ".mp4": "MP4 видео",
        ".avi": "AVI видео",
        ".mkv": "MKV видео"
    },
    "⚙️ Исполняемые": {
        ".exe": "Windows программа",
        ".bat": "Batch файл",
        ".sh": "Shell скрипт"
    },
    "💻 Код": {
        ".py": "Python скрипт",
        ".js": "JavaScript файл",
        ".html": "HTML документ"
    }
}

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    welcome_text = f"""
✨ *Добро пожаловать, {user.first_name}!* ✨

🤖 Я - бот для изменения расширений файлов!

📤 **Как это работает:**
1. Выберите целевое расширение
2. Отправьте мне файл
3. Получите файл с новым расширением

⚠️ **Внимание:** 
• Изменяется только расширение файла, не содержимое
• Используйте только для легальных целей
• Проверяйте файлы антивирусом

Выберите тип файла кнопками ниже или напишите /extensions для полного списка.
"""

    # Создаем клавиатуру с основными опциями
    keyboard = [
        [InlineKeyboardButton("📁 Архивы (.zip/.rar)", callback_data="category_📁 Архивы")],
        [InlineKeyboardButton("📄 Документы (.pdf/.docx)", callback_data="category_📄 Документы")],
        [InlineKeyboardButton("🖼️ Изображения (.jpg/.png)", callback_data="category_🖼️ Изображения")],
        [InlineKeyboardButton("⚙️ Исполняемые (.exe/.bat)", callback_data="category_⚙️ Исполняемые")],
        [InlineKeyboardButton("🎵 Аудио (.mp3/.wav)", callback_data="category_🎵 Аудио")],
        [InlineKeyboardButton("🎬 Видео (.mp4/.avi)", callback_data="category_🎬 Видео")],
        [InlineKeyboardButton("💻 Код (.py/.js)", callback_data="category_💻 Код")],
        [InlineKeyboardButton("📋 Все расширения", callback_data="show_all_extensions")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# Команда /extensions
async def extensions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = "📋 *Доступные расширения файлов:*\n\n"
    
    for category, extensions_dict in EXTENSION_CATEGORIES.items():
        text += f"*{category}:*\n"
        for ext, desc in extensions_dict.items():
            text += f"  • `{ext}` - {desc}\n"
        text += "\n"
    
    text += "\n📌 *Как выбрать расширение:*\n"
    text += "1. Нажмите /change чтобы выбрать из меню\n"
    text += "2. Или отправьте команду в формате: /set .zip"
    
    await update.message.reply_text(text, parse_mode='Markdown')

# Команда /change - изменить расширение
async def change_extension(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Создаем клавиатуру с категориями
    keyboard = []
    row = []
    
    for i, category in enumerate(EXTENSION_CATEGORIES.keys()):
        row.append(InlineKeyboardButton(category, callback_data=f"category_{category}"))
        if (i + 1) % 2 == 0:
            keyboard.append(row)
            row = []
    
    if row:
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="cancel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    current_ext = user_choices[update.effective_user.id]
    await update.message.reply_text(
        f"📁 *Текущее расширение:* `{current_ext}`\n\n"
        "Выберите категорию расширений:",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# Команда /set - установить конкретное расширение
async def set_extension(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text(
            "❌ *Использование:* `/set .расширение`\n"
            "Пример: `/set .zip` или `/set .pdf`",
            parse_mode='Markdown'
        )
        return
    
    ext = context.args[0].lower()
    
    # Проверяем, есть ли такое расширение в списке
    found = False
    for extensions_dict in EXTENSION_CATEGORIES.values():
        if ext in extensions_dict:
            found = True
            break
    
    if not found:
        # Разрешаем любые расширения, начинающиеся с точки
        if ext.startswith('.'):
            found = True
    
    if found:
        user_choices[update.effective_user.id] = ext
        await update.message.reply_text(
            f"✅ *Успешно!*\n"
            f"Теперь все файлы будут менять расширение на `{ext}`",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            f"❌ *Неверное расширение:* `{ext}`\n"
            f"Используйте /extensions чтобы увидеть доступные варианты",
            parse_mode='Markdown'
        )

# Команда /current - показать текущее расширение
async def current_extension(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    ext = user_choices[user_id]
    
    # Находим описание расширения
    description = "пользовательское расширение"
    for category, extensions_dict in EXTENSION_CATEGORIES.items():
        if ext in extensions_dict:
            description = extensions_dict[ext]
            break
    
    await update.message.reply_text(
        f"📁 *Текущее расширение:* `{ext}`\n"
        f"📝 *Описание:* {description}\n\n"
        f"Используйте /change чтобы изменить",
        parse_mode='Markdown'
    )

# Обработчик callback-запросов
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    data = query.data
    
    if data == "show_all_extensions":
        await extensions(update, context)
        return
    
    if data == "cancel":
        await query.edit_message_text("❌ Выбор расширения отменен")
        return
    
    if data.startswith("category_"):
        category = data.replace("category_", "")
        
        if category in EXTENSION_CATEGORIES:
            # Создаем клавиатуру с расширениями из этой категории
            keyboard = []
            extensions_dict = EXTENSION_CATEGORIES[category]
            
            for ext, desc in extensions_dict.items():
                keyboard.append([InlineKeyboardButton(
                    f"{ext} - {desc}",
                    callback_data=f"select_{ext}"
                )])
            
            keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_categories")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                f"📂 *{category}*\n\nВыберите расширение:",
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
    
    elif data.startswith("select_"):
        selected_ext = data.replace("select_", "")
        user_choices[user_id] = selected_ext
        
        # Находим описание
        description = ""
        for extensions_dict in EXTENSION_CATEGORIES.values():
            if selected_ext in extensions_dict:
                description = extensions_dict[selected_ext]
                break
        
        await query.edit_message_text(
            f"✅ *Расширение выбрано!*\n\n"
            f"📁 Тип: `{selected_ext}`\n"
            f"📝 Описание: {description}\n\n"
            f"Теперь отправьте мне файл, и я изменю его расширение на `{selected_ext}`",
            parse_mode='Markdown'
        )
    
    elif data == "back_to_categories":
        # Возвращаемся к выбору категорий
        keyboard = []
        row = []
        
        for i, category in enumerate(EXTENSION_CATEGORIES.keys()):
            row.append(InlineKeyboardButton(category, callback_data=f"category_{category}"))
            if (i + 1) % 2 == 0:
                keyboard.append(row)
                row = []
        
        if row:
            keyboard.append(row)
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_text(
            "Выберите категорию расширений:",
            reply_markup=reply_markup
        )

# Обработка всех файлов
async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    
    if update.message.document:
        file_obj = await update.message.document.get_file()
        original_filename = file_obj.file_path.split('/')[-1]
    elif update.message.photo:
        # Для фото берем последнее (самое качественное)
        file_obj = await update.message.photo[-1].get_file()
        original_filename = "photo.jpg"
    else:
        await update.message.reply_text("❌ Поддерживаются только документы и изображения")
        return
    
    # Получаем выбранное расширение пользователя
    target_ext = user_choices[user_id]
    
    # Сохраняем оригинальное расширение
    original_ext = os.path.splitext(original_filename)[1]
    
    # Создаем имя для временного файла
    temp_filename = WORKING_DIRECTORY + original_filename
    
    try:
        # Показываем статус
        status_msg = await update.message.reply_text(
            f"📥 *Загружаю файл...*\n"
            f"Оригинал: `{original_filename}`\n"
            f"Будет изменено на: `{target_ext}`",
            parse_mode='Markdown'
        )
        
        # Скачиваем файл
        await file_obj.download_to_drive(temp_filename)
        
        # Обновляем статус
        await status_msg.edit_text(
            f"✅ *Файл загружен!*\n"
            f"📁 Меняю расширение `{original_ext}` → `{target_ext}`",
            parse_mode='Markdown'
        )
        
        # Создаем новое имя файла
        new_filename = os.path.splitext(temp_filename)[0] + target_ext
        final_filename = os.path.basename(new_filename)
        
        # Переименовываем файл
        os.rename(temp_filename, new_filename)
        
        # Отправляем файл обратно
        with open(new_filename, 'rb') as file:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=file,
                filename=final_filename,
                caption=f"✅ Готово! Расширение изменено на `{target_ext}`",
                parse_mode='Markdown'
            )
        
        # Удаляем временный файл
        os.remove(new_filename)
        
    except Exception as e:
        logger.error(f"Ошибка обработки файла: {e}")
        await update.message.reply_text(
            "❌ *Произошла ошибка при обработке файла*\n"
            "Попробуйте еще раз или свяжитесь с администратором",
            parse_mode='Markdown'
        )
        
        # Очищаем временные файлы при ошибке
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

# Команда /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = """
📖 *Помощь по боту*

🔄 *Основные команды:*
/start - Начать работу с ботом
/change - Выбрать новое расширение
/current - Показать текущее расширение
/set .расширение - Установить конкретное расширение
/extensions - Показать все доступные расширения
/help - Эта справка

📁 *Как использовать:*
1. Выберите расширение через /change
2. Отправьте любой файл боту
3. Получите файл с измененным расширением

⚠️ *Важно:*
• Бот не изменяет содержимое файлов
• Изменяется только расширение
• Используйте для легальных целей

🤝 *Поддержка:*
Если возникли проблемы, свяжитесь с разработчиком.
"""
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

# Основная функция
def main() -> None:
    # Создаем приложение
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    # Добавляем обработчики команд
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("change", change_extension))
    app.add_handler(CommandHandler("set", set_extension))
    app.add_handler(CommandHandler("current", current_extension))
    app.add_handler(CommandHandler("extensions", extensions))
    app.add_handler(CommandHandler("help", help_command))
    
    # Добавляем обработчик кнопок
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # Добавляем обработчик файлов (документы и фото)
    app.add_handler(MessageHandler(
        filters.Document.ALL | filters.PHOTO,
        handle_file
    ))
    
    # Запускаем бота
    logger.info("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()