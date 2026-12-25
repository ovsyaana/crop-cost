from math import ceil

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QComboBox, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget
from matplotlib.backend_bases import MouseButton
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from database import Record, Session
from input_tab import CROP_WASTE


PLAN_UNIT_COST = 1200


class ChartTab(QWidget):
    def __init__(self, parent_window):
        super().__init__(parent_window)
        self.parent_window = parent_window
        self.default_window_title = parent_window.windowTitle()
        self.rows = []
        self.series = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        filters = QHBoxLayout()
        self.crop_filter = QComboBox()
        self.crop_filter.addItem("Все культуры")
        for crop in CROP_WASTE:
            self.crop_filter.addItem(crop, crop)
        self.year_filter = QComboBox()
        self.draw_button = QPushButton("Структура цены")
        filters.addWidget(QLabel("Культура:"))
        filters.addWidget(self.crop_filter, 1)
        filters.addWidget(QLabel("Год:"))
        filters.addWidget(self.year_filter)
        filters.addWidget(self.draw_button)
        layout.addLayout(filters)

        self.figure = Figure(layout="constrained")
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas, 1)
        self.canvas.mpl_connect("button_press_event", self.on_click)
        self.canvas.mpl_connect("motion_notify_event", self.on_move)
        self.canvas.mpl_connect("figure_leave_event", self.reset_cursor)
        self.draw_button.clicked.connect(self.draw)
        self.reload_years()
        self.draw()

    def reload_years(self):
        selected_year = self.year_filter.currentData()
        try:
            with Session() as session:
                years = session.scalars(select(Record.year).distinct().order_by(Record.year)).all()
        except SQLAlchemyError as error:
            QMessageBox.critical(self, "Ошибка базы данных", f"Загрузить список лет не удалось.\n{error}")
            return

        self.year_filter.clear()
        self.year_filter.addItem("Все годы")
        for year in years:
            self.year_filter.addItem(str(year), year)
        self.year_filter.setCurrentIndex(max(0, self.year_filter.findData(selected_year)))

    def draw(self):
        crop = self.crop_filter.currentData()
        year = self.year_filter.currentData()
        query = select(Record).order_by(Record.year, Record.id)
        if crop is not None:
            query = query.where(Record.crop == crop)
        if year is not None:
            query = query.where(Record.year == year)
        try:
            with Session() as session:
                self.rows = session.scalars(query).all()
        except SQLAlchemyError as error:
            QMessageBox.critical(self, "Ошибка базы данных", f"Загрузить записи не удалось.\n{error}")
            return

        self.parent_window.setWindowTitle(self.default_window_title)
        self.reset_cursor()
        self.series = []
        self.figure.clear()
        axes = self.figure.add_subplot(111)
        if not self.rows:
            axes.set_axis_off()
            axes.text(
                0.5, 0.5, "Нет записей для выбранных фильтров",
                ha="center", va="center", transform=axes.transAxes,
            )
            self.canvas.draw()
            return

        positions = range(1, len(self.rows) + 1)
        actual = [row.unit_cost for row in self.rows]
        planned = [PLAN_UNIT_COST] * len(self.rows)
        axes.axhline(PLAN_UNIT_COST, color="#a75b08", linestyle="--", linewidth=1.2)
        plan_points = axes.scatter(
            positions, planned, marker="D", s=65, facecolors="white", edgecolors="#a75b08",
            label=f"План ({PLAN_UNIT_COST} руб./ц)", zorder=3,
        )
        axes.plot(positions, actual, color="#235c9e", linewidth=1.6)
        fact_points = axes.scatter(
            positions, actual, s=28, color="#235c9e", label="Факт", zorder=4,
        )
        self.series = [(fact_points, "Факт", actual), (plan_points, "План", planned)]

        spacing = ceil(len(self.rows) / 8)
        ticks = positions[::spacing]
        axes.set_xticks(ticks, [f"{self.rows[x - 1].year}\n№ {self.rows[x - 1].id}" for x in ticks])
        axes.set_xlabel("Год и номер записи")
        axes.set_ylabel("Себестоимость, руб./ц")
        axes.set_title("Фактическая и плановая себестоимость")
        axes.grid(axis="y", alpha=0.25)
        axes.legend(handles=[fact_points, plan_points])
        self.canvas.draw()

    def _point_at(self, event):
        if event.inaxes is None:
            return None
        nearest = None
        minimum_distance = float("inf")
        for artist, label, values in self.series:
            hit, details = artist.contains(event)
            if not hit:
                continue
            for index in details["ind"]:
                x, y = event.inaxes.transData.transform((index + 1, values[index]))
                distance = (x - event.x) ** 2 + (y - event.y) ** 2
                if distance < minimum_distance:
                    minimum_distance = distance
                    nearest = label, self.rows[index], values[index]
        return nearest

    def on_click(self, event):
        if event.button != MouseButton.LEFT:
            return
        point = self._point_at(event)
        if point is not None:
            label, row, value = point
            formatted = f"{value:.2f}".replace(".", ",")
            self.parent_window.setWindowTitle(
                f"{label} · {row.crop} · {row.year} · запись № {row.id} · {formatted} руб./ц"
            )

    def on_move(self, event):
        cursor = Qt.PointingHandCursor if self._point_at(event) else Qt.ArrowCursor
        self.canvas.setCursor(cursor)

    def reset_cursor(self, event=None):
        self.canvas.unsetCursor()
