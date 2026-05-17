import io
import logging
from telebot import types
from telebot.apihelper import ApiTelegramException

from bot.config import bot, TEXTS, BASE_DIR
from bot.database import is_busy, bot_images, user_last_menu
from bot.utils import check_spam, mark_qa_progress
from bot.keyboards import get_docs_keyboard, get_deadlines_keyboard

logger = logging.getLogger(__name__)

# --- Обработка раздела "Учебный план" (PDF-документы) ---

@bot.callback_query_handler(func=lambda call: call.data == "btn_plan" or call.data.startswith("doc_"))
def process_documents(call):
    """Навигация по меню учебного плана и отправка PDF-файлов."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    
    message_id = call.message.message_id
    cid = str(chat_id)
    bot.answer_callback_query(call.id)

    try:
        # Открытие главного меню раздела
        if call.data == "btn_plan":
            mark_qa_progress(chat_id, 'plan')
            photo_id = bot_images.get("plan_main", bot_images.get("main"))
            markup = get_docs_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["plan"]["main"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
                
        # Запрос на скачивание конкретного документа
        elif call.data.startswith("doc_"):
            if chat_id in is_busy:
                bot.answer_callback_query(call.id, "⏳ Загружаю файл, подожди секунду...")
                return
                
            is_busy.add(chat_id) 
            try:
                bot.send_chat_action(chat_id, 'upload_document')
                
                documents = TEXTS["files"]["pdf"]
                file_name = documents.get(call.data)
                
                if file_name:
                    # Строим безопасный путь до папки docs/
                    file_path = BASE_DIR / "docs" / file_name
                    
                    try:
                        with open(file_path, 'rb') as pdf_file:
                            bot.send_document(chat_id, pdf_file, caption=TEXTS["plan"]["doc_caption"])
                        
                        # Удаляем старое меню и присылаем новое вниз, чтобы файл не затерялся
                        try: bot.delete_message(chat_id, message_id)
                        except ApiTelegramException: pass
                        
                        markup = get_docs_keyboard()
                        sent_msg = bot.send_photo(
                            chat_id, 
                            bot_images.get("plan_main", bot_images.get("main")), 
                            caption=TEXTS["plan"]["main"], 
                            parse_mode="HTML", 
                            reply_markup=markup
                        )
                        user_last_menu[cid] = sent_msg.message_id
                    except FileNotFoundError:
                        bot.send_message(chat_id, TEXTS["plan"]["doc_error"])
                        logger.error(f"PDF файл не найден по пути: {file_path}")
            finally:
                is_busy.discard(chat_id)
                
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_documents: {e}")

# --- Генерация и отправка календаря дедлайнов ---

@bot.callback_query_handler(func=lambda call: call.data == "btn_send_ics")
def send_ics_calendar(call):
    """Генерирует .ics файл на лету из JSON и отправляет пользователю."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    
    message_id = call.message.message_id
    cid = str(chat_id)
    bot.answer_callback_query(call.id)

    try:
        # Создаем виртуальный файл в оперативной памяти
        ics_content = TEXTS["files"]["ics_content"]
        ics_file = io.BytesIO(ics_content.encode('utf-8'))
        ics_file.name = TEXTS["files"]["ics_name"]
        
        bot.send_document(chat_id, ics_file, caption=TEXTS["chances"]["ics_caption"])
        
        try: bot.delete_message(chat_id, message_id)
        except ApiTelegramException: pass
            
        markup = get_deadlines_keyboard()
        sent_msg = bot.send_photo(
            chat_id, 
            bot_images.get("deadlines", bot_images.get("main")), 
            caption=TEXTS["chances"]["deadlines"], 
            parse_mode="HTML", 
            reply_markup=markup
        )
        user_last_menu[cid] = sent_msg.message_id
        
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в send_ics_calendar: {e}")