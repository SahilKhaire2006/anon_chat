output "cloudfront_url" {
  description = "Public HTTPS URL via CloudFront CDN (if enabled)"
  value       = var.enable_cloudfront ? "https://${aws_cloudfront_distribution.cdn[0].domain_name}" : null
}

output "cloudfront_distribution_id" {
  description = "CloudFront Distribution ID (if enabled)"
  value       = var.enable_cloudfront ? aws_cloudfront_distribution.cdn[0].id : null
}

output "s3_bucket_name" {
  description = "S3 Bucket Name for frontend assets"
  value       = aws_s3_bucket.frontend.id
}

output "s3_website_url" {
  description = "Direct S3 static website URL"
  value       = "http://${aws_s3_bucket_website_configuration.frontend.website_endpoint}"
}

output "ec2_public_ip" {
  description = "Static Elastic IP attached to EC2 instance"
  value       = aws_eip.backend_eip.public_ip
}

output "ec2_ssh_key_path" {
  description = "Path to generated SSH private key (.pem)"
  value       = local_file.private_key_pem.filename
}

output "jenkins_url" {
  description = "Jenkins UI and GitHub Webhook base URL on EC2"
  value       = "http://${aws_eip.backend_eip.public_ip}:8080"
}
