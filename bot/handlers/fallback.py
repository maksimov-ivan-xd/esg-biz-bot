import logging
from telebot.apihelper import ApiTelegramException

from bot.config import bot, ADMIN_ID
from bot.database import bot_images, user_last_menu
from bot.utils import check_spam
from bot.keyboards import get_main_menu_keyboard

logger = logging.getLogger(__name__)

# --- Глобальный перехватчик нецелевого ввода ---

@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'sticker', 'document', 'audio', 'video'])
def fallback_handler(message):
    """
    Перехватывает любой пользовательский ввод, не предусмотренный логикой кнопок или команд бота.
    Мягко указывает пользователю на необходимость использования Inline-клавиатуры.
    """
    chat_id = message.chat.id
    cid = str(chat_id)
    
    if check_spam(chat_id): 
        return
        
    # Исключение для администратора: пропускаем отправку фото для корректной работы панели /admin
    if str(message.from_user.id) == str(ADMIN_ID) and message.content_type == 'photo': 
        return 
    
    # Зачищаем "мусорное" сообщение от пользователя
    try: 
        bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: 
        pass
    
    # Удаляем предыдущее меню бота во избежание дублирования интерфейса
    if cid in user_last_menu:
        try: 
            bot.delete_message(chat_id, user_last_menu[cid])
        except ApiTelegramException: 
            pass
        
    photo_id = bot_images.get("fallback", bot_images.get("main"))
    text = (
        "🤖 <b>Ой, я пока понимаю только нажатия на кнопки!</b>\n\n"
        "Я просто бот, и свободный текст или картинки меня немного смущают. "
        "Выбери нужный раздел в меню ниже 👇"
    )
    markup = get_main_menu_keyboard(chat_id)
    
    sent_msg = bot.send_photo(
        chat_id, 
        photo_id, 
        caption=text, 
        parse_mode="HTML", 
        reply_markup=markup
    )
    user_last_menu[cid] = sent_msg.message_id