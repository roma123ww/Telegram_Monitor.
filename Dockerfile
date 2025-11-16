FROM python:3.11-slim

# Устанавливаем необходимую системную библиотеку libsqlite3-0
# Она нужна для корректной работы модуля sqlite3 в Python, который использует telethon.
RUN apt-get update && apt-get install -y \
    libsqlite3-0 \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем рабочую директорию внутри контейнера
WORKDIR /app

# Копируем файл с зависимостями и устанавливаем их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем главный файл скрипта
COPY monitor.py .

# Команда, которая запускает ваше приложение
CMD ["python", "monitor.py"]