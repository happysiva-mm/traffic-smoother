provider "confluent" {
  cloud_api_key    = var.confluent_cloud_api_key
  cloud_api_secret = var.confluent_cloud_api_secret
}
data "terraform_remote_state" "core" {
  backend = "local"
  config = {
    path = var.core_state_path
  }
}
data "confluent_organization" "main" {}
data "confluent_flink_region" "traffic" {
  cloud  = upper(data.terraform_remote_state.core.outputs.cloud_provider)
  region = data.terraform_remote_state.core.outputs.cloud_region
}
