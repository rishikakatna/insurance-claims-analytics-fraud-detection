-- Payer cadence snapshot using adjudication timestamps on fact_claims.

SELECT payer_type,
       COUNT(*)                                                  AS claims,
       ROUND(AVG(claims_paid), 2)                                AS avg_paid,
       ROUND(AVG(EXTRACT(EPOCH FROM (payment_dt - submission_dt)) / 86400.0), 1)
                                                                 AS reimbursement_lag_days
FROM fact_claims
WHERE payment_dt IS NOT NULL
GROUP BY payer_type;
