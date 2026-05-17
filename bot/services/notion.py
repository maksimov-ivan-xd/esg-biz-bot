import logging
import requests
from datetime import datetime, timezone, timedelta

from bot.config import (
    TEXTS, 
    NOTION_TOKEN, 
    NOTION_DATABASE_ID, 
    NOTION_QA_DATABASE_ID
)

logger = logging.getLogger(__name__)

# --- Основные функции синхронизации с Notion ---

def send_to_notion(user_id: int, username: str, total_score: int, status: str) -> None:
    """
    Отправляет результаты расчета баллов абитуриента в основную базу данных Notion.
    """
    if not NOTION_TOKEN or not NOTION_DATABASE_ID:
        logger.error("Синхронизация отменена: отсутствует NOTION_TOKEN или NOTION_DATABASE_ID.")
        return

    url = "https://api.notion.com/v1/pages"
    
    headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28"
    }

    # Локализация времени на основе конфигурационного JSON
    timezone_offset = TEXTS["settings"]["timezone_hours"]
    tz = timezone(timedelta(hours=timezone_offset))
    
    name_str = f"@{username}" if username else f"ID: {user_id}"

    payload = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Telegram ID / Имя": {"title": [{"text": {"content": name_str}}]},
            "Сумма баллов": {"number": total_score},
            "Статус": {"rich_text": [{"text": {"content": status}}]},
            "Дата": {"date": {"start": datetime.now(tz).isoformat()}}
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=5)
        response.raise_for_status() 
        logger.info(f"Данные абитуриента {name_str} успешно отправлены в Notion.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка при сетевом запросе к Notion API (Абитуриенты): {e}")


def send_qa_to_notion(user_id: int, username: str, review: str, rating: int) -> None:
    """
    Отправляет развернутый отзыв и оценку тестировщика в базу данных QA Notion.
    """
    if not NOTION_TOKEN or not NOTION_QA_DATABASE_ID:
        logger.error("Синхронизация отменена: отсутствует NOTION_TOKEN или NOTION_QA_DATABASE_ID.")
        return

    url = "https://api.notion.com/v1/pages"
    
    headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28"
    }

    timezone_offset = TEXTS["settings"]["timezone_hours"]
    tz = timezone(timedelta(hours=timezone_offset))
    
    name_str = f"@{username}" if username else f"ID: {user_id}"

    payload = {
        "parent": {"database_id": NOTION_QA_DATABASE_ID},
        "properties": {
            "Тестировщик": {"title": [{"text": {"content": name_str}}]},
            "Оценка": {"number": int(rating)},
            "Отзыв": {"rich_text": [{"text": {"content": review}}]},
            "Дата": {"date": {"start": datetime.now(tz).isoformat()}}
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=5)
        response.raise_for_status() 
        logger.info(f"Отзыв тестировщика {name_str} успешно отправлен в Notion (QA).")
    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка при сетевом запросе к Notion API (QA): {e}")