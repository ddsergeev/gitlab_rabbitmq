import logging
from PyQt5.QtWidgets import QMainWindow
from PyQt5.QtCore import QThread, pyqtSignal
from rabbitmq_client.rabbit_worker import RabbitWorker
from enum import Enum, auto
from rabbitmq_client.ui_main_window import Ui_MainWindow
from rabbitmq_client.settings import Settings

class States(Enum):
    """
    Состояния главного окна приложения:
        IDLE: Ожидание запроса от клиента
        WAITING: Ожидание ответа от сервера
    """
    IDLE = auto()
    WAITING = auto()


class Logger(logging.Handler):
    """
    Обработчик логов для вывода в виджет приложения
    Атрибуты:
        widget: виджет для отображения логов
    """
    def __init__(self, widget):
        """
        Инициализация обработчика логов
        Аргументы:
            widget: виджет для отображения логов
        """
        super().__init__()
        self.widget = widget

    def emit(self, record):
        """
        Обрабатывает и отображает логи в виджете        
        Аргументы:
            record: информация о событии логгирования
        """
        msg = self.format(record)
        self.widget.appendPlainText(msg)


class MainWindow(QMainWindow):
    """
    Главное окно клиентского приложения, отображает GUI
    Сигналы:
        send_signal: Сигнал для отправки запроса worker'у
        cancel_signal: Сигнал для отмены текущего запроса
    """
    send_signal = pyqtSignal(int, float)
    cancel_signal = pyqtSignal()

    def __init__(self):
        """
        Инициализация главного окна приложения
        Создает интерфейс, настраивает соединение с rabbit_worker,
        устанавливает обработчики сигналов и кнопок, и
        настраивает логгер
        """
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.settings = Settings(self)

        self.thread = QThread()
        self.worker = RabbitWorker()
        self.worker.moveToThread(self.thread)
        self.send_signal.connect(self.worker.send)
        self.cancel_signal.connect(self.worker.cancel)
        self.worker.result.connect(self.on_result)
        self.worker.state.connect(self.on_state)
        self.worker.error.connect(self.on_error)
        self.thread.start()

        self.ui.btn_send.clicked.connect(self.send_message)
        self.ui.btn_cancel.clicked.connect(self.cancel_request)
        self.ui.btn_settings.clicked.connect(self.open_settings)

        self.set_state(States.IDLE)
        self.logger = self.setup_logger(self.ui.plainTextEdit_log)
        self.logger.debug("Приложение запущено")
        self.logger.info("Для отправки запроса нажмите кнопку 'Отправить'")

    def set_state(self, state):
        """
        Устанавливает состояние интерфейса
        В зависимости от состояния включает/выключает некоторые
        элементы интерфейса и обновляет статус
        Аргументы:
            state: состояние
        """
        if state == States.IDLE:
            self.ui.gr_current.setEnabled(True)
            self.ui.btn_cancel.setEnabled(False)
            self.settings.setEnabled(True)
            self.ui.label_state_value.setText("ожидание запроса")

        elif state == States.WAITING:
            self.ui.gr_current.setEnabled(False)
            self.ui.btn_cancel.setEnabled(True)
            self.settings.setEnabled(False)

    def send_message(self):
        """
        Отправляет сигнал worker'у с данными для формирования запроса
        Переводит состояние интерфейса в ожидание ответа (WAITING)        
        """
        self.ui.label_server_value.setText("не определено")
        number = self.ui.spinBox_number.value()
        delay = self.ui.doubleSpinBox_time.value() if self.ui.checkBox_time.isChecked() else 0
        self.set_state(States.WAITING)
        self.send_signal.emit(number, delay)
        self.logger.info("Отправлен запрос (число: %s, задержка: %s сек.)", number, delay)

    def cancel_request(self):
        """
        Отменяет текущий запрос
        Отправляет сигнал отмены worker'у и переводит состояние
        интерфейса в ожидание запроса (IDLE)        
        """
        self.cancel_signal.emit()
        self.logger.info("Запрос отменен")
        self.set_state(States.IDLE)

    def on_result(self, value):
        """
        Обработчик полученного ответа от сервера        
        Аргументы:
            value: результат, полученный от сервера
        """
        self.ui.label_server_value.setText(str(value))
        self.logger.info("Получен ответ, число: %s", value)
        self.set_state(States.IDLE)

    def on_error(self, error_message):
        """
        Обработчик ошибок от worker'а
        Аргументы:        
            error_message: сообщение об ошибке, полученное от worker'а
        """
        self.logger.error(f"Ошибка: {error_message}")
        self.set_state(States.IDLE)

    def on_state(self, state):
        """
        Обработчик изменений статуса приложения
        Аргументы:        
            state: статус приложения
        """
        if state == "waiting":
            self.ui.label_state_value.setText("ожидание ответа")
        elif state == "done":
            self.ui.label_state_value.setText("ответ получен")
        elif state == "cancelled":
            self.ui.label_state_value.setText("отменено")
        elif state == "error":
            self.ui.label_state_value.setText("произошла ошибка")

    def open_settings(self):
        """Открывает окно настроек клиентского приложения"""
        self.settings.show()

    def setup_logger(self, widget):
        """
        Создает и настраивает логгер с двумя обработчиками:
        - консольный вывод (DEBUG+)
        - вывод в виджет приложения (INFO+)
        Аргументы:
            widget: виджет для вывода логов
        """
        logging.getLogger("pika").setLevel(logging.WARNING)
        logger = logging.getLogger("app")
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        formatter = logging.Formatter('[%(asctime)s][%(levelname)s]: %(message)s')

        if not logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.DEBUG)
            console_handler.setFormatter(formatter)

            qt_handler = Logger(widget)
            qt_handler.setLevel(logging.INFO)
            qt_handler.setFormatter(formatter)

            logger.addHandler(console_handler)
            logger.addHandler(qt_handler)
        return logger
