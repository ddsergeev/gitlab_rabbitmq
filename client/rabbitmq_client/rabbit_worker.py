import uuid
import pika
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot, QTimer
from protobuf.messages_pb2 import Request, Response
from os import getenv
from dotenv import load_dotenv

class RabbitWorker(QObject):
    """
    Worker для асинхронной работы с RabbitMQ в отдельном потоке
    Обрабатывает отправку запросов и получение ответов через RabbitMQ
    с использованием protobuf
    Сигналы:
        result: сигнал с ответом от сервера
        state: сигнал с текущим статусом приложения
        error: сигнал с сообщением об ошибке 
    """
    result = pyqtSignal(int)
    state = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self):
        """
        Инициализация worker'а
        running - флаг, указывающий на наличие актуального запроса
        """
        super().__init__()
        self.running = False

    @pyqtSlot(int, float)
    def send(self, number, delay):
        """
        Отправляет запрос на сервер через брокер RabbitMQ        
        Аргументы:
            number: число, которое должен обработать сервер
            delay: задержка обработки в секундах (0 - без задержки)
        """
        self.running = True
        self.state.emit("waiting")
        load_dotenv(override=True)

        self.connect()
        self.publish(number, delay)
        self.wait_for_response()

    @pyqtSlot()
    def cancel(self):
        """Отменяет текущий запрос"""
        self.running = False
        self.state.emit("cancelled")

    def connect(self):
        """
        Устанавливает соединение с RabbitMQ при помощи заданных
        параметров. В случае неудачного подключения, состояние
        интерфейса меняется на ожидание запроса (IDLE),
        запрос отменяется, и статус приложения меняется на 'ошибка'
        """
        host = getenv("HOST", "localhost")
        port = int(getenv("PORT", 5672))
        connection_attempts = int(getenv("TIMEOUT", 5)) + 1

        try:
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=host,
                    port=port,
                    connection_attempts=connection_attempts,
                    retry_delay=1
                    )
            )
            self.channel = self.connection.channel()
        except Exception as e:
            self.error.emit(f"Ошибка подключения к RabbitMQ: {str(e)}")
            self.state.emit("error")
            self.running = False

    def publish(self, number, delay):
        """
        Создает protobuf сообщение с заданными параметрами и 
        публикует его в указанную очередь
        Аргументы:
            number: число, которое должен обработать сервер
            delay: задержка обработки в секундах (0 - без задержки)
        """
        self.return_address = str(getenv("CLIENT_UUID", uuid.uuid4()))
        self.request_id = str(uuid.uuid4())

        request = Request()
        request.request = number
        request.return_address = self.return_address
        request.request_id = self.request_id
        if delay > 0:
            request.proccess_time_in_seconds = delay

        queue = getenv("QUEUE_NAME", "queue123")

        if self.running:
            self.channel.queue_declare(queue=self.return_address, auto_delete=True)
            self.channel.queue_purge(self.return_address)
            self.channel.queue_declare(queue=queue, auto_delete=True)
            self.channel.basic_publish(
                exchange="",
                routing_key=queue,
                body=request.SerializeToString()
            )

    def wait_for_response(self):
        """
        Ожидает ответ в очереди return_address, проверяет соответствие
        request_id и отправляет сигнал result при получении 
        корректного ответа
        Polling с задержкой в 100 миллисекунд для проверки наличия
        сообщений в очереди
        """
        if not self.running:
            return
        
        method, props, body = self.channel.basic_get(queue=self.return_address)
        if method:
            response = Response()
            response.ParseFromString(body)

            if response.request_id == self.request_id and self.running:
                self.channel.basic_ack(method.delivery_tag)
                self.result.emit(response.response)
                self.state.emit("done")
                self.running = False
                return

            self.channel.basic_nack(method.delivery_tag, requeue=True)

        QTimer.singleShot(100, self.wait_for_response)
