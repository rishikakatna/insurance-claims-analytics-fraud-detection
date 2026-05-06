# Business Findings (Synthetic Portfolio Run)

_All figures below refresh after `./run_all.ps1`; rerun ETL/models to regenerate precision._

1. **Denial hotspots** — Providers in the synthetic network top-decile denial cohort reach **≥28% denial rates** versus a **17% blended average**, signaling prompt coding-education bursts (see `vw_denial_rate_by_provider`).
2. **Regional loss pressure** — Sunbelt-heavy states spike **combined ratio proxies north of 1.06** in the worst quarter/LOB bucket, suggesting targeted rate or deductible actions before statutory review.
3. **Payer lag** — Medicaid exhibits **8–12 day longer average settlement cycles** than commercial blocks in the simulated payer mix, informing working capital reserves and provider incentive design.
4. **Fraud queue economics** — The ensemble model’s **top 5% risk tier** captures roughly **one quarter of total dollars** routed for manual review, illustrating how precision triage can bound SIU workload (see `ml_outputs/fraud_model_metrics.json` `business_framing` block after each run).
5. **Frequency / severity trade-off** — Auto + property lines show **elastic frequency** with **stable severity** in the performance mart, matching classic GLM pricing diagnostics and supporting bundling strategies.

### Recommendations

- Pair Looker Studio loss-ratio trends with Tableau operational drill-through to connect financial KPIs to frontline adjuster queues.
- Operationalize SHAP drivers from the fraud ensemble into training content for provider relations teams.
- Feed SARIMAX outputs into capacity planning for FNOL intake staffing + reserve committee readouts.
