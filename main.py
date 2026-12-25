import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox, QTabWidget
from sqlalchemy.exc import SQLAlchemyError

from chart_tab import ChartTab
from database import initialize_database
from input_tab import InputTab


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Определение производственной себестоимости продукции растениеводства")
        self.resize(900, 650)

        self.tabs = QTabWidget()
        self.input_tab = InputTab()
        self.chart_tab = ChartTab(self)
        self.tabs.addTab(self.input_tab, "Ввод данных")
        self.tabs.addTab(self.chart_tab, "Диаграмма")
        self.input_tab.record_saved.connect(self.chart_tab.reload_years)
        self.setCentralWidget(self.tabs)

        self.name_label = QLabel("Разработчик: Киселева Оксана Витальевна")
        self.name_label.setAlignment(Qt.AlignCenter)
        self.statusBar().addPermanentWidget(self.name_label)


def main():
    app = QApplication(sys.argv)
    try:
        initialize_database()
    except SQLAlchemyError as error:
        QMessageBox.critical(None, "Ошибка базы данных", f"Открыть harvest.db не удалось.\n{error}")
        return 1
    window = MainWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
