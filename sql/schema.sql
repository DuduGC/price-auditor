CREATE TABLE current_tariffs (
    id BIGSERIAL PRIMARY KEY,

    institution_cnpj VARCHAR(14) NOT NULL,

    customer_type CHAR(1) NOT NULL
        CHECK (customer_type IN ('F', 'J')),

    service_code VARCHAR(50) NOT NULL,

    service_name TEXT NOT NULL,

    unit VARCHAR(100),

    effective_date DATE NOT NULL,

    max_value NUMERIC(12, 2),

    value_type VARCHAR(50),

    frequency VARCHAR(100),

    collected_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_current_tariff
        UNIQUE (
            institution_cnpj,
            customer_type,
            service_code
        )
);


CREATE TABLE tariff_history (
    id BIGSERIAL PRIMARY KEY,

    institution_cnpj VARCHAR(14) NOT NULL,

    customer_type CHAR(1) NOT NULL
        CHECK (customer_type IN ('F', 'J')),

    service_code VARCHAR(50) NOT NULL,

    service_name TEXT NOT NULL,

    unit VARCHAR(100),

    effective_date DATE NOT NULL,

    max_value NUMERIC(12, 2),

    value_type VARCHAR(50),

    frequency VARCHAR(100),

    archived_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE etl_runs (
    run_id BIGSERIAL PRIMARY KEY,

    started_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    finished_at TIMESTAMP,

    status VARCHAR(20) NOT NULL
        CHECK (
            status IN (
                'RUNNING',
                'SUCCESS',
                'FAILED'
            )
        ),

    extracted_count INTEGER NOT NULL
        DEFAULT 0,

    valid_count INTEGER NOT NULL
        DEFAULT 0,

    rejected_count INTEGER NOT NULL
        DEFAULT 0,

    inserted_count INTEGER NOT NULL
        DEFAULT 0,

    updated_count INTEGER NOT NULL
        DEFAULT 0,

    unchanged_count INTEGER NOT NULL
        DEFAULT 0,

    removed_count INTEGER NOT NULL
        DEFAULT 0,

    error_message TEXT

    
);


CREATE TABLE rejected_tariffs (
    id BIGSERIAL PRIMARY KEY,

    institution_cnpj VARCHAR(14) NOT NULL,

    customer_type CHAR(1) NOT NULL
        CHECK (customer_type IN ('F', 'J')),

    service_code VARCHAR(50),

    raw_record JSONB NOT NULL,

    errors JSONB NOT NULL,

    rejected_at TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    run_id BIGINT,

    CONSTRAINT fk_rejected_tariffs_run
        FOREIGN KEY (run_id)
        REFERENCES etl_runs(run_id)
);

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