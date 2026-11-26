from src.audit import (
    finish_etl_run_failed,
    finish_etl_run_success,
    start_etl_run,
)
from src.database import create_db_engine
from src.extract import fetch_tariffs
from src.load import (
    load_rejected_tariffs,
    load_tariffs,
    load_tariff_events
)
from src.transform import transform_tariffs
from src.validate import validate_tariffs
from src.logger import get_logger

logger = get_logger("pipeline")


def run_pipeline(
    cnpj,
    customer_type,
    limit=5,
):
    engine = create_db_engine()

    run_id = start_etl_run(engine)

    logger.info(
    "Pipeline iniciado | run_id=%s | cnpj=%s | customer_type=%s",
    run_id,
    cnpj,
    customer_type,
)

    try:
        records = fetch_tariffs(
            cnpj=cnpj,
            customer_type=customer_type,
            limit=limit,
        )

        logger.info(
            "Extração concluída | run_id=%s | extracted=%s",
            run_id,
            len(records),
)

        valid_records, rejected_records = validate_tariffs(
            records=records,
            institution_cnpj=cnpj,
            customer_type=customer_type,
        )

        logger.info(
            (
                "Validação concluída | run_id=%s "
                "| valid=%s | rejected=%s"
            ),
            run_id,
            len(valid_records),
            len(rejected_records),
)

        load_rejected_tariffs(
            engine=engine,
            rejected_records=rejected_records,
            institution_cnpj=cnpj,
            customer_type=customer_type,
            run_id=run_id,
        )

        dataframe = transform_tariffs(
            records=valid_records,
            institution_cnpj=cnpj,
            customer_type=customer_type,
        )

        with engine.begin() as connection:
            load_result = load_tariffs(
                connection=connection,
                dataframe=dataframe,
                detect_removals=(limit is None),
            )

            event_count = load_tariff_events(
                connection=connection,
                events=load_result["events"],
                run_id=run_id,
            )

        logger.info(
            "Eventos persistidos | run_id=%s | event_count=%s",
            run_id,
            event_count,
)

        logger.info(
            (
                "Carga concluída | run_id=%s "
                "| inserted=%s "
                "| updated=%s "
                "| unchanged=%s "
                "| removed=%s"
            ),
            run_id,
            load_result["inserted"],
            load_result["updated"],
            load_result["unchanged"],
            load_result["removed"],
)

        finish_etl_run_success(
            engine=engine,
            run_id=run_id,
            extracted_count=len(records),
            valid_count=len(valid_records),
            rejected_count=len(rejected_records),
            inserted_count=load_result["inserted"],
            updated_count=load_result["updated"],
            unchanged_count=load_result["unchanged"],
            removed_count=load_result["removed"],
        )

        logger.info(
            "Pipeline finalizado com sucesso | run_id=%s",
            run_id,
)

        return {
            "run_id": run_id,
            "extracted": len(records),
            "valid": len(valid_records),
            "rejected": len(rejected_records),
            "inserted": load_result["inserted"],
            "updated": load_result["updated"],
            "unchanged": load_result["unchanged"],
            "removed": load_result["removed"],
            "events": load_result["events"],
            "event_count": event_count,
        }

    except Exception:
        logger.exception(
            "Falha durante execução do pipeline | run_id=%s",
            run_id,
    )

        finish_etl_run_failed(
            engine=engine,
            run_id=run_id,
            error_message="Falha durante execução do pipeline.",
        )

    raise

