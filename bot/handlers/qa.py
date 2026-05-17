import logging
import threading
from telebot import types
from telebot.apihelper import ApiTelegramException

from bot.config import bot, TEXTS
from bot.database import qa_testers, bot_images, user_last_menu
from bot.utils import check_spam
from bot.services.notion import send_qa_to_notion
from bot.keyboards import get_main_menu_keyboard

logger = logging.getLogger(__name__)

# --- Обработка старта QA ---
@bot.callback_query_handler(func=lambda call: call.data == "qa_understood")
def process_qa_understood(call):
    """Подменяет онбординг QA на главное меню."""
    chat_id = call.message.chat.id
    bot.answer_callback_query(call.id)
    
    from bot.handlers.navigation import get_main_menu_text
    text = get_main_menu_text(chat_id, call.from_user, is_start=True)
    markup = get_main_menu_keyboard(chat_id)
    photo_id = bot_images.get("main")
    
    try:
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        bot.edit_message_media(media=media, chat_id=chat_id, message_id=call.message.message_id, reply_markup=markup)
    except ApiTelegramException: pass


# --- Обработка кнопок QA-режима ---

@bot.callback_query_handler(func=lambda call: call.data in ["qa_progress", "qa_finish"])
def process_qa_buttons(call):
    chat_id = call.message.chat.id
    cid = str(chat_id)
    
    if check_spam(chat_id): return
    bot.answer_callback_query(call.id)
    
    if cid not in qa_testers:
        return

    if call.data == "qa_progress":
        data = qa_testers[cid]
        markup = types.InlineKeyboardMarkup(row_width=1)
        
        if not data.get('about'): markup.add(types.InlineKeyboardButton("❌ О программе", callback_data="btn_about"))
        if not data.get('chances'): markup.add(types.InlineKeyboardButton("❌ Шансы поступить", callback_data="btn_chances"))
        if not data.get('study'): markup.add(types.InlineKeyboardButton("❌ Чему научим", callback_data="btn_study"))
        if not data.get('career'): markup.add(types.InlineKeyboardButton("❌ Кем работать", callback_data="btn_career"))
        if not data.get('plan'): markup.add(types.InlineKeyboardButton("❌ Учебный план", callback_data="btn_plan"))
        if not data.get('calculator'): markup.add(types.InlineKeyboardButton("❌ Калькулятор", callback_data="btn_calc_start"))
        
        # Исправлен баг: теперь здесь используется универсальное "Назад"
        markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about"))

        photo_id = bot_images.get("qa_progress", bot_images.get("main"))
        text = "🕵️‍♂️ <b>Режим тестирования: Твой прогресс</b>\n\nТы не посмотрел эти разделы. Кликай по кнопкам ниже, чтобы перейти к ним:"
        
        try: bot.delete_message(chat_id, call.message.message_id)
        except ApiTelegramException: pass
        
        sent_msg = bot.send_photo(chat_id, photo_id, caption=text, parse_mode="HTML", reply_markup=markup)
        user_last_menu[cid] = sent_msg.message_id

    elif call.data == "qa_finish":
        try: bot.delete_message(chat_id, call.message.message_id)
        except ApiTelegramException: pass
        
        photo_id = bot_images.get("qa_review", bot_images.get("main"))
        msg = bot.send_photo(
            chat_id, 
            photo_id, 
            caption="📝 <b>Финальный этап тестирования!</b>\nПожалуйста, напиши свой развернутый отзыв о боте (найденные баги, неудобства, пожелания):", 
            parse_mode="HTML"
        )
        bot.register_next_step_handler(msg, process_qa_review_text)
        # ВАЖНО: сохраняем ID этого сообщения, чтобы удалить его на следующем шаге
        user_last_menu[cid] = msg.message_id


# --- Машина состояний QA: Сбор отзыва и оценки ---

def process_qa_review_text(message):
    chat_id = message.chat.id
    cid = str(chat_id)
    
    if message.text.startswith('/'):
        bot.send_message(chat_id, "Сбор отзыва отменен.")
        return
        
    # Удаляем текстовое сообщение юзера
    try: bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: pass
    
    # ИСПРАВЛЕНИЕ: Удаляем предыдущее сообщение бота ("Финальный этап тестирования...")
    if cid in user_last_menu:
        try: bot.delete_message(chat_id, user_last_menu[cid])
        except ApiTelegramException: pass
    
    data = qa_testers[cid]
    data['review_text'] = message.text
    qa_testers[cid] = data
    
    photo_id = bot_images.get("qa_rating", bot_images.get("main"))
    markup = types.InlineKeyboardMarkup(row_width=5)
    btns = [types.InlineKeyboardButton(str(i), callback_data=f"qa_rate_{i}") for i in range(1, 11)]
    markup.add(*btns)
    
    msg = bot.send_photo(
        chat_id, 
        photo_id, 
        caption="📊 <b>Оцени работу бота по 10-балльной шкале:</b>\n(где 1 - всё сломано, 10 - идеально)", 
        parse_mode="HTML", 
        reply_markup=markup
    )
    user_last_menu[cid] = msg.message_id

@bot.callback_query_handler(func=lambda call: call.data.startswith("qa_rate_"))
def process_qa_rating(call):
    chat_id = call.message.chat.id
    cid = str(chat_id)
    bot.answer_callback_query(call.id)
    
    if cid not in qa_testers: return
    
    rating = call.data.split("_")[2]
    review = qa_testers[cid].get('review_text', 'Текст не сохранен')
    
    try: bot.delete_message(chat_id, call.message.message_id)
    except ApiTelegramException: pass
    
    thanks_photo = bot_images.get("qa_thanks", bot_images.get("main"))
    bot.send_photo(
        chat_id, 
        thanks_photo, 
        caption=f"✅ <b>Огромное спасибо за тестирование!</b>\nОценка: {rating}/10\nТвой отзыв сохранен и отправлен разработчикам.", 
        parse_mode="HTML"
    )
    
    del qa_testers[cid]
    
    username = call.from_user.username or call.from_user.first_name
    threading.Thread(target=send_qa_to_notion, args=(chat_id, username, review, rating)).start()
    
    from bot.handlers.navigation import get_main_menu_text
    text = get_main_menu_text(chat_id, call.from_user, is_start=True)
    markup = get_main_menu_keyboard()
    main_photo = bot_images.get("main")
    
    sent_msg = bot.send_photo(chat_id, main_photo, caption=text, parse_mode="HTML", reply_markup=markup)
    user_last_menu[cid] = sent_msg.message_id