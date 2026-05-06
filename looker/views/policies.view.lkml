view: policies {
  sql_table_name: public.dim_policy ;;

  dimension: policy_sk {
    primary_key: yes
    type: number
    sql: ${TABLE}.policy_sk ;;
  }

  dimension: policy_id {
    type: string
    sql: ${TABLE}.policy_id ;;
  }

  dimension: policy_type {
    type: string
    sql: ${TABLE}.policy_type ;;
  }

  dimension: lob {
    type: string
    sql: ${TABLE}.line_of_business ;;
    label: "Line of Business"
  }

  dimension: region {
    type: string
    sql: ${TABLE}.region ;;
  }

  dimension: state_code {
    type: string
    sql: ${TABLE}.state_code ;;
  }

  measure: annual_premium_roll {
    type: sum_distinct
    sql: ${TABLE}.premium_annual ;;
    value_format_name: usd
  }
}
