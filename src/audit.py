from sqlalchemy import text


START_RUN_SQL = text(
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


FINISH_RUN_SUCCESS_SQL = text(
    """
    UPDATE etl_runs
    SET
        finished_at = CURRENT_TIMESTAMP,
        status = 'SUCCESS',
        extracted_count = :extracted_count,
        valid_count = :valid_count,
        rejected_count = :rejected_count,
        inserted_count = :inserted_count,
        updated_count = :updated_count,
        unchanged_count = :unchanged_count,
        removed_count = :removed_count,
        error_message = NULL
    WHERE run_id = :run_id
    """
)


FINISH_RUN_FAILED_SQL = text(
    """
    UPDATE etl_runs
    SET
        finished_at = CURRENT_TIMESTAMP,
        status = 'FAILED',
        error_message = :error_message
    WHERE run_id = :run_id
    """
)


def start_etl_run(engine):
    with engine.begin() as connection:
        result = connection.execute(START_RUN_SQL)

        run_id = result.scalar_one()

    return run_id


def finish_etl_run_success(
    engine,
    run_id,
    extracted_count,
    valid_count,
    rejected_count,
    inserted_count,
    updated_count,
    unchanged_count,
    removed_count,
):
    with engine.begin() as connection:
        connection.execute(
            FINISH_RUN_SUCCESS_SQL,
            {
                "run_id": run_id,
                "extracted_count": extracted_count,
                "valid_count": valid_count,
                "rejected_count": rejected_count,
                "inserted_count": inserted_count,
                "updated_count": updated_count,
                "unchanged_count": unchanged_count,
                "removed_count": removed_count,
            },
        )


def finish_etl_run_failed(
    engine,
    run_id,
    error_message,
):
    with engine.begin() as connection:
        connection.execute(
            FINISH_RUN_FAILED_SQL,
            {
                "run_id": run_id,
                "error_message": error_message,
            },
        )