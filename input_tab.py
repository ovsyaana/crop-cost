from datetime import date
from math import isfinite

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from database import Record, Session


CROP_WASTE = {
    "Овощи открытого грунта": 10,
    "Картофель": 7,
    "Овощи закрытого грунта": 5,
}


def calculate_unit_cost(area, yield_per_hectare, waste_percent, costs_thousands):
    marketable_yield = area * yield_per_hectare * (1 - waste_percent / 100)
    if not isfinite(marketable_yield) or marketable_yield <= 0:
        raise ValueError("Проверьте площадь и урожайность. Объём продукции должен быть больше нуля.")
    unit_cost = costs_thousands * 1000 / marketable_yield
    if not isfinite(unit_cost):
        raise ValueError("Значение себестоимости слишком велико. Проверьте исходные данные.")
    return unit_cost


class InputTab(QWidget):
    record_saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        self.crop = QComboBox()
        self.crop.addItems(CROP_WASTE)
        self.year = QSpinBox()
        self.year.setRange(1, 9999)
        self.year.setValue(date.today().year)
        self.area = QLineEdit()
        self.yield_per_hectare = QLineEdit()
        self.costs = QLineEdit()
        self.waste = QLineEdit()
        self.waste.setReadOnly(True)

        data_group = QGroupBox("Исходные данные")
        form = QFormLayout(data_group)
        form.setVerticalSpacing(9)
        form.addRow("&Культура:", self.crop)
        form.addRow("&Год:", self.year)
        form.addRow("&Площадь посева, га:", self.area)
        form.addRow("&Урожайность, ц/га:", self.yield_per_hectare)
        form.addRow("Производственные &затраты, тыс. руб.:", self.costs)
        form.addRow("Отходы по справочнику, %:", self.waste)
        layout.addWidget(data_group)

        self.completeness = QProgressBar()
        self.completeness.setToolTip(
            "Учитываются культура, год, площадь, урожайность и производственные затраты."
        )
        progress_row = QFormLayout()
        progress_row.addRow("Заполненность данных:", self.completeness)
        layout.addLayout(progress_row)

        self.unit_cost_result = QLineEdit()
        self.unit_cost_result.setReadOnly(True)
        result_group = QGroupBox("Результат")
        results = QFormLayout(result_group)
        results.addRow("Себестоимость, руб./ц:", self.unit_cost_result)
        layout.addWidget(result_group)

        buttons = QHBoxLayout()
        self.calculate_button = QPushButton("Себестоимость 1 ц")
        self.save_button = QPushButton("Сохранить в БД")
        buttons.addWidget(self.calculate_button)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)
        layout.addStretch()

        self.numeric_fields = (self.area, self.yield_per_hectare, self.costs)
        self.crop.currentIndexChanged.connect(self.update_waste)
        self.year.lineEdit().textChanged.connect(self.update_form)
        for field in self.numeric_fields:
            field.textChanged.connect(self.update_form)
        self.calculate_button.clicked.connect(self.calculate)
        self.save_button.clicked.connect(self.save)
        self.update_waste()

    def update_waste(self):
        self.waste.setText(str(CROP_WASTE[self.crop.currentText()]))
        self.update_form()

    def update_form(self):
        entered = (
            self.crop.currentText(),
            self.year.cleanText(),
            *(field.text() for field in self.numeric_fields),
        )
        filled = sum(bool(text.strip()) for text in entered)
        self.completeness.setValue(filled * 100 // len(entered))
        self.unit_cost_result.clear()

    @staticmethod
    def _read_number(field, name, allow_zero=False):
        try:
            value = float(field.text().strip().replace(",", "."))
        except ValueError:
            value = float("nan")
        if not isfinite(value) or value < 0 or (value == 0 and not allow_zero):
            field.setFocus()
            requirement = "число не меньше нуля" if allow_zero else "число больше нуля"
            raise ValueError(f"В поле «{name}» введите {requirement}.")
        return value

    def calculate(self):
        crop = self.crop.currentText()
        waste_percent = CROP_WASTE[crop]
        try:
            area = self._read_number(self.area, "Площадь посева")
            yield_per_hectare = self._read_number(self.yield_per_hectare, "Урожайность")
            costs = self._read_number(self.costs, "Производственные затраты", allow_zero=True)
            unit_cost = calculate_unit_cost(area, yield_per_hectare, waste_percent, costs)
        except ValueError as error:
            QMessageBox.warning(self, "Проверьте данные", str(error))
            return None

        self.unit_cost_result.setText(f"{unit_cost:.2f}".replace(".", ","))
        return Record(
            crop=crop,
            year=self.year.value(),
            area=area,
            yield_per_hectare=yield_per_hectare,
            waste_percent=waste_percent,
            costs_thousands=costs,
            unit_cost=unit_cost,
        )

    def save(self):
        record = self.calculate()
        if record is None:
            return
        try:
            with Session.begin() as session:
                session.add(record)
        except SQLAlchemyError as error:
            QMessageBox.critical(self, "Ошибка базы данных", f"Сохранить запись не удалось.\n{error}")
            return
        self.record_saved.emit()
        QMessageBox.information(self, "Готово", "Запись сохранена.")
