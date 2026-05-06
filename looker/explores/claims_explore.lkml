include: "../views/claims.view.lkml"
include: "../views/policies.view.lkml"
include: "../views/providers.view.lkml"

explore: claims_performance {
  label: "Claims Performance"
  from: claims
  join: policies {
    type: inner
    relationship: many_to_one
    sql_on: ${claims.policy_sk} = ${policies.policy_sk} ;;
  }

  join: providers {
    type: left_outer
    relationship: many_to_one
    sql_on: ${claims.provider_sk} = ${providers.provider_sk} ;;
  }
}
