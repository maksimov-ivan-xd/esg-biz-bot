import random
import logging
from datetime import datetime, timezone, timedelta
from telebot.apihelper import ApiTelegramException
from telebot import types

from bot.config import bot, TEXTS
from bot.database import returning_users, qa_testers, bot_images, user_last_menu, is_busy, user_calc_data
from bot.utils import check_spam, mark_qa_progress
from bot.keyboards import (
    get_main_menu_keyboard, get_about_keyboard, get_contacts_keyboard,
    get_study_keyboard, get_career_keyboard, get_docs_keyboard, get_chances_keyboard
)

logger = logging.getLogger(__name__)

# --- Генерация динамических текстов ---

def get_main_menu_text(chat_id: int, from_user, is_start: bool = False) -> str:
    """Формирует текст главного меню с динамическими хуками (возвращение, премиум, время суток)."""
    high_priority_hooks = []
    cid = str(chat_id)
    
    if is_start:
        if cid in returning_users:
            high_priority_hooks.append(TEXTS["hooks"]["return"])
        else:
            returning_users[cid] = True

    if getattr(from_user, 'is_premium', False):
        high_priority_hooks.append(TEXTS["hooks"]["premium"])
    if getattr(from_user, 'language_code', '') == 'en':
        high_priority_hooks.append(TEXTS["hooks"]["en"])

    timezone_offset = TEXTS["settings"]["timezone_hours"]
    tz = timezone(timedelta(hours=timezone_offset))
    hour = datetime.now(tz).hour

    if 22 <= hour or hour < 6: time_hook = TEXTS["hooks"]["night"]
    elif 6 <= hour < 9: time_hook = TEXTS["hooks"]["morning"]
    elif 9 <= hour < 15: time_hook = TEXTS["hooks"]["day"]
    elif 17 <= hour < 19: time_hook = TEXTS["hooks"]["evening"]
    else: time_hook = TEXTS["hooks"]["default"]

    selected_hook = random.choice(high_priority_hooks) if high_priority_hooks else time_hook
    return f"{selected_hook}\n\n{TEXTS['menu']['main_body']}"

def get_chances_text(chat_id: int) -> str:
    """Формирует текст раздела 'Шансы' с учетом ранее рассчитанных баллов пользователя."""
    budget_note, contract_note, fail_note = "", "", ""
    settings = TEXTS["settings"]
    cid = str(chat_id)
    
    if cid in user_calc_data and 'status' in user_calc_data[cid]:
        status = user_calc_data[cid]['status']
        total = user_calc_data[cid].get('total', 0)
        
        if status == 'budget': budget_note = TEXTS["chances"]["note_budget"].format(total=total)
        elif status == 'contract': contract_note = TEXTS["chances"]["note_contract"].format(total=total)
        elif status == 'fail_score': fail_note = TEXTS["chances"]["note_fail_score"].format(total=total)
        elif status == 'fail_min': fail_note = TEXTS["chances"]["note_fail_min"]

    return TEXTS["chances"]["main_text"].format(
        budget_spots=settings["budget_spots"], budget_note=budget_note,
        contract_spots=settings["contract_spots"], contract_note=contract_note,
        price=settings["price"], pass_budget=settings["pass_budget"],
        pass_contract=settings["pass_contract"], fail_note=fail_note
    )

# --- Обработка команд (/start и меню) ---

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Точка входа. Обрабатывает запуск бота и перехватывает QA-диплинки."""
    chat_id = message.chat.id
    cid = str(chat_id)
    
    if check_spam(chat_id): return
    if chat_id in is_busy: return
    is_busy.add(chat_id)
    
    try:
        args = message.text.split()
        # Инициализация режима тестировщика по диплинку
        if len(args) > 1 and args[1] == 'qa2026':
            if cid not in qa_testers:
                qa_testers[cid] = {'about': False, 'chances': False, 'study': False, 'career': False, 'plan': False, 'calculator': False}
                
                # Очищаем историю запуска
                try: bot.delete_message(chat_id, message.message_id)
                except ApiTelegramException: pass
                if cid in user_last_menu:
                    try: bot.delete_message(chat_id, user_last_menu[cid])
                    except ApiTelegramException: pass
                
                # Красивый онбординг для тестировщика
                photo_id = bot_images.get("qa_start", bot_images.get("main"))
                text = (
                    "🛠 <b>Режим тестировщика активирован!</b>\n\n"
                    "Твоя задача — покликать все кнопки, проверить тексты, калькулятор и логику. "
                    "В главном меню у тебя появится специальная кнопка радара (Прогресс тестирования). "
                    "Как только посмотришь все разделы — сможешь оставить отзыв.\n\n"
                    "Готов?"
                )
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("👌 Понял, поехали", callback_data="qa_understood"))
                
                sent_msg = bot.send_photo(chat_id, photo_id, caption=text, parse_mode="HTML", reply_markup=markup)
                user_last_menu[cid] = sent_msg.message_id
                return # Прерываем функцию, чтобы не отправить сразу главное меню

        try: bot.delete_message(chat_id, message.message_id)
        except ApiTelegramException: pass

        if cid in user_last_menu:
            try: bot.delete_message(chat_id, user_last_menu[cid])
            except ApiTelegramException: pass

        text = get_main_menu_text(chat_id, message.from_user, is_start=True)
        markup = get_main_menu_keyboard(chat_id)
        photo_id = bot_images.get("main")
        
        sent_msg = bot.send_photo(chat_id, photo_id, caption=text, parse_mode="HTML", reply_markup=markup)
        user_last_menu[cid] = sent_msg.message_id
    except Exception as e:
        logger.error(f"Ошибка в send_welcome: {e}")
    finally:
        is_busy.discard(chat_id)

# --- Обработка инлайн-навигации ---

@bot.callback_query_handler(func=lambda call: call.data in ["btn_about", "back_to_main_from_about", "btn_contacts"])
def process_basic_menu(call):
    """Обрабатывает базовые переходы (Главное меню, О программе, Контакты)."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    message_id = call.message.message_id
    bot.answer_callback_query(call.id)

    try:
        if call.data == "btn_about":
            mark_qa_progress(chat_id, 'about')
            photo_id = bot_images.get("about", bot_images.get("main"))
            markup = get_about_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["about"]["text"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data == "back_to_main_from_about":
            photo_id = bot_images.get("main")
            text = get_main_menu_text(chat_id, call.from_user)
            markup = get_main_menu_keyboard(chat_id)
            media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data == "btn_contacts":
            photo_id = bot_images.get("contacts", bot_images.get("main"))
            markup = get_contacts_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["contacts"]["main"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
            
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_basic_menu: {e}")

@bot.callback_query_handler(func=lambda call: call.data in ["btn_chances", "back_to_chances", "btn_bonus_points", "btn_deadlines"])
def process_chances(call):
    """Обрабатывает навигацию внутри раздела Шансы (кроме ICS файлов)."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    message_id = call.message.message_id
    bot.answer_callback_query(call.id)

    try:
        if call.data in ["btn_chances", "back_to_chances"]:
            mark_qa_progress(chat_id, 'chances')
            photo_id = bot_images.get("chances_main", bot_images.get("main"))
            bot.clear_step_handler_by_chat_id(chat_id) 
            text = get_chances_text(chat_id)
            markup = get_chances_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data == "btn_bonus_points":
            photo_id = bot_images.get("bonus", bot_images.get("main"))
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["chances"]["bonus_points"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data == "btn_deadlines":
            photo_id = bot_images.get("deadlines", bot_images.get("main"))
            from bot.keyboards import get_deadlines_keyboard
            markup = get_deadlines_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["chances"]["deadlines"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
            
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_chances: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "btn_study" or call.data.startswith("study_"))
def process_study(call):
    """Обрабатывает навигацию внутри раздела 'Чему научим'."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    message_id = call.message.message_id
    bot.answer_callback_query(call.id)

    try:
        if call.data == "btn_study":
            mark_qa_progress(chat_id, 'study')
            photo_id = bot_images.get("study_main", bot_images.get("main"))
            markup = get_study_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["study"]["main"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
        else:
            photo_id = bot_images.get(call.data, bot_images.get("study_main", bot_images.get("main")))
            text_key = call.data.split('_')[1]
            text = TEXTS["study"][text_key]
            markup = get_study_keyboard(current_sub=call.data)
            
            media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
            
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_study: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "btn_career" or call.data.startswith("career_"))
def process_career(call):
    """Обрабатывает навигацию внутри раздела 'Кем работать'."""
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    message_id = call.message.message_id
    bot.answer_callback_query(call.id)

    try:
        if call.data == "btn_career":
            mark_qa_progress(chat_id, 'career')
            photo_id = bot_images.get("career_main", bot_images.get("main"))
            markup = get_career_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["career"]["main"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
        else:
            photo_id = bot_images.get(call.data, bot_images.get("career_main", bot_images.get("main")))
            text_key = call.data.split('_')[1]
            text = TEXTS["career"][text_key]
            markup = get_career_keyboard(current_sub=call.data)
            
            media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
            
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_career: {e}")