
resource "aws_dynamodb_table" "vectors" {
  name         = "${var.project_name}-vectors-${var.environment}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "document_id"
  range_key    = "chunk_id"

  attribute {
    name = "document_id"
    type = "S"
  }

  attribute {
    name = "chunk_id"
    type = "S"
  }

  # Enable Point-in-time recovery
  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-vectors"
  }
}
