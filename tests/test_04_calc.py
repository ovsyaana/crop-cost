from input_tab import InputTab


def test_calculation_button_displays_cost_and_edits_clear_it():
    tab = InputTab()
    tab.area.setText("10")
    tab.yield_per_hectare.setText("100")
    tab.costs.setText("1080")
    tab.calculate_button.click()
    assert tab.unit_cost_result.text() == "1200,00"

    tab.crop.setCurrentText("Картофель")
    assert tab.unit_cost_result.text() == ""
    tab.calculate_button.click()
    assert tab.unit_cost_result.text() == "1161,29"
