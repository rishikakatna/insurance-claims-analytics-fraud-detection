-- Star schema DDL for Insurance Claims Warehouse (PostgreSQL)

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS dim_policy (
    policy_sk         BIGSERIAL PRIMARY KEY,
    policy_id         VARCHAR(64) NOT NULL UNIQUE,
    policy_type       VARCHAR(32) NOT NULL,
    line_of_business  VARCHAR(32) NOT NULL,
    premium_annual    NUMERIC(14, 2),
    coverage_amount   NUMERIC(14, 2),
    region            VARCHAR(32),
    state_code        CHAR(2),
    effective_date    DATE,
    snapshot_as_of    DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS dim_provider (
    provider_sk       BIGSERIAL PRIMARY KEY,
    provider_npi      VARCHAR(20) NOT NULL UNIQUE,
    provider_name     VARCHAR(128),
    specialty         VARCHAR(64),
    state_code        CHAR(2),
    network_tier      VARCHAR(24)
);

CREATE TABLE IF NOT EXISTS dim_claimant (
    claimant_sk     BIGSERIAL PRIMARY KEY,
    claimant_id     VARCHAR(64) NOT NULL UNIQUE,
    age_band        VARCHAR(16),
    gender_code     CHAR(1),
    state_code      CHAR(2),
    risk_tier       VARCHAR(16)
);

CREATE TABLE IF NOT EXISTS fact_claims (
    claim_id              VARCHAR(64) PRIMARY KEY,
    policy_sk             BIGINT REFERENCES dim_policy(policy_sk),
    provider_sk           BIGINT REFERENCES dim_provider(provider_sk),
    claimant_sk           BIGINT REFERENCES dim_claimant(claimant_sk),
    payer_type            VARCHAR(32) NOT NULL,
    claim_type            VARCHAR(32) NOT NULL,
    claim_status          VARCHAR(24) NOT NULL,
    denial_reason_code    VARCHAR(64),
    claim_amount          NUMERIC(14, 2),
    claims_paid           NUMERIC(14, 2),
    premiums_earned       NUMERIC(14, 2),
    operating_expenses    NUMERIC(14, 2),
    submission_dt         DATE NOT NULL,
    decision_dt           DATE,
    payment_dt            DATE,
    settlement_days       INTEGER,
    icd_category          VARCHAR(32),
    fnol_dt               TIMESTAMP,
    fraud_flag            BOOLEAN DEFAULT FALSE,
    fraud_probability     NUMERIC(8, 5),
    denied_flag           BOOLEAN GENERATED ALWAYS AS (
        CASE WHEN lower(claim_status) = 'denied' THEN TRUE ELSE FALSE END
    ) STORED
);

CREATE TABLE IF NOT EXISTS fact_payments (
    payment_sk        BIGSERIAL PRIMARY KEY,
    claim_id            VARCHAR(64) REFERENCES fact_claims(claim_id),
    payer_type          VARCHAR(32),
    payment_amount      NUMERIC(14, 2),
    payment_dt          DATE,
    payment_lag_days    INTEGER,
    payment_type        VARCHAR(24),
    reversal_flag       BOOLEAN DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_fact_claims_policy ON fact_claims(policy_sk);
CREATE INDEX IF NOT EXISTS idx_fact_claims_provider ON fact_claims(provider_sk);
CREATE INDEX IF NOT EXISTS idx_fact_claims_payer ON fact_claims(payer_type);
CREATE INDEX IF NOT EXISTS idx_fact_claims_type ON fact_claims(claim_type);
CREATE INDEX IF NOT EXISTS idx_fact_payments_claim ON fact_payments(claim_id);
