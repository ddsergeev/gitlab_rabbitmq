# 1627-rabbitmq-qt
Работа с брокером сообщений

## Архитектура
Проект состоит из двух основных компонентов:
- **Клиент** (`./client/`) - GUI приложение на PyQt5, отправляющее запросы и получающее ответы
- **Сервер** (`./server/`) - Асинхронный сервер, обрабатывающий запросы и возвращающий результаты

## Принцип работы
1. Клиент отправляет число и опциональную задержку обработки
2. Сервер получает запрос, выполняет обработку (удвоение числа)
3. Сервер отправляет результат обратно клиенту через указанное время задержки
4. Клиент отображает полученный результат

### Требования
- Установленный [RabbitMQ](https://www.rabbitmq.com/download.html)
- Python 3.10+
- Установленные зависимости (см. соответствующие README)

### Запуск системы
1. Запустите RabbitMQ сервер
2. Запустите серверную часть:
    из каталога rabbitmq/server:
        . .venv/bin/activate
        protoc --python_out=. protobuf/messages.proto
        python3 -m rabbitmq_server
3. Запустите клиентское приложение:
    из каталога rabbitmq/client:
        . .venv/bin/activate
        pyuic5 rabbitmq_client/ui_main_window.ui -o rabbitmq_client/ui_main_window.py
        pyuic5 rabbitmq_client/ui_settings.ui -o rabbitmq_client/ui_settings.py
        protoc --python_out=. protobuf/messages.proto
        python3 -m rabbitmq_client