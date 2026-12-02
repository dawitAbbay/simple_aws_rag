
output "website_url" {
  description = "URL of the static website"
  value       = "http://${aws_s3_bucket_website_configuration.website.website_endpoint}"
}

output "api_endpoint" {
  description = "API Gateway endpoint URL"
  value       = "${aws_api_gateway_stage.rag_api.invoke_url}/chat"
}

output "documents_bucket" {
  description = "S3 bucket for documents"
  value       = aws_s3_bucket.documents.id
}

output "vectors_table" {
  description = "DynamoDB table for vectors"
  value       = aws_dynamodb_table.vectors.name
}
data "aws_region" "current" {}


output "base_url" {
  value = "https://${aws_api_gateway_rest_api.rag_api.id}.execute-api.${data.aws_region.current.name}.amazonaws.com/${aws_api_gateway_stage.rag_api.stage_name}"
}

output "chat_url" {
  value = chomp(join("", ["https://${aws_api_gateway_rest_api.rag_api.id}.execute-api.", data.aws_region.current.name, ".amazonaws.com/", aws_api_gateway_stage.rag_api.stage_name, "/chat"]))
}

output "upload_url" {
  value = chomp(join("", ["https://${aws_api_gateway_rest_api.rag_api.id}.execute-api.", data.aws_region.current.name, ".amazonaws.com/", aws_api_gateway_stage.rag_api.stage_name, "/upload"]))
}
