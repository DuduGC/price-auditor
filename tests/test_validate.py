import pytest
from src.validate import validate_tariffs

pytestmark = pytest.mark.unit

def test_validate_accepts_valid_record():
    records = [
        {
            "CodigoServico": "1101",
            "Servico": "Cadastro",
            "Unidade": "Por cliente",
            "DataVigencia": "2016-10-13",
            "ValorMaximo": 55.0,
            "TipoValor": "Real",
            "Periodicidade": "Por evento",
        }
    ]

    valid, rejected = validate_tariffs(
        records=records,
        institution_cnpj="13660104",
        customer_type="F",
    )

    assert len(valid) == 1
    assert len(rejected) == 0

def test_validate_rejects_negative_value():
    records = [
        {
            "CodigoServico": "2201",
            "Servico": "Teste",
            "DataVigencia": "2026-08-11",
            "ValorMaximo": -10.0,
        }
    ]

    valid, rejected = validate_tariffs(
        records=records,
        institution_cnpj="13660104",
        customer_type="F",
    )

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "ValorMaximo não pode ser negativo." in rejected[0]["errors"]

def test_validate_rejects_invalid_date():
    records = [
        {
            "CodigoServico": "3301",
            "Servico": "Teste",
            "DataVigencia": "11/08/2026",
            "ValorMaximo": 10.0,
        }
    ]

    valid, rejected = validate_tariffs(
        records=records,
        institution_cnpj="13660104",
        customer_type="F",
    )

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "DataVigencia inválida." in rejected[0]["errors"]

def test_validate_rejects_duplicate_record():
    records = [
        {
            "CodigoServico": "4401",
            "Servico": "Teste A",
            "DataVigencia": "2026-08-11",
            "ValorMaximo": 10.0,
        },
        {
            "CodigoServico": "4401",
            "Servico": "Teste B",
            "DataVigencia": "2026-08-11",
            "ValorMaximo": 20.0,
        },
    ]

    valid, rejected = validate_tariffs(
        records=records,
        institution_cnpj="13660104",
        customer_type="F",
    )

    assert len(valid) == 1
    assert len(rejected) == 1
    assert "Registro duplicado." in rejected[0]["errors"]