output "url" {
  value = "http://${aws_instance.app.public_ip}:8000/docs"
}

output "api_key" {
  value     = random_password.api_key.result
  sensitive = true
}

output "instance_id" {
  value = aws_instance.app.id
}
