import json
from decimal import Decimal

from sqlalchemy import text


SELECT_CURRENT_TARIFF_SQL = text(
    """
    SELECT
        institution_cnpj,
        customer_type,
        service_code,
        service_name,
        unit,
        effective_date,
        max_value,
        value_type,
        frequency
    FROM current_tariffs
    WHERE institution_cnpj = :institution_cnpj
        AND customer_type = :customer_type
        AND service_code = :service_code
    """
)


SELECT_CURRENT_SERVICE_CODES_SQL = text(
    """
    SELECT
        service_code
    FROM current_tariffs
    WHERE institution_cnpj = :institution_cnpj
        AND customer_type = :customer_type
    """
)


SELECT_TARIFF_BY_KEY_SQL = text(
    """
    SELECT
        institution_cnpj,
        customer_type,
        service_code,
        service_name,
        unit,
        effective_date,
        max_value,
        value_type,
        frequency
    FROM current_tariffs
    WHERE institution_cnpj = :institution_cnpj
        AND customer_type = :customer_type
        AND service_code = :service_code
    """
)


INSERT_TARIFF_SQL = text(
    """
    INSERT INTO current_tariffs (
        institution_cnpj,
        customer_type,
        service_code,
        service_name,
        unit,
        effective_date,
        max_value,
        value_type,
        frequency
    )
    VALUES (
        :institution_cnpj,
        :customer_type,
        :service_code,
        :service_name,
        :unit,
        :effective_date,
        :max_value,
        :value_type,
        :frequency
    )
    """
)


INSERT_HISTORY_SQL = text(
    """
    INSERT INTO tariff_history (
        institution_cnpj,
        customer_type,
        service_code,
        service_name,
        unit,
        effective_date,
        max_value,
        value_type,
        frequency
    )
    VALUES (
        :institution_cnpj,
        :customer_type,
        :service_code,
        :service_name,
        :unit,
        :effective_date,
        :max_value,
        :value_type,
        :frequency
    )
    """
)


UPDATE_TARIFF_SQL = text(
    """
    UPDATE current_tariffs
    SET
        service_name = :service_name,
        unit = :unit,
        effective_date = :effective_date,
        max_value = :max_value,
        value_type = :value_type,
        frequency = :frequency,
        collected_at = CURRENT_TIMESTAMP
    WHERE institution_cnpj = :institution_cnpj
        AND customer_type = :customer_type
        AND service_code = :service_code
    """
)


DELETE_TARIFF_SQL = text(
    """
    DELETE FROM current_tariffs
    WHERE institution_cnpj = :institution_cnpj
        AND customer_type = :customer_type
        AND service_code = :service_code
    """
)


INSERT_REJECTED_TARIFF_SQL = text(
    """
    INSERT INTO rejected_tariffs (
        institution_cnpj,
        customer_type,
        service_code,
        raw_record,
        errors,
        run_id
    )
    VALUES (
        :institution_cnpj,
        :customer_type,
        :service_code,
        CAST(:raw_record AS JSONB),
        CAST(:errors AS JSONB),
        :run_id
    )
    """
)

INSERT_TARIFF_EVENT_SQL = text(
    """
    INSERT INTO tariff_events (
        run_id,
        event_type,
        institution_cnpj,
        customer_type,
        service_code,
        old_value,
        new_value,
        variation_percent
    )
    VALUES (
        :run_id,
        :event_type,
        :institution_cnpj,
        :customer_type,
        :service_code,
        :old_value,
        :new_value,
        :variation_percent
    )
    """
)


COMPARE_FIELDS = (
    "service_name",
    "unit",
    "effective_date",
    "max_value",
    "value_type",
    "frequency",
)


def has_changes(existing_row, new_record):
    for field in COMPARE_FIELDS:
        if existing_row[field] != new_record[field]:
            return True

    return False


def calculate_variation_percent(old_value, new_value):
    if old_value is None or new_value is None:
        return None

    old_value = Decimal(str(old_value))
    new_value = Decimal(str(new_value))

    if old_value == 0:
        return None

    variation = (
        (new_value - old_value)
        / old_value
    ) * Decimal("100")

    return round(float(variation), 2)


def classify_change(existing_row, new_record):
    old_value = existing_row["max_value"]
    new_value = new_record["max_value"]

    if old_value is None or new_value is None:
        return "ALTERACAO"

    old_value = Decimal(str(old_value))
    new_value = Decimal(str(new_value))

    if new_value > old_value:
        return "AUMENTO"

    if new_value < old_value:
        return "REDUÇÃO"

    return "ALTERACAO"


def detect_and_remove_missing_tariffs(
    connection,
    institution_cnpj,
    customer_type,
    incoming_service_codes,
):
    result = connection.execute(
        SELECT_CURRENT_SERVICE_CODES_SQL,
        {
            "institution_cnpj": institution_cnpj,
            "customer_type": customer_type,
        },
    )

    current_service_codes = {
        row["service_code"]
        for row in result.mappings()
    }

    removed_service_codes = (
        current_service_codes
        - incoming_service_codes
    )

    events = []

    for service_code in removed_service_codes:
        key = {
            "institution_cnpj": institution_cnpj,
            "customer_type": customer_type,
            "service_code": service_code,
        }

        result = connection.execute(
            SELECT_TARIFF_BY_KEY_SQL,
            key,
        )

        existing = result.mappings().one()

        connection.execute(
            INSERT_HISTORY_SQL,
            dict(existing),
        )

        connection.execute(
            DELETE_TARIFF_SQL,
            key,
        )

        events.append(
            {
                "event_type": "REMOVIDA",
                "institution_cnpj": institution_cnpj,
                "customer_type": customer_type,
                "service_code": service_code,
                "old_value": existing["max_value"],
                "new_value": None,
                "variation_percent": None,
            }
        )

    return events


def load_tariffs(connection, dataframe, detect_removals=False):
    records = dataframe.to_dict(orient="records")

    incoming_service_codes = {
        record["service_code"]
        for record in records
    }

    inserted = 0
    updated = 0
    unchanged = 0
    removed = 0
    events = []

    for record in records:
        result = connection.execute(
            SELECT_CURRENT_TARIFF_SQL,
            record,
        )

        existing = result.mappings().first()

        if existing is None:
            connection.execute(
                INSERT_TARIFF_SQL,
                record,
            )

            inserted += 1

            events.append(
                {
                    "event_type": "NOVA",
                    "institution_cnpj": record["institution_cnpj"],
                    "customer_type": record["customer_type"],
                    "service_code": record["service_code"],
                    "old_value": None,
                    "new_value": record["max_value"],
                    "variation_percent": None,
                }
            )

            continue

        if has_changes(existing, record):
            event_type = classify_change(
                existing,
                record,
            )

            variation_percent = calculate_variation_percent(
                existing["max_value"],
                record["max_value"],
            )

            connection.execute(
                INSERT_HISTORY_SQL,
                dict(existing),
            )

            connection.execute(
                UPDATE_TARIFF_SQL,
                record,
            )

            updated += 1

            events.append(
                {
                    "event_type": event_type,
                    "institution_cnpj": record["institution_cnpj"],
                    "customer_type": record["customer_type"],
                    "service_code": record["service_code"],
                    "old_value": existing["max_value"],
                    "new_value": record["max_value"],
                    "variation_percent": variation_percent,
                }
            )

        else:
            unchanged += 1

    if detect_removals and records:
        institution_cnpj = records[0]["institution_cnpj"]
        customer_type = records[0]["customer_type"]

        removal_events = detect_and_remove_missing_tariffs(
            connection=connection,
            institution_cnpj=institution_cnpj,
            customer_type=customer_type,
            incoming_service_codes=incoming_service_codes,
        )

        removed = len(removal_events)

        events.extend(removal_events)

    return {
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "removed": removed,
        "events": events,
    }


def load_rejected_tariffs(
    engine,
    rejected_records,
    institution_cnpj,
    customer_type,
    run_id,
):
    records_to_insert = []

    for rejected in rejected_records:
        raw_record = rejected["record"]
        errors = rejected["errors"]

        records_to_insert.append(
            {
                "institution_cnpj": institution_cnpj,
                "customer_type": customer_type,
                "service_code": raw_record.get("CodigoServico"),
                "raw_record": json.dumps(
                    raw_record,
                    ensure_ascii=False,
                ),
                "errors": json.dumps(
                    errors,
                    ensure_ascii=False,
                ),
                "run_id": run_id,
            }
        )

    if not records_to_insert:
        return 0

    with engine.begin() as connection:
        connection.execute(
            INSERT_REJECTED_TARIFF_SQL,
            records_to_insert,
        )

    return len(records_to_insert)

def load_tariff_events(connection, events, run_id):
    if not events:
        return 0

    records_to_insert = []

    for event in events:
        records_to_insert.append(
            {
                "run_id": run_id,
                "event_type": event["event_type"],
                "institution_cnpj": event["institution_cnpj"],
                "customer_type": event["customer_type"],
                "service_code": event["service_code"],
                "old_value": event["old_value"],
                "new_value": event["new_value"],
                "variation_percent": event["variation_percent"],
            }
        )

    connection.execute(
        INSERT_TARIFF_EVENT_SQL,
        records_to_insert,
    )

    return len(records_to_insert)