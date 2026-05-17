import logging
import threading
from telebot import types
from telebot.apihelper import ApiTelegramException

from bot.config import bot, TEXTS
from bot.database import user_calc_data, bot_images, user_last_menu
from bot.utils import check_spam, mark_qa_progress
from bot.services.notion import send_to_notion
from bot.keyboards import get_calc_start_keyboard, get_calc_cancel_kb

logger = logging.getLogger(__name__)

# --- Входная точка калькулятора (Инлайн-кнопки) ---

@bot.callback_query_handler(func=lambda call: call.data in ["btn_calc_start", "calc_other"] or call.data.startswith("calc_subj_"))
def process_calculator(call):
    chat_id = call.message.chat.id
    if check_spam(chat_id): return
    
    message_id = call.message.message_id
    cid = str(chat_id)
    bot.answer_callback_query(call.id)

    try:
        if call.data == "btn_calc_start":
            photo_id = bot_images.get("calc_start", bot_images.get("main"))
            markup = get_calc_start_keyboard()
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["calculator"]["step_1"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data == "calc_other":
            photo_id = bot_images.get("calc_other", bot_images.get("main"))
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="btn_calc_start"))
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["calculator"]["other_subject"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)

        elif call.data.startswith("calc_subj_"):
            subj = call.data.split("_")[2]
            
            user_calc_data[cid] = {'bot_msg_id': message_id, 'subj': subj, 'scores': {}}
            
            subj_map = {"Информатика": "calc_inf", "История": "calc_hist", "Иностранный язык": "calc_eng"}
            photo_id = bot_images.get(subj_map.get(subj), bot_images.get("calc_start", bot_images.get("main")))
            
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["cancel"], callback_data="back_to_chances"))
            media = types.InputMediaPhoto(photo_id, caption=TEXTS["calculator"]["step_2"], parse_mode="HTML")
            bot.edit_message_media(media=media, chat_id=chat_id, message_id=message_id, reply_markup=markup)
                
            bot.register_next_step_handler(call.message, process_rus_score)
            
    except ApiTelegramException: pass
    except Exception as e: logger.error(f"Ошибка в process_calculator: {e}")


# --- Машина состояний (FSM): Пошаговый сбор баллов ---

def process_rus_score(message):
    chat_id = message.chat.id
    cid = str(chat_id)
    
    try: bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: pass
        
    if cid not in user_calc_data: return
    data = user_calc_data[cid]
    bot_msg_id = data['bot_msg_id']
    subj = data['subj']
    
    subj_map = {"Информатика": "calc_inf", "История": "calc_hist", "Иностранный язык": "calc_eng"}
    photo_id = bot_images.get(subj_map.get(subj), bot_images.get("calc_start", bot_images.get("main")))
    
    if not message.text:
        text = TEXTS["calculator"]["error_nan"].format(subj="русскому языку")
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_rus_score)
        return

    if message.text.startswith('/'):
        bot.clear_step_handler_by_chat_id(chat_id)
        from bot.handlers.navigation import send_welcome, handle_menu_commands
        if message.text == '/start': send_welcome(message)
        else: handle_menu_commands(message)
        return
    
    try:
        score = int(message.text)
        if score < 0 or score > 100: raise ValueError
        
        data['scores']['Русский язык'] = score
        user_calc_data[cid] = data 
        
        media = types.InputMediaPhoto(photo_id, caption=TEXTS["calculator"]["step_3"], parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
            
        bot.register_next_step_handler_by_chat_id(chat_id, process_soc_score)
        
    except ValueError:
        text = TEXTS["calculator"]["error_nan"].format(subj="русскому языку")
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_rus_score)
    except Exception as e: logger.error(f"Ошибка в process_rus_score: {e}")


def process_soc_score(message):
    chat_id = message.chat.id
    cid = str(chat_id)
    
    try: bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: pass
        
    if cid not in user_calc_data: return
    data = user_calc_data[cid]
    bot_msg_id = data['bot_msg_id']
    subj = data['subj']
    
    subj_map = {"Информатика": "calc_inf", "История": "calc_hist", "Иностранный язык": "calc_eng"}
    photo_id = bot_images.get(subj_map.get(subj), bot_images.get("calc_start", bot_images.get("main")))
    
    if not message.text:
        text = TEXTS["calculator"]["error_nan"].format(subj="обществознанию")
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_soc_score)
        return

    if message.text.startswith('/'):
        bot.clear_step_handler_by_chat_id(chat_id)
        from bot.handlers.navigation import send_welcome, handle_menu_commands
        if message.text == '/start': send_welcome(message)
        else: handle_menu_commands(message)
        return
    
    try:
        score = int(message.text)
        if score < 0 or score > 100: raise ValueError
        
        data['scores']['Обществознание'] = score
        user_calc_data[cid] = data
        
        text = TEXTS["calculator"]["step_4"].format(subj=subj.lower())
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
            
        bot.register_next_step_handler_by_chat_id(chat_id, process_opt_score)
        
    except ValueError:
        text = TEXTS["calculator"]["error_nan"].format(subj="обществознанию")
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_soc_score)
    except Exception as e: logger.error(f"Ошибка в process_soc_score: {e}")


def process_opt_score(message):
    chat_id = message.chat.id
    cid = str(chat_id)
    
    try: bot.delete_message(chat_id, message.message_id)
    except ApiTelegramException: pass
        
    if cid not in user_calc_data: return
    data = user_calc_data[cid]
    bot_msg_id = data['bot_msg_id']
    subj = data['subj']
    
    subj_map = {"Информатика": "calc_inf", "История": "calc_hist", "Иностранный язык": "calc_eng"}
    photo_id = bot_images.get(subj_map.get(subj), bot_images.get("calc_start", bot_images.get("main")))
    
    if not message.text:
        text = TEXTS["calculator"]["error_nan"].format(subj=subj.lower())
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_opt_score)
        return

    if message.text.startswith('/'):
        bot.clear_step_handler_by_chat_id(chat_id)
        from bot.handlers.navigation import send_welcome, handle_menu_commands
        if message.text == '/start': send_welcome(message)
        else: handle_menu_commands(message)
        return
    
    try:
        score = int(message.text)
        if score < 0 or score > 100: raise ValueError
        
        data['scores'][subj] = score
        scores = data['scores']
        total = sum(scores.values())
        data['total'] = total
        
        failed_subjects = []
        details = ""
        settings = TEXTS["settings"]
        
        for s_name, s_val in scores.items():
            threshold = settings["thresholds"][s_name]
            if s_val < threshold:
                failed_subjects.append(s_name)
                details += TEXTS["calculator"]["subject_fail"].format(s_name=s_name, s_val=s_val, diff=threshold - s_val, threshold=threshold)
            else:
                multiplier = s_val / threshold
                mult_str = f"{multiplier:.1f}".replace(".0", "")
                details += TEXTS["calculator"]["subject_ok"].format(s_name=s_name, s_val=s_val, multiplier=mult_str)

        try: bot.delete_message(chat_id, bot_msg_id)
        except ApiTelegramException: pass

        markup = types.InlineKeyboardMarkup(row_width=1)
        
        # --- ФИНАЛЬНЫЕ ВЕРДИКТЫ, ПАСХАЛКИ И ЭФФЕКТЫ ---
        effect_id = None
        
        if total == 0:
            data['status'] = 'fail_min'
            text = TEXTS["calculator"]["easter_egg_0"].format(details=details, total=total)
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_egg_0", bot_images.get("main"))
            effect_id = "5046589136895476101" # 💩 Какашка
            
        elif total == 300:
            data['status'] = 'budget'
            text = TEXTS["calculator"]["easter_egg_300"].format(details=details, total=total)
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_egg_300", bot_images.get("main"))
            effect_id = "5159385139981059251" # ❤️ Сердце
            
        elif failed_subjects:
            data['status'] = 'fail_min'
            text = TEXTS["calculator"]["result_fail_min"].format(details=details, total=total)
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_fail_min", bot_images.get("main"))
            
        elif total < int(settings["pass_contract"]):
            data['status'] = 'fail_score'
            text = TEXTS["calculator"]["result_fail_score"].format(details=details, total=total, pass_contract=settings["pass_contract"])
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_fail_score", bot_images.get("main"))
            
        elif int(settings["pass_contract"]) <= total < int(settings["pass_budget"]):
            data['status'] = 'contract'
            text = TEXTS["calculator"]["result_contract"].format(details=details, total=total, contract_spots=settings["contract_spots"])
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_contract", bot_images.get("main"))
            effect_id = "5046509860389126442" # 🎉 Хлопушка
            
        else:
            data['status'] = 'budget'
            text = TEXTS["calculator"]["result_budget"].format(details=details, total=total)
            markup.add(types.InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances"))
            res_photo = bot_images.get("res_budget", bot_images.get("main"))
            effect_id = "5104841245755180586" # 🔥 Огонь

        user_calc_data[cid] = data
        mark_qa_progress(chat_id, 'calculator')

        # Формируем параметры запроса
        send_kwargs = {
            "chat_id": chat_id,
            "photo": res_photo,
            "caption": text,
            "parse_mode": "HTML",
            "reply_markup": markup
        }
        
        # Безопасно добавляем эффект, если он есть
        if effect_id:
            send_kwargs["message_effect_id"] = effect_id

        # 1. Отправляем финальный вердикт
        sent_msg = bot.send_photo(**send_kwargs)
        user_last_menu[cid] = sent_msg.message_id

        notion_status = "Неизвестно"
        if total == 0: notion_status = "Тролль (0 баллов)"
        elif total == 300: notion_status = "Гений (300 баллов)"
        elif failed_subjects: notion_status = "Не прошел пороги"
        elif total < int(settings["pass_contract"]): notion_status = "Не хватает баллов"
        elif int(settings["pass_contract"]) <= total < int(settings["pass_budget"]): notion_status = "Контракт"
        else: notion_status = "Бюджет"

        username = message.from_user.username or message.from_user.first_name
        threading.Thread(target=send_to_notion, args=(chat_id, username, total, notion_status)).start()

    except ValueError:
        text = TEXTS["calculator"]["error_nan"].format(subj=subj.lower())
        media = types.InputMediaPhoto(photo_id, caption=text, parse_mode="HTML")
        try: bot.edit_message_media(media=media, chat_id=chat_id, message_id=bot_msg_id, reply_markup=get_calc_cancel_kb())
        except ApiTelegramException: pass
        bot.register_next_step_handler_by_chat_id(chat_id, process_opt_score)
    except Exception as e: logger.error(f"Ошибка в process_opt_score: {e}")