from datetime import datetime


REQUIRED_FIELDS = (
    "CodigoServico",
    "Servico",
    "DataVigencia",
    "ValorMaximo",
)


def is_valid_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def validate_tariffs(records, institution_cnpj, customer_type):
    valid_records = []
    rejected_records = []
    seen_keys = set()

    for record in records:
        errors = []

        for field in REQUIRED_FIELDS:
            if field not in record or record[field] is None:
                errors.append(f"Campo obrigatório ausente: {field}")

        service_code = record.get("CodigoServico")
        service_name = record.get("Servico")
        effective_date = record.get("DataVigencia")
        max_value = record.get("ValorMaximo")

        if service_code == "":
            errors.append("CodigoServico vazio.")

        if isinstance(service_name, str) and not service_name.strip():
            errors.append("Servico vazio.")

        if effective_date is not None and not is_valid_date(effective_date):
            errors.append("DataVigencia inválida.")

        if max_value is not None:
            if not isinstance(max_value, (int, float)):
                errors.append("ValorMaximo deve ser numérico.")
            elif max_value < 0:
                errors.append("ValorMaximo não pode ser negativo.")

        record_key = (
            institution_cnpj,
            customer_type,
            service_code,
        )

        if record_key in seen_keys:
            errors.append("Registro duplicado.")

        seen_keys.add(record_key)

        if errors:
            rejected_records.append(
                {
                    "record": record,
                    "errors": errors,
                }
            )
        else:
            valid_records.append(record)

    return valid_records, rejected_records