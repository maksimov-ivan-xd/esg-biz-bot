from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from bot.config import TEXTS
from bot.database import qa_testers

# --- Базовые меню ---

def get_main_menu_keyboard(chat_id: int = None) -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("О программе", callback_data="btn_about"),
        InlineKeyboardButton("Шансы поступить", callback_data="btn_chances"),
        InlineKeyboardButton("Чему научим", callback_data="btn_study"),
        InlineKeyboardButton("Кем работать", callback_data="btn_career"),
        InlineKeyboardButton("Контакты", callback_data="btn_contacts"),
        InlineKeyboardButton("Учебный план", callback_data="btn_plan")
    )
    markup.add(InlineKeyboardButton("Мы в Telegram", url="https://t.me/urfu_ru"))
    
    if chat_id and str(chat_id) in qa_testers:
        data = qa_testers[str(chat_id)]
        progress = sum(1 for k, v in data.items() if isinstance(v, bool) and v)
        if progress < 6:
            markup.add(InlineKeyboardButton(f"🕵️‍♂️ Прогресс тестирования ({progress}/6)", callback_data="qa_progress"))
        else:
            markup.add(InlineKeyboardButton("📝 Завершить и оставить отзыв", callback_data="qa_finish"))
            
    return markup

def get_about_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("Чему научим", callback_data="btn_study"),
        InlineKeyboardButton("Кем работать", callback_data="btn_career"),
        InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about")
    )
    return markup

def get_contacts_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about"))
    return markup

# --- Разделы информации (Динамические) ---

def get_study_keyboard(current_sub: str = None) -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=2)
    btns = []
    
    if current_sub != "study_phil": btns.append(InlineKeyboardButton("🧠 Этика и Философия", callback_data="study_phil"))
    if current_sub != "study_biz": btns.append(InlineKeyboardButton("💼 Бизнес и ESG", callback_data="study_biz"))
    if current_sub != "study_tech": btns.append(InlineKeyboardButton("🤖 Технологии и Будущее", callback_data="study_tech"))
    if current_sub != "study_soft": btns.append(InlineKeyboardButton("🗣 Софт-скиллы и Языки", callback_data="study_soft"))
    markup.add(*btns)
    
    if current_sub:
        markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="btn_study"))
    else:
        # Теперь возвращает сразу в Главное меню
        markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about"))
        
    return markup

def get_career_keyboard(current_sub: str = None) -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=1)
    
    if current_sub != "career_prof": markup.add(InlineKeyboardButton("💼 Профессии и карьера", callback_data="career_prof"))
    if current_sub != "career_projects": markup.add(InlineKeyboardButton("🚀 Проектное обучение", callback_data="career_projects"))
    if current_sub != "career_practice": markup.add(InlineKeyboardButton("🤝 Практика и партнеры", callback_data="career_practice"))
    
    if current_sub:
        markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="btn_career"))
    else:
        # Теперь возвращает сразу в Главное меню
        markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about"))
        
    return markup

def get_docs_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📄 Учебный план (по семестрам)", callback_data="doc_plan"),
        InlineKeyboardButton("📄 Аннотации модулей (подробно)", callback_data="doc_modules"),
        InlineKeyboardButton("📄 Общая характеристика ОП", callback_data="doc_oop"),
        InlineKeyboardButton("📄 Календарный график", callback_data="doc_calendar"),
        InlineKeyboardButton("📄 Приказ об изменениях СУОС", callback_data="doc_suos"),
        InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about")
    )
    return markup

# --- Калькулятор и Шансы ---

def get_chances_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🧮 Калькулятор шансов", callback_data="btn_calc_start"),
        InlineKeyboardButton("🎖 Дополнительные баллы", callback_data="btn_bonus_points")
    )
    markup.add(InlineKeyboardButton("📅 Дедлайны приема", callback_data="btn_deadlines"))
    markup.add(InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_main_from_about"))
    return markup

def get_calc_start_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("💻 Информатика", callback_data="calc_subj_Информатика"),
        InlineKeyboardButton("📜 История", callback_data="calc_subj_История"),
        InlineKeyboardButton("🇬🇧 Иностранный язык", callback_data="calc_subj_Иностранный язык"),
        InlineKeyboardButton("🤷‍♂️ Другой предмет", callback_data="calc_other"),
        # Меняем текст "Отмена" на "Назад" для согласованного UX
        InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances")
    )
    return markup

def get_calc_cancel_kb() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(TEXTS["buttons"]["cancel"], callback_data="back_to_chances"))
    return markup

def get_deadlines_keyboard() -> InlineKeyboardMarkup:
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📅 Скачать календарь дедлайнов (.ics)", callback_data="btn_send_ics"),
        InlineKeyboardButton(TEXTS["buttons"]["back"], callback_data="back_to_chances")
    )
    return markup