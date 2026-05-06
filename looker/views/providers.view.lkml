view: providers {
  sql_table_name: public.dim_provider ;;

  dimension: provider_sk {
    primary_key: yes
    type: number
    sql: ${TABLE}.provider_sk ;;
  }

  dimension: provider_npi {
    type: string
    sql: ${TABLE}.provider_npi ;;
  }

  dimension: specialty {
    type: string
    sql: ${TABLE}.specialty ;;
  }

  dimension: state_code {
    type: string
    map_layer_name: us_states
    sql: ${TABLE}.state_code ;;
  }
}
