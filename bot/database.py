import logging
from sqlitedict import SqliteDict

from bot.config import BASE_DIR, TEXTS

logger = logging.getLogger(__name__)

# --- Настройка директории данных ---
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True) # Гарантируем наличие директории для БД

# --- Инициализация постоянных хранилищ (SQLite) ---
# Базы данных сохраняются на диск и устойчивы к перезапуску приложения
returning_users = SqliteDict(DATA_DIR / 'db_returning_users.sqlite', autocommit=True)
user_calc_data = SqliteDict(DATA_DIR / 'db_user_calc_data.sqlite', autocommit=True)
user_last_menu = SqliteDict(DATA_DIR / 'db_user_last_menu.sqlite', autocommit=True)
bot_images = SqliteDict(DATA_DIR / 'db_images.sqlite', autocommit=True)
qa_testers = SqliteDict(DATA_DIR / 'db_qa_testers.sqlite', autocommit=True)

# --- Синхронизация ресурсов ---
# Первичная загрузка медиа-идентификаторов из конфигурации, если база пуста
try:
    for key, val in TEXTS.get("images", {}).items():
        if key not in bot_images:
            bot_images[key] = val
    logger.info("Синхронизация медиа-ресурсов с базой данных завершена.")
except Exception as e:
    logger.error(f"Ошибка при синхронизации bot_images: {e}")

# --- Инициализация оперативных хранилищ ---
# Данные структуры намеренно хранятся в RAM и сбрасываются при перезапуске (очистка блокировок)
is_busy = set()
user_last_action_time = {}