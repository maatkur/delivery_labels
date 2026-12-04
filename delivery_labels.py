import sys

from PySide6.QtWidgets import QApplication

from components.dialog_window.dialog_window_manager import DialogWindowManager
from database.migrator import upgrade_database
from views.labels_login_view import LabelsLoginView

app = QApplication()

# Atualiza o banco antes de abrir o programa; sem isso as telas podem quebrar
try:
    upgrade_database()
except Exception as e:
    DialogWindowManager.dialog().error(f"Erro ao atualizar o banco de dados:\n{e}")
    sys.exit(1)

window = LabelsLoginView()
window.show()
app.exec()
