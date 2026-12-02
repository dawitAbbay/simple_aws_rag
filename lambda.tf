data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/lambda_function.zip"

  source {
    content  = file("${path.module}/lambda_function.py")
    filename = "lambda_function.py"
  }
}


# Lambda function for RAG processing
resource "aws_lambda_function" "rag_processor" {
  filename         = data.archive_file.lambda_zip.output_path         # ← CHANGED
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256 # ← ADDED
  function_name    = "${var.project_name}-rag-processor-${var.environment}"
  role             = aws_iam_role.lambda_role.arn
  handler          = "lambda_function.handler"
  runtime          = "python3.11"
  timeout          = 30
  memory_size      = 512

  environment {
    variables = {
      DOCUMENTS_BUCKET = aws_s3_bucket.documents.id
      VECTORS_TABLE    = aws_dynamodb_table.vectors.name
      REGION           = var.aws_region
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_policy,
    aws_iam_role_policy_attachment.lambda_basic,
    data.archive_file.lambda_zip
  ]
}

# Lambda permission for API Gateway
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.rag_processor.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.rag_api.execution_arn}/*/*"
}
