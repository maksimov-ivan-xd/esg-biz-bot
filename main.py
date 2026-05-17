import logging
from bot.config import bot

logger = logging.getLogger(__name__)

def main():
    """
    Главная точка входа в приложение.
    Здесь происходит регистрация всех обработчиков (handlers) и запуск бота.
    """
    logger.info("Инициализация модулей бота...")

    # --- Импорт обработчиков (Handlers) ---
    # Используем from ... import ..., чтобы избежать перезаписи переменной bot
    from bot.handlers import admin
    from bot.handlers import navigation
    from bot.handlers import documents
    from bot.handlers import calculator
    from bot.handlers import qa
    
    # Fallback ВСЕГДА импортируется последним (catch-all)
    from bot.handlers import fallback

    logger.info("Модули успешно загружены. Запуск long-polling...")

    # --- Запуск бота ---
    try:
        # non_stop=True: бот не останавливается при ошибках
        # skip_pending=True: игнорируем старые сообщения
        bot.polling(non_stop=True, skip_pending=True)
    except Exception as e:
        logger.critical(f"Критическая ошибка при работе бота: {e}")

if __name__ == "__main__":
    main()