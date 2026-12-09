output "bucket_name" {
  value = aws_s3_bucket.pdfs.bucket
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "region" {
  value = var.region
}

output "instance_id" {
  value = aws_instance.node.id
}

output "app_url" {
  value = "http://${aws_instance.node.public_ip}:8080"
}

output "connect_command" {
  value = "aws ssm start-session --target ${aws_instance.node.id}"
}