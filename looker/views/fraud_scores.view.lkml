view: fraud_scores {
  sql_table_name: public.fact_claims ;;

  dimension: claim_id {
    primary_key: yes
    type: string
    sql: ${TABLE}.claim_id ;;
  }

  dimension: flagged {
    type: yesno
    sql: ${TABLE}.fraud_flag ;;
  }

  measure: avg_score {
    type: average
    sql: ${TABLE}.fraud_probability ;;
    value_format_name: decimal_3
  }
}
