import asyncio
import contextlib
import logging
import aio_pika
from typing_extensions import Self
from protobuf.messages_pb2 import Request, Response
from dotenv import load_dotenv
from os import getenv

load_dotenv()

log_level = getenv("LOGGING_LEVEL", "INFO").upper()
level = getattr(logging, log_level)
filename = getenv("FILENAME", "logs.log")
logging.basicConfig(
    level=level,
    format='[%(asctime)s][%(levelname)s]: %(message)s',
    handlers=[
        logging.FileHandler(filename=filename, mode="w"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

async def work(number: int, time_to_sleep: float = 0) -> int:
    """
    Имитация работы сервера, выполняет обработку запроса,
    с опциональной задержкой. Удваивает число из запроса
    Аргументы:
        number: число, отправленное клиентом
        time_to_sleep: задержка обработки в секундах
    """
    await asyncio.sleep(time_to_sleep)
    return number * 2

class Server:
    """
    Асинхронный сервер для обработки запросов, полученных из
    указанной очереди RabbitMQ и отправки ответа обратно клиенту
    через отдельную очередь RabbitMQ
    Атрибуты:
        url: URL для подключения к RabbitMQ
        connection: Подключение к RabbitMQ
        channel: Канал RabbitMQ
    """
    def __init__(self, url) -> None:
        """
        Инициализация сервера с указанным URL
        Аргументы:
            url: URL RabbitMQ
        """
        self.url = url
        self.connection = None
        self.channel = None

    async def __aenter__(self) -> Self:
        """Выполняет подключение к RabbitMQ при запуске"""
        try:
            await self.connect()
        except Exception:
            pass
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        """Закрывает соединение с RabbitMQ при выходе"""
        try:
            if self.connection is not None:
                await self.connection.close()
        except Exception:
            logger.exception("При закрытии соединения произошла ошибка")

    async def connect(self) -> None:
        """
        Устанавливает соединение с RabbitMQ, при неудачном подключении
        пробует переподключиться снова с интервалом в 5 секунд
        """
        while True:
            try:
                self.connection = await aio_pika.connect_robust(
                    url=self.url,
                    reconnect_interval=3,
                    )
                self.channel = await self.connection.channel()

                async def on_reconnect(con):
                    """Callback для обработки успешного переподключения"""
                    logger.info("Переподключились к RabbitMQ: %s", self.url)
                self.connection.reconnect_callbacks.add(on_reconnect)

                logger.info("Подключились к RabbitMQ: %s", self.url)
                break
            except Exception as e:
                logger.exception(f"Возникла ошибка: {e}")
                await asyncio.sleep(5)

    async def consume(self, queue_name: str) -> None:
        """
        Прослушивает указанную очередь
        Аргументы:
            queue_name: имя очереди для прослушивания
        """
        queue = await self.channel.declare_queue(queue_name, auto_delete=True)
        await queue.consume(self.on_message)

    async def on_message(self, message: aio_pika.IncomingMessage) -> None:
        """
        Обработчик входящего сообщения из очереди RabbitMQ
        Декодирует protobuf сообщение, выполняет обработку 
        через функцию work,
        формирует ответ и отправляет его обратно клиенту
        в очередь return_address
        Аргументы:
            message: входящее сообщение RabbitMQ, отправленное клиентом
        """
        async with message.process():
            request = Request()
            request.ParseFromString(message.body)
            logger.info("Получено сообщение с числом %s", request.request)

            result = await work(
                request.request,
                getattr(request, 'proccess_time_in_seconds', 0),
            )

            response = Response()
            response.request_id = request.request_id
            response.response = result

            await self.channel.default_exchange.publish(
                aio_pika.Message(
                    body=response.SerializeToString()),
                    routing_key=request.return_address
            )

            logger.info(f"Отправлено сообщение с числом {response.response} для {response.request_id}")

async def run() -> None:
    """
    Основная асинхронная функция запуска сервера
    Создает сервер, подключается к RabbitMQ и прослушивает 
    очередь запросов
    """
    url = getenv("HOST", "amqp://guest:guest@localhost/")
    request_queue_name = getenv("QUEUE_NAME", "queue123")
    async with Server(url) as server:
        await server.consume(request_queue_name)
        await asyncio.Future()

def main() -> int:
    """Точка входа для запуска сервера"""
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run())
    return 0
