import pytest
from PyQt5.QtWidgets import QMessageBox
from sqlalchemy import select

from database import Record
from main import MainWindow


def test_save_writes_inputs_and_cost_and_updates_years(clean_db, monkeypatch):
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    window = MainWindow()
    tab = window.input_tab
    tab.crop.setCurrentText("Картофель")
    tab.year.setValue(2025)
    tab.area.setText("10,5")
    tab.yield_per_hectare.setText("100")
    tab.costs.setText("976.5")
    tab.save_button.click()

    with clean_db() as session:
        row = session.execute(select(Record)).scalar_one()
        assert row.crop == "Картофель"
        assert row.year == 2025
        assert row.area == 10.5
        assert row.yield_per_hectare == 100
        assert row.waste_percent == 7
        assert row.costs_thousands == 976.5
        assert row.unit_cost == pytest.approx(1000)
    assert window.chart_tab.year_filter.findData(2025) >= 0


@pytest.mark.parametrize("area", ["", "0", "-1", "nan", "текст"])
def test_invalid_area_is_not_saved(clean_db, monkeypatch, area):
    messages = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append(args[-1]))
    tab = MainWindow().input_tab
    tab.area.setText(area)
    tab.yield_per_hectare.setText("100")
    tab.costs.setText("900")
    tab.save()

    assert "Площадь посева" in messages[0]
    with clean_db() as session:
        assert session.scalars(select(Record)).all() == []
