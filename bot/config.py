import os
import sys
import json
import logging
from pathlib import Path
from dotenv import load_dotenv
import telebot

# --- Определение базовых путей проекта ---
# BASE_DIR указывает на корень проекта (на одну папку выше директории bot/)
BASE_DIR = Path(__file__).resolve().parent.parent

# --- Настройка логирования ---
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True) # Гарантируем наличие директории для логов

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(module)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "bot_errors.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# --- Загрузка переменных окружения ---
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = os.getenv('ADMIN_ID')
NOTION_TOKEN = os.getenv('NOTION_TOKEN')
NOTION_DATABASE_ID = os.getenv('NOTION_DATABASE_ID')
NOTION_QA_DATABASE_ID = os.getenv('NOTION_QA_DATABASE_ID')

# Проверка критических ключей
if not BOT_TOKEN:
    logger.critical("Не задан BOT_TOKEN в файле .env. Остановка приложения.")
    sys.exit(1)

if not ADMIN_ID:
    logger.warning("ADMIN_ID не задан. Доступ к админ-панели будет недоступен.")

# --- Инициализация статических текстов и конфигурации ---
TEXTS_FILE = BASE_DIR / "texts.json"

try:
    with open(TEXTS_FILE, 'r', encoding='utf-8') as f:
        TEXTS = json.load(f)
except FileNotFoundError:
    logger.critical(f"Файл конфигурации не найден: {TEXTS_FILE}")
    sys.exit(1)
except json.JSONDecodeError as e:
    logger.critical(f"Синтаксическая ошибка в texts.json: {e}")
    sys.exit(1)

# --- Инициализация экземпляра бота ---
# Параметр parse_mode="HTML" можно задать глобально, но пока оставляем стандартное поведение
bot = telebot.TeleBot(BOT_TOKEN)

logger.info("Конфигурация успешно загружена, экземпляр бота инициализирован.")