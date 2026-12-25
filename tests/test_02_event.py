import pytest
from PyQt5.QtCore import Qt
from matplotlib.backend_bases import MouseButton, MouseEvent

from chart_tab import PLAN_UNIT_COST
from database import Record
from input_tab import InputTab
from main import MainWindow


def test_waste_and_progress_follow_the_form():
    tab = InputTab()
    assert tab.waste.text() == "10"
    assert tab.completeness.value() == 40
    tab.crop.setCurrentText("Овощи закрытого грунта")
    tab.area.setText("10")
    assert tab.waste.text() == "5"
    assert tab.completeness.value() == 60
    tab.yield_per_hectare.setText("100")
    tab.costs.setText("950")
    assert tab.completeness.value() == 100
    tab.area.clear()
    assert tab.completeness.value() == 80


@pytest.mark.parametrize("value, label", [(1000, "Факт"), (PLAN_UNIT_COST, "План")])
def test_chart_filters_and_mouse_events(clean_db, value, label):
    with clean_db.begin() as session:
        for crop, year, cost in (
            ("Картофель", 2024, 800),
            ("Овощи открытого грунта", 2025, 900),
            ("Картофель", 2025, 1000),
        ):
            session.add(Record(
                crop=crop, year=year, area=10, yield_per_hectare=100,
                waste_percent=7 if crop == "Картофель" else 10,
                costs_thousands=cost, unit_cost=cost,
            ))

    window = MainWindow()
    tab = window.chart_tab
    tab.crop_filter.setCurrentText("Картофель")
    tab.year_filter.setCurrentText("2025")
    tab.draw_button.click()
    assert [row.unit_cost for row in tab.rows] == [1000]
    axes = tab.figure.axes[0]
    x, y = axes.transData.transform((1, value))
    move = MouseEvent("motion_notify_event", tab.canvas, x, y)
    tab.canvas.callbacks.process(move.name, move)
    assert tab.canvas.cursor().shape() == Qt.PointingHandCursor
    click = MouseEvent("button_press_event", tab.canvas, x, y, button=MouseButton.LEFT)
    tab.canvas.callbacks.process(click.name, click)
    assert window.windowTitle() == f"{label} · Картофель · 2025 · запись № 3 · {value},00 руб./ц"

    tab.crop_filter.setCurrentText("Овощи закрытого грунта")
    tab.draw_button.click()
    assert not tab.rows
    assert tab.canvas.cursor().shape() == Qt.ArrowCursor
