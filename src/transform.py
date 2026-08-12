import pandas as pd


COLUMN_MAPPING = {
    "CodigoServico": "service_code",
    "Servico": "service_name",
    "Unidade": "unit",
    "DataVigencia": "effective_date",
    "ValorMaximo": "max_value",
    "TipoValor": "value_type",
    "Periodicidade": "frequency",
}


OUTPUT_COLUMNS = [
    "institution_cnpj",
    "customer_type",
    "service_code",
    "service_name",
    "unit",
    "effective_date",
    "max_value",
    "value_type",
    "frequency",
]


def transform_tariffs(records, institution_cnpj, customer_type):
    if not records:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    dataframe = pd.DataFrame(records)

    dataframe = dataframe.rename(columns=COLUMN_MAPPING)

    dataframe["institution_cnpj"] = institution_cnpj
    dataframe["customer_type"] = customer_type

    dataframe["effective_date"] = pd.to_datetime(
        dataframe["effective_date"],
        format="%Y-%m-%d",
    ).dt.date

    dataframe = dataframe[OUTPUT_COLUMNS]

    return dataframe