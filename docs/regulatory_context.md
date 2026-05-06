# Regulatory & Compliance Framing

This document highlights how an insurer-facing deployment would govern the same analytics assets delivered in this portfolio build.

## NAIC & state reporting

- **Annual Statement (Stat)**: States require licensed carriers to file standardized exhibits covering balance sheet strength, loss reserves, and underwriting results. The `actuarial_mart` mirrors concepts used in Schedule P / loss ratio exhibits, though it is not a statutory filing.
- **Quarterly / interim filings**: Rapid-cycle views such as `vw_loss_ratio_by_state` support internal controls that precede official NAIC submissions.
- **Market conduct & rate filings**: Disaggregated denial and fraud signals would feed market conduct exams when linked to policyholder harm narratives; this repo keeps data synthetic for privacy.

## HIPAA & PHI handling

- Real claims analytics must respect **minimum necessary** access, role-based controls, and audit trails when PHI is present.
- This reference implementation uses **synthetic claimants** and hashed-style IDs; in production, de-identification (Safe Harbor / expert determination) precedes broad analyst access.

## AML / fraud detection alignment

- Referrals from fraud models may intersect **Bank Secrecy Act** programs when premium finance or structured settlements suggest money laundering typologies.
- Document model governance: SHAP review, override logs, and SIU escalation paths.

## Sarbanes-Oxley adjacent controls

- Public carriers must ensure **ITGCs** over data pipelines feeding financial statements. Medallion checkpoints, schema tests, and reconciliations between operational loss triangles vs. general ledger become key controls.
- Model risk management (MRM) overlays align with COSO frameworks when outputs influence reserves or fraud provisions.
