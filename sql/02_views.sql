-- Analytics views (PostgreSQL)

CREATE OR REPLACE VIEW vw_denial_rate_by_provider AS
SELECT
    dp.provider_npi,
    dp.provider_name,
    COUNT(*) FILTER (WHERE fc.denied_flag) AS denied_claims,
    COUNT(*) AS total_claims,
    ROUND(COUNT(*) FILTER (WHERE fc.denied_flag)::numeric / NULLIF(COUNT(*), 0), 6) AS denial_rate
FROM fact_claims fc
JOIN dim_provider dp ON fc.provider_sk = dp.provider_sk
GROUP BY dp.provider_npi, dp.provider_name;

CREATE OR REPLACE VIEW vw_loss_ratio_by_state AS
SELECT
    dpol.state_code,
    ROUND(SUM(fc.claims_paid)::numeric / NULLIF(SUM(fc.premiums_earned), 0), 6) AS loss_ratio
FROM fact_claims fc
JOIN dim_policy dpol ON fc.policy_sk = dpol.policy_sk
GROUP BY dpol.state_code;

CREATE OR REPLACE VIEW vw_claims_frequency_by_line AS
SELECT
    dpol.line_of_business,
    COUNT(fc.claim_id)::numeric / NULLIF(COUNT(DISTINCT dpol.policy_id), 0) AS claims_frequency
FROM fact_claims fc
JOIN dim_policy dpol ON fc.policy_sk = dpol.policy_sk
GROUP BY dpol.line_of_business;

CREATE OR REPLACE VIEW vw_fraud_flags AS
SELECT
    fc.claim_id,
    fc.claim_amount,
    fc.fraud_probability,
    fc.claim_status,
    dp.provider_npi
FROM fact_claims fc
LEFT JOIN dim_provider dp ON fc.provider_sk = dp.provider_sk
WHERE COALESCE(fc.fraud_probability, 0) > 0.6 OR fc.fraud_flag;

CREATE OR REPLACE VIEW vw_payer_mix AS
SELECT
    payer_type,
    COUNT(*) AS claim_volume,
    AVG(claims_paid) AS avg_claims_paid,
    AVG(fc.settlement_days) AS avg_settlement_days
FROM fact_claims fc
GROUP BY payer_type;
