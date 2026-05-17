import time
import logging
from bot.database import user_last_action_time, qa_testers

logger = logging.getLogger(__name__)

# --- Защита от спама (Rate Limiting) ---
def check_spam(chat_id: int) -> bool:
    """
    Проверяет частоту запросов от пользователя.
    Возвращает True, если временной интервал между запросами меньше 0.5 секунд.
    """
    now = time.time()
    if chat_id in user_last_action_time and (now - user_last_action_time[chat_id] < 0.5):
        logger.warning(f"Обнаружена подозрительная активность (спам) от ID: {chat_id}")
        return True
    
    user_last_action_time[chat_id] = now
    return False

# --- Вспомогательные функции QA ---
def mark_qa_progress(chat_id: int, section: str) -> None:
    """
    Регистрирует посещение раздела пользователем в режиме тестирования.
    Если раздел посещается впервые, статус обновляется в базе данных.
    """
    cid = str(chat_id)
    
    if cid in qa_testers:
        data = qa_testers[cid]
        # Проверяем наличие ключа и то, что раздел еще не пройден
        if section in data and not data[section]:
            data[section] = True
            qa_testers[cid] = data  # Обязательное пересохранение словаря в SQLite
            logger.info(f"Тестировщик {cid} успешно прошел раздел: {section}")