import time
import logging
from telebot import types
from telebot.apihelper import ApiTelegramException

from bot.config import bot, ADMIN_ID
from bot.database import returning_users, bot_images

logger = logging.getLogger(__name__)

# --- Конфигурация интерфейса администратора ---
ADMIN_IMAGE_NAMES = {
    "main": "Главное меню", "about": "О программе", "contacts": "Контакты",
    "study_main": "Чему научим (Главная)", "study_phil": "Этика/Фил",
    "study_biz": "Бизнес/ESG", "study_tech": "Технологии", "study_soft": "Софт-скиллы",
    "career_main": "Кем работать (Главная)", "career_prof": "Профессии",
    "career_projects": "Проекты", "career_practice": "Практика",
    "plan_main": "Учебный план", "chances_main": "Шансы (Главная)",
    "bonus": "Доп. баллы", "deadlines": "Дедлайны",
    "calc_start": "Кальк: Старт", "calc_inf": "Кальк: Инфа", "calc_hist": "Кальк: История",
    "calc_eng": "Кальк: Англ", "calc_other": "Кальк: Другой",
    "res_fail_min": "Рез: Не сдал пороги", "res_fail_score": "Рез: Не прошел",
    "res_contract": "Рез: Контракт", "res_budget": "Рез: Бюджет",
    "res_egg_0": "Рез: 0 баллов", "res_egg_300": "Рез: 300 баллов",
    "qa_start": "QA: Старт (Онбординг)", "qa_progress": "QA: Прогресс", 
    "qa_review": "QA: Отзыв", "qa_rating": "QA: Оценка", "qa_thanks": "QA: Спасибо", 
    "fallback": "Заглушка (Текст)"
}

# --- Массовая рассылка (Broadcast) ---

@bot.message_handler(commands=['broadcast'])
def broadcast_message(message):
    """
    Позволяет администратору отправить текстовое сообщение всем пользователям из базы returning_users.
    Использование: /broadcast Текст сообщения...
    """
    if str(message.from_user.id) != str(ADMIN_ID): 
        return
    
    text_to_send = message.text.replace('/broadcast', '').strip()
    if not text_to_send:
        bot.send_message(
            message.chat.id, 
            "❌ <b>Ошибка!</b> Напиши текст после команды.\nПример: <code>/broadcast Привет, абитуриенты!</code>", 
            parse_mode="HTML"
        )
        return
        
    bot.send_message(message.chat.id, f"⏳ Начинаю рассылку для {len(returning_users)} пользователей...")
    success, failed = 0, 0
    
    for cid in returning_users.keys():
        try:
            bot.send_message(int(cid), text_to_send, parse_mode="HTML")
            success += 1
            time.sleep(0.05)  # Предохранитель от блокировки Telegram API (Flood Control)
        except Exception:
            failed += 1
            
    bot.send_message(
        message.chat.id, 
        f"✅ <b>Рассылка завершена!</b>\nУспешно: {success}\nЗаблокировали бота: {failed}", 
        parse_mode="HTML"
    )

# --- Панель управления контентом (Замена обложек) ---

@bot.message_handler(commands=['admin'])
def admin_panel_start(message):
    """Открывает скрытое меню для замены изображений бота."""
    if str(message.from_user.id) != str(ADMIN_ID): 
        return
        
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    
    for key in bot_images.keys():
        readable_name = ADMIN_IMAGE_NAMES.get(key, key)
        buttons.append(types.InlineKeyboardButton(f"🖼 {readable_name}", callback_data=f"adm_{key}"))
        
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton("❌ Закрыть админку", callback_data="adm_close"))
    bot.send_message(
        message.chat.id, 
        "👑 <b>Панель администратора</b>\n\nКакую обложку хочешь обновить?", 
        parse_mode="HTML", 
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_"))
def process_admin_panel(call):
    """Обрабатывает выбор раздела для обновления картинки."""
    chat_id = call.message.chat.id
    if str(call.from_user.id) != str(ADMIN_ID): 
        return
        
    bot.answer_callback_query(call.id)

    if call.data == "adm_close":
        try: bot.delete_message(chat_id, call.message.message_id)
        except ApiTelegramException: pass
        return

    image_key = call.data.replace("adm_", "")
    readable_name = ADMIN_IMAGE_NAMES.get(image_key, image_key)
    
    msg = bot.send_message(
        chat_id, 
        f"Жду новую картинку для раздела <b>{readable_name}</b>...\n<i>Просто отправь мне фото в этот чат.</i>", 
        parse_mode="HTML"
    )
    bot.register_next_step_handler(msg, save_new_admin_photo, image_key, call.message.message_id)

def save_new_admin_photo(message, image_key, menu_msg_id):
    """Сохраняет file_id новой картинки в SQLite."""
    chat_id = message.chat.id
    
    if not message.photo:
        bot.send_message(chat_id, "❌ Это не фото. Обновление отменено.")
        return
        
    bot_images[image_key] = message.photo[-1].file_id
    
    # Зачистка временных сообщений (фото от админа и старое меню)
    try: bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: pass
    try: bot.delete_message(chat_id, menu_msg_id)
    except ApiTelegramException: pass
    
    readable_name = ADMIN_IMAGE_NAMES.get(image_key, image_key)
    bot.send_message(
        chat_id, 
        f"✅ Обложка <b>{readable_name}</b> успешно обновлена!", 
        parse_mode="HTML"
    )