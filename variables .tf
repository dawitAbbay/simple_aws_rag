variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "simple-rag-demo"
}

variable "environment" {
  description = "Environment (dev/prod)"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS Region"
  type        = string
  default     = "us-east-1"
}
