import pytest

from input_tab import CROP_WASTE, calculate_unit_cost


@pytest.mark.parametrize(
    "crop, waste, costs",
    [
        ("Овощи открытого грунта", 10, 900),
        ("Картофель", 7, 930),
        ("Овощи закрытого грунта", 5, 950),
    ],
)
def test_unit_cost_formula(crop, waste, costs):
    assert CROP_WASTE[crop] == waste
    assert calculate_unit_cost(10, 100, waste, costs) == pytest.approx(1000)


def test_zero_costs_are_valid():
    assert calculate_unit_cost(10, 100, 7, 0) == 0
