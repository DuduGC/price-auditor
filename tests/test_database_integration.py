from datetime import date

import pandas as pd
import pytest

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from src.load import load_tariffs, load_tariff_events

pytestmark = pytest.mark.integration


def test_database_connection(db_connection):
    result = db_connection.execute(
        text(
            """
            SELECT
                current_user,
                current_database()
            """
        )
    )

    row = result.one()

    assert row[0] == "price_auditor_app"
    assert row[1] == "price_auditor"

def test_insert_tariff_inside_transaction(db_connection):
    db_connection.execute(
        text(
            """
            INSERT INTO current_tariffs (
                institution_cnpj,
                customer_type,
                service_code,
                service_name,
                effective_date,
                max_value
            )
            VALUES (
                :institution_cnpj,
                :customer_type,
                :service_code,
                :service_name,
                :effective_date,
                :max_value
            )
            """
        ),
        {
            "institution_cnpj": "99999999",
            "customer_type": "F",
            "service_code": "TEST001",
            "service_name": "Tarifa de integração",
            "effective_date": "2026-08-12",
            "max_value": 25.00,
        },
    )

    result = db_connection.execute(
        text(
            """
            SELECT
                service_code,
                service_name,
                max_value
            FROM current_tariffs
            WHERE institution_cnpj = :institution_cnpj
                AND customer_type = :customer_type
                AND service_code = :service_code
            """
        ),
        {
            "institution_cnpj": "99999999",
            "customer_type": "F",
            "service_code": "TEST001",
        },
    )

    row = result.mappings().one()

    assert row["service_code"] == "TEST001"
    assert row["service_name"] == "Tarifa de integração"
    assert float(row["max_value"]) == 25.00

def test_database_rejects_invalid_customer_type(db_connection):
    with pytest.raises(IntegrityError):
        db_connection.execute(
            text(
                """
                INSERT INTO current_tariffs (
                    institution_cnpj,
                    customer_type,
                    service_code,
                    service_name,
                    effective_date
                )
                VALUES (
                    :institution_cnpj,
                    :customer_type,
                    :service_code,
                    :service_name,
                    :effective_date
                )
                """
            ),
            {
                "institution_cnpj": "99999999",
                "customer_type": "X",
                "service_code": "TEST002",
                "service_name": "Registro inválido",
                "effective_date": "2026-08-12",
            },
        )

def test_database_rejects_duplicate_business_key(db_connection):
    params = {
        "institution_cnpj": "99999999",
        "customer_type": "F",
        "service_code": "TEST003",
        "service_name": "Duplicidade",
        "effective_date": "2026-08-12",
    }

    query = text(
        """
        INSERT INTO current_tariffs (
            institution_cnpj,
            customer_type,
            service_code,
            service_name,
            effective_date
        )
        VALUES (
            :institution_cnpj,
            :customer_type,
            :service_code,
            :service_name,
            :effective_date
        )
        """
    )

    db_connection.execute(
        query,
        params,
    )

    with pytest.raises(IntegrityError):
        db_connection.execute(
            query,
            params,
        )

def test_insert_tariff_event(db_connection):
    run_result = db_connection.execute(
        text(
            """
            INSERT INTO etl_runs (
                status
            )
            VALUES (
                'RUNNING'
            )
            RETURNING run_id
            """
        )
    )

    run_id = run_result.scalar_one()

    db_connection.execute(
        text(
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
        ),
        {
            "run_id": run_id,
            "event_type": "AUMENTO",
            "institution_cnpj": "99999999",
            "customer_type": "F",
            "service_code": "EVENT001",
            "old_value": 10.00,
            "new_value": 12.00,
            "variation_percent": 20.00,
        },
    )

    result = db_connection.execute(
        text(
            """
            SELECT
                run_id,
                event_type,
                service_code,
                old_value,
                new_value,
                variation_percent
            FROM tariff_events
            WHERE service_code = 'EVENT001'
            """
        )
    )

    row = result.mappings().one()

    assert row["run_id"] == run_id
    assert row["event_type"] == "AUMENTO"
    assert row["service_code"] == "EVENT001"
    assert float(row["old_value"]) == 10.00
    assert float(row["new_value"]) == 12.00
    assert float(row["variation_percent"]) == 20.00

def test_tariff_event_is_linked_to_etl_run(db_connection):
    run_result = db_connection.execute(
        text(
            """
            INSERT INTO etl_runs (
                status
            )
            VALUES (
                'RUNNING'
            )
            RETURNING run_id
            """
        )
    )

    run_id = run_result.scalar_one()

    db_connection.execute(
        text(
            """
            INSERT INTO tariff_events (
                run_id,
                event_type,
                institution_cnpj,
                customer_type,
                service_code,
                new_value
            )
            VALUES (
                :run_id,
                'NOVA',
                '99999999',
                'F',
                'EVENT002',
                30.00
            )
            """
        ),
        {
            "run_id": run_id,
        },
    )

    result = db_connection.execute(
        text(
            """
            SELECT
                r.run_id,
                r.status,
                e.event_type,
                e.service_code
            FROM etl_runs AS r
            JOIN tariff_events AS e
                ON e.run_id = r.run_id
            WHERE e.service_code = 'EVENT002'
            """
        )
    )

    row = result.mappings().one()

    assert row["run_id"] == run_id
    assert row["status"] == "RUNNING"
    assert row["event_type"] == "NOVA"
    assert row["service_code"] == "EVENT002"

def test_tariff_event_rejects_nonexistent_run_id(db_connection):
    with pytest.raises(IntegrityError):
        db_connection.execute(
            text(
                """
                INSERT INTO tariff_events (
                    run_id,
                    event_type,
                    institution_cnpj,
                    customer_type,
                    service_code,
                    new_value
                )
                VALUES (
                    :run_id,
                    'NOVA',
                    '99999999',
                    'F',
                    'EVENT003',
                    30.00
                )
                """
            ),
            {
                "run_id": 999999999,
            },
        )

def test_atomic_load_rolls_back_when_event_insert_fails():
    from src.database import create_db_engine

    engine = create_db_engine()

    dataframe = pd.DataFrame(
        [
            {
                "institution_cnpj": "99999999",
                "customer_type": "F",
                "service_code": "ATOMIC001",
                "service_name": "Teste de atomicidade",
                "unit": "Por evento",
                "effective_date": date(2026, 8, 12),
                "max_value": 10.00,
                "value_type": "Real",
                "frequency": "Por evento",
            }
        ]
    )

    with engine.begin() as connection:
        result = connection.execute(
            text(
                """
                INSERT INTO etl_runs (
                    status
                )
                VALUES (
                    'RUNNING'
                )
                RETURNING run_id
                """
            )
        )

        run_id = result.scalar_one()

        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                load_result = load_tariffs(
                    connection=connection,
                    dataframe=dataframe,
                    detect_removals=False,
                )

                load_result["events"][0]["event_type"] = "EVENTO_INVALIDO"

                load_tariff_events(
                    connection=connection,
                    events=load_result["events"],
                    run_id=run_id,
                )

            with engine.connect() as connection:
                current_count = connection.execute(
                    text(
                        """
                        SELECT COUNT(*)
                        FROM current_tariffs
                        WHERE institution_cnpj = '99999999'
                            AND service_code = 'ATOMIC001'
                        """
                    )
                ).scalar_one()

                history_count = connection.execute(
                    text(
                        """
                        SELECT COUNT(*)
                        FROM tariff_history
                        WHERE institution_cnpj = '99999999'
                            AND service_code = 'ATOMIC001'
                        """
                    )
                ).scalar_one()

                event_count = connection.execute(
                    text(
                        """
                        SELECT COUNT(*)
                        FROM tariff_events
                        WHERE institution_cnpj = '99999999'
                            AND service_code = 'ATOMIC001'
                        """
                    )
                ).scalar_one()

            with engine.begin() as connection:
                connection.execute(
                    text(
                        """
                        DELETE FROM etl_runs
                        WHERE run_id = :run_id
                        """
                    ),
                    {
                        "run_id": run_id,
                    },
                )