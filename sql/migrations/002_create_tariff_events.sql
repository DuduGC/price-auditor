CREATE TABLE tariff_events (
    event_id BIGSERIAL PRIMARY KEY,

    run_id BIGINT NOT NULL,

    event_type VARCHAR(20) NOT NULL
        CHECK (
            event_type IN (
                'NOVA',
                'AUMENTO',
                'REDUÇÃO',
                'ALTERACAO',
                'REMOVIDA'
            )
        ),

    institution_cnpj VARCHAR(14) NOT NULL,

    customer_type CHAR(1) NOT NULL
        CHECK (customer_type IN ('F', 'J')),

    service_code VARCHAR(50) NOT NULL,

    old_value NUMERIC(12, 2),

    new_value NUMERIC(12, 2),

    variation_percent NUMERIC(10, 2),

    created_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_tariff_events_run
        FOREIGN KEY (run_id)
        REFERENCES etl_runs(run_id)
);