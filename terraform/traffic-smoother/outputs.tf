output "traffic_topics" {
  description = "Traffic Kafka topics and their Flink tables."
  value       = ["traffic_speed_observations", "traffic_segment_state"]
}
output "target_cluster" {
  description = "The existing cluster used by this traffic pipeline."
  value       = data.terraform_remote_state.core.outputs.confluent_kafka_cluster_display_name
}
