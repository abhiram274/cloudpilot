output "vpc_id" {
  description = "ID of the CloudPilot VPC"
  value       = aws_vpc.main.id
}

output "instance_id" {
  description = "EC2 instance ID"
  value       = aws_instance.app_server.id
}

output "public_ip" {
  description = "Elastic IP assigned to the CloudPilot EC2 instance"
  value       = aws_eip.app_server.public_ip
}

output "app_url" {
  description = "URL for the CloudPilot API"
  value       = "http://${aws_eip.app_server.public_ip}:8000"
}

output "grafana_url" {
  description = "URL for the Grafana dashboard"
  value       = "http://${aws_eip.app_server.public_ip}:3000"
}

output "prometheus_url" {
  description = "URL for Prometheus"
  value       = "http://${aws_eip.app_server.public_ip}:9090"
}

output "ssh_command" {
  description = "SSH command to connect to the EC2 instance"
  value       = "ssh -i ${var.ssh_private_key_path} ubuntu@${aws_eip.app_server.public_ip}"
}
