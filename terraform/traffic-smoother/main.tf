locals {
  core = data.terraform_remote_state.core.outputs
  properties = {
    "sql.current-catalog"  = local.core.confluent_environment_display_name
    "sql.current-database" = local.core.confluent_kafka_cluster_display_name
  }
}
resource "confluent_flink_statement" "source" {
  organization { id = data.confluent_organization.main.id }
  environment { id = local.core.confluent_environment_id }
  compute_pool { id = local.core.confluent_flink_compute_pool_id }
  principal { id = local.core.app_manager_service_account_id }
  rest_endpoint = data.confluent_flink_region.traffic.rest_endpoint
  credentials {
    key    = local.core.app_manager_flink_api_key
    secret = local.core.app_manager_flink_api_secret
  }
  statement_name = "traffic-smoother-create-observations"
  statement      = file("${path.module}/sql/01-source-traffic-speed.sql")
  properties     = local.properties
}
resource "confluent_flink_statement" "serving" {
  organization { id = data.confluent_organization.main.id }
  environment { id = local.core.confluent_environment_id }
  compute_pool { id = local.core.confluent_flink_compute_pool_id }
  principal { id = local.core.app_manager_service_account_id }
  rest_endpoint = data.confluent_flink_region.traffic.rest_endpoint
  credentials {
    key    = local.core.app_manager_flink_api_key
    secret = local.core.app_manager_flink_api_secret
  }
  statement_name = "traffic-smoother-create-segment-state"
  statement      = file("${path.module}/sql/02-serving-traffic-state.sql")
  properties     = local.properties
}
resource "confluent_flink_statement" "feed" {
  organization { id = data.confluent_organization.main.id }
  environment { id = local.core.confluent_environment_id }
  compute_pool { id = local.core.confluent_flink_compute_pool_id }
  principal { id = local.core.app_manager_service_account_id }
  rest_endpoint = data.confluent_flink_region.traffic.rest_endpoint
  credentials {
    key    = local.core.app_manager_flink_api_key
    secret = local.core.app_manager_flink_api_secret
  }
  statement_name = "traffic-smoother-feed-segment-state-v2"
  statement      = file("${path.module}/sql/03-feed-traffic-state.sql")
  properties     = local.properties
  depends_on = [
    confluent_flink_statement.source,
    confluent_flink_statement.serving,
  ]
}
