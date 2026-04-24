import logging
import uuid
import os
from PyQt5.QtWidgets import QDialog
from rabbitmq_client.ui_settings import Ui_Settings
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s][%(levelname)s]: %(message)s'
)
logger = logging.getLogger(__name__)

class Settings(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.ui = Ui_Settings()
        self.ui.setupUi(self)

        self.ui.btn_generate_uuid.clicked.connect(self.generate_uuid)
        self.ui.btn_save.clicked.connect(self.save_configure)
        
        self.load_settings()

    def showEvent(self, event):
        super().showEvent(event)
        self.load_settings()

    def load_settings(self):
        load_dotenv(override=True)
        
        self.ui.lineEdit_address.setText(os.getenv("HOST"))
        self.ui.lineEdit_port.setText(os.getenv("PORT"))
        self.ui.lineEdit_queue_name.setText(os.getenv("QUEUE_NAME"))
        self.ui.lineEdit_uuid.setText(os.getenv("CLIENT_UUID"))
        self.ui.spinBox_timeout.setValue(int(os.getenv("TIMEOUT", 0)))

    def generate_uuid(self):
        x = uuid.uuid4()
        self.ui.lineEdit_uuid.setText(str(x))
        logger.debug(f"Сгенерирован новый UUID клиента: {x}")

    def save_configure(self):
        with open('.env', 'w', encoding='utf-8') as f:
            f.write(f"HOST={self.ui.lineEdit_address.text()}\n")
            f.write(f"PORT={self.ui.lineEdit_port.text()}\n")
            f.write(f"CLIENT_UUID={self.ui.lineEdit_uuid.text()}\n")
            f.write(f"QUEUE_NAME={self.ui.lineEdit_queue_name.text()}\n")
            f.write(f"TIMEOUT={self.ui.spinBox_timeout.value()}\n")
        logger.debug("Настройки сохранены")
