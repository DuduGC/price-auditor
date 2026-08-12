from datetime import date

from src.transform import transform_tariffs

import pytest
pytestmark = pytest.mark.unit


def test_transform_tariffs_maps_schema():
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

    dataframe = transform_tariffs(
        records=records,
        institution_cnpj="13660104",
        customer_type="F",
    )

    row = dataframe.iloc[0]

    assert row["institution_cnpj"] == "13660104"
    assert row["customer_type"] == "F"
    assert row["service_code"] == "1101"
    assert row["service_name"] == "Cadastro"
    assert row["max_value"] == 55.0
    assert row["effective_date"] == date(2016, 10, 13)

def test_transform_tariffs_accepts_empty_list():
    dataframe = transform_tariffs(
        records=[],
        institution_cnpj="13660104",
        customer_type="F",
    )

    assert dataframe.empty