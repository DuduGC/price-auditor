from decimal import Decimal
import pytest
pytestmark = pytest.mark.unit

from src.load import (
    calculate_variation_percent,
    classify_change,
)


def test_calculate_variation_percent_increase():
    result = calculate_variation_percent(
        Decimal("10.00"),
        12.0,
    )

    assert result == 20.0

def test_calculate_variation_percent_reduction():
    result = calculate_variation_percent(
        Decimal("20.00"),
        15.0,
    )

    assert result == -25.0

def test_calculate_variation_percent_zero_old_value():
    result = calculate_variation_percent(
        Decimal("0.00"),
        10.0,
    )

    assert result is None

def test_classify_change_as_increase():
    existing = {
        "max_value": Decimal("10.00"),
    }

    new = {
        "max_value": 12.0,
    }

    result = classify_change(existing, new)

    assert result == "AUMENTO"

def test_classify_change_as_reduction():
    existing = {
        "max_value": Decimal("20.00"),
    }

    new = {
        "max_value": 15.0,
    }

    result = classify_change(existing, new)

    assert result == "REDUÇÃO"

def test_classify_change_as_generic_change():
    existing = {
        "max_value": Decimal("20.00"),
    }

    new = {
        "max_value": 20.0,
    }

    result = classify_change(existing, new)

    assert result == "ALTERACAO"