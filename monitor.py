from telethon import TelegramClient, events
import asyncio
import logging
import sys

# --- КОНФИГУРАЦИЯ ---
# Ваши данные с my.telegram.org
API_ID = 38813290
API_HASH = '8f97a7a3d55f3afb6e2821036d6f6fe6'

# ID вашего канала для уведомлений (должен начинаться с -100...)
ALERT_CHANNEL_ID = -1003492327778

# --- ТОЧНЫЙ ФИЛЬТР УГРОЗ: СРАБАТЫВАЕТ ТОЛЬКО ПРИ СОВПАДЕНИИ И УГРОЗЫ, И ЛОКАЦИИ ---

# 1. СЛОВА, ОБОЗНАЧАЮЩИЕ УГРОЗУ (ХОТЯ БЫ ОДНО слово должно совпасть)
THREAT_WORDS = [
    "шахед",
    "шаболда",
    "гербера",
    "молния",
    "каб",
    "fpv",
    "взрыв",
    "тревог", # Ищет тревога, тревоги и т.д.
    "удар",
    "обстрел",
    "атака",
    "цель",
    "быстрая",
    "балистика",
    "нефиксируется",
    "чисто",
    "упал",
    "ракета"
]

# 2. СЛОВА, ОБОЗНАЧАЮЩИЕ ЦЕЛЬ (ХОТЯ БЫ ОДНО слово должно совпасть)
# Здесь указывайте ТОЛЬКО города и села, которые вас интересуют, в нижнем регистре.
LOCATION_WORDS = [
    "чугуев",
    "кочеток",
    "малиновка",
    "печенеги",
    "базалиевка",
    "элитное",
]

# Город для заголовка уведомления
CITY_NAME = "Чугуев и РАЙОН"

# Каналы для мониторинга
MONITOR_CHANNELS = [
    '@tlknewsua',
    '@monitor1654',
    '@ukraine_pyx',
    '@NochnojDozorKh',
    '@monikppy',
    '@vanek_nikolaev',
    '@war_monitor',
]
# ----------------------------------------------------

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', stream=sys.stdout)
logger = logging.getLogger(__name__)

# Инициализация клиента Telethon
# ИСПОЛЬЗУЕМ ПУТЬ СЕССИИ ДЛЯ FLY.IO
SESSION_FILE = 'data/session_name'
client = TelegramClient(SESSION_FILE, API_ID, API_HASH)

def check_for_threat(text):
    """Проверяет текст сообщения на наличие совпадения УГРОЗА + ЛОКАЦИЯ."""
    if not text:
        return None

    text_lower = text.lower()
    
    # 1. Ищем совпадение в списке угроз
    found_threats = [tw for tw in THREAT_WORDS if tw in text_lower]
    
    # 2. Ищем совпадение в списке локаций
    found_locations = [lw for lw in LOCATION_WORDS if lw in text_lower]

    # Если найдена и угроза, и локация - возвращаем оба списка для вывода
    if found_threats and found_locations:
        return found_threats + found_locations
    else:
        return None


@client.on(events.NewMessage(chats=MONITOR_CHANNELS))
async def handler_new_message(event):
    """Обработчик новых сообщений в каналах мониторинга."""
    
    # Получаем название канала, откуда пришло сообщение
    chat_title = event.chat.title if event.chat else f"ID: {event.chat_id}"
    
    # Проверяем на угрозу (используем точный фильтр)
    found_keywords = check_for_threat(event.message.text)

    if found_keywords:
        logger.warning(f"ОБНАРУЖЕНА УГРОЗА в канале: {chat_title}")
        
        # --- БЛОК ФОРМИРОВАНИЯ ССЫЛКИ ---
        link_to_message = ""
        try:
            entity = await client.get_entity(event.chat_id)
            
            if hasattr(entity, 'username') and entity.username:
                link_to_message = f"https://t.me/{entity.username}/{event.id}"
            else:
                channel_id_for_link = str(event.chat_id).replace('-100', '')
                link_to_message = f"https://t.me/c/{channel_id_for_link}/{event.id}"
        except Exception:
            channel_id_for_link = str(event.chat_id).replace('-100', '')
            link_to_message = f"https://t.me/c/{channel_id_for_link}/{event.id}"
        
        # --- КОНЕЦ БЛОКА ССЫЛКИ ---
        
        # Формирование текста уведомления
        alert_message = (
            f"🚨 **УГРОЗА {CITY_NAME.upper()}!** 🚨\n\n"
            f"**Ключевые слова:** {', '.join(found_keywords)}\n"
            f"**Канал:** [{chat_title}]({link_to_message})\n\n"
            f"**Сообщение:**\n"
            f"{event.message.text}"
        )
        
        try:
            # Отправка уведомления в ваш канал
            await client.send_message(
                ALERT_CHANNEL_ID, 
                alert_message, 
                link_preview=False, 
                parse_mode='md'
            )
            logger.info(f"Уведомление отправлено в канал {ALERT_CHANNEL_ID}.")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления: {e}")

async def send_status_message(status):
    """Отправляет уведомление о запуске/остановке программы."""
    message = f"✅ **Мониторинг запущен!**" if status == "start" else f"🛑 **Мониторинг остановлен!**"
    try:
        # Используем существующий клиент для отправки сообщения
        await client.send_message(ALERT_CHANNEL_ID, message)
        logger.info(f"Сообщение о статусе '{status}' отправлено.")
    except Exception as e:
        logger.error(f"Не удалось отправить сообщение о статусе: {e}")

async def main():
    """Главная функция для запуска клиента."""
    await client.start()
    
    # 1. Уведомление о запуске
    await send_status_message("start")
    
    logger.info("Мониторинг запущен. Ожидание новых сообщений...")
    
    # Блокируем главный поток, пока не остановим скрипт
    await client.run_until_disconnected()

if __name__ == '__main__':
    try:
        # Запуск асинхронной функции main
        with client:
            client.loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("Программа остановлена пользователем (Ctrl+C).")
        # Уведомление об остановке (если клиент еще подключен)
        if client.is_connected():
            client.loop.run_until_complete(send_status_message("stop"))
            
    except Exception as e:
        # ИСПРАВЛЕННАЯ СТРОКА
        logger.error(f"Произошла критическая ошибка в main(): {e}")
        # Выход с ошибкой, чтобы Fly.io перезапустил машину
        sys.exit(1)