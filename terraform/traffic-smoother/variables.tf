variable "confluent_cloud_api_key" {
  type      = string
  sensitive = true
}
variable "confluent_cloud_api_secret" {
  type      = string
  sensitive = true
}
variable "core_state_path" {
  type        = string
  description = "Path to the existing Streamhouse core Terraform state."
  default     = "../../../quickstart-streamhouse/terraform/core/terraform.tfstate"
}
