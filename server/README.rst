rabbitmq_server
===============
Работа с брокером сообщений, серверная часть

Описание
--------
Сервер выполняет:
- Подключение к RabbitMQ с автоматическим переподключением
- Прослушивание очереди запросов
- Обработку запросов (удвоение числа)
- Отправку результатов обратно клиенту
- Логгирование всех операций в файл и консоль

Зависимости
-----------
- aio-pika
- protobuf
- python-dotenv
- typing-extensions

Установка зависимостей
----------------------
из каталога rabbitmq/server:
    python3 -m venv .venv
    . .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt

Запуск
------
из каталога rabbitmq/server:
    python3 -m rabbitmq_server

Конфигурация
------------
Параметры подключения настраиваются через файл ``.env`` в папке ``server/``

Параметры:
- ``HOST`` - URL подключения к RabbitMQ (по умолчанию: amqp://guest:guest@localhost/)
- ``QUEUE_NAME`` - Имя очереди для прослушивания запросов (по умолчанию: queue123)
- ``LOGGING_LEVEL`` - Уровень логирования (По умолчанию: INFO)
- ``FILENAME`` - Имя файла для записи логов (по умолчанию: logs.log)

Алгоритм работы
---------------
1. Установка соединения с RabbitMQ
2. Объявление очереди для запросов
3. Ожидание входящих сообщений
4. Для каждого сообщения:
   - Декодирование Protobuf сообщения
   - Выполнение обработки (функция ``work``)
   - Формирование ответа
   - Отправка ответа в очередь клиента (``return_address``)

Протокол обмена
---------------
Сервер ожидает сообщения в формате Protobuf (``Request``):

    message Request {
        required string return_address = 1;
        required string request_id = 2;
        optional float proccess_time_in_seconds = 3;
        required int32 request = 4;
    }

Ответ отправляется в формате (``Response``):

    message Response {
        required string request_id = 1;
        required int32 response = 2;
    }

Особенности реализации
----------------------
- Асинхронная архитектура на asyncio
- Автоматическое переподключение при разрыве соединения
- Использование context manager для управления ресурсами
- Подробное логирование всех операций
- Обработка сигнала прерывания (Ctrl+C)