view: claims {
  sql_table_name: public.fact_claims ;;

  dimension: claim_id {
    primary_key: yes
    type: string
    sql: ${TABLE}.claim_id ;;
  }

  dimension: payer_type {
    type: string
    sql: ${TABLE}.payer_type ;;
  }

  dimension: claim_type {
    type: string
    sql: ${TABLE}.claim_type ;;
  }

  dimension: claim_status {
    type: string
    sql: ${TABLE}.claim_status ;;
  }

  dimension_group: submission {
    type: time
    timeframes: [raw, date, week, month, quarter]
    datatype: date
    sql: ${TABLE}.submission_dt ;;
  }

  dimension: is_denied {
    type: yesno
    sql: lower(${TABLE}.claim_status) = 'denied' ;;
  }

  dimension: is_review_flag {
    type: yesno
    sql: ${TABLE}.fraud_flag ;;
  }

  dimension: fraud_probability_bucket {
    type: string
    sql: CASE WHEN ${TABLE}.fraud_probability >= 0.8 THEN '>=0.80' WHEN ${TABLE}.fraud_probability >= 0.6 THEN '0.60-0.79' ELSE '<0.60' END ;;
  }

  measure: total_claims {
    type: count
    drill_fields: [claim_id, payer_type, claim_status]
    filters: []
  }

  measure: avg_settlement_days {
    type: average
    sql: ${TABLE}.settlement_days ;;
    value_format_name: decimal_1
  }

  measure: denial_rate {
    type: number
    sql:
      SUM(CASE WHEN lower(${TABLE}.claim_status) = 'denied' THEN 1 ELSE 0 END) * 1.0
      / NULLIF(COUNT(*), 0) ;;
    value_format_name: percent_2
  }

  measure: total_claim_amount {
    type: sum
    sql: ${TABLE}.claim_amount ;;
    value_format_name: usd
  }

  measure: premiums_earned {
    type: sum
    sql: ${TABLE}.premiums_earned ;;
    value_format_name: usd
  }

  measure: claims_paid_total {
    type: sum
    sql: ${TABLE}.claims_paid ;;
    value_format_name: usd
  }

  measure: loss_ratio {
    type: number
    sql: SUM(${TABLE}.claims_paid) / NULLIF(SUM(${TABLE}.premiums_earned), 0) ;;
    value_format_name: percent_2
  }

  measure: expense_ratio_proxy {
    type: number
    sql: SUM(${TABLE}.operating_expenses) / NULLIF(SUM(${TABLE}.premiums_earned), 0) ;;
    value_format_name: percent_2
  }

  measure: combined_ratio_proxy {
    type: number
    sql:
      SUM(${TABLE}.claims_paid) / NULLIF(SUM(${TABLE}.premiums_earned), 0)
      + SUM(${TABLE}.operating_expenses) / NULLIF(SUM(${TABLE}.premiums_earned), 0) ;;
    value_format_name: percent_2
  }

  measure: fraud_review_exposure {
    type: sum
    sql: CASE WHEN ${TABLE}.fraud_flag THEN ${TABLE}.claim_amount ELSE NULL END ;;
    value_format_name: usd
  }

  measure: avg_fraud_score {
    type: average
    sql: ${TABLE}.fraud_probability ;;
    value_format_name: decimal_3
  }
}
