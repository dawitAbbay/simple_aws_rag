\# AWS Serverless RAG Application



\## Project Overview



A serverless Retrieval-Augmented Generation (RAG) application designed to support document uploads and AI-powered question answering using AWS cloud services.



The project combines Infrastructure as Code, serverless computing, cloud storage, database services, and generative AI.



\## AWS Services and Technologies



\- Amazon Bedrock - Generative AI

\- AWS Lambda - Serverless backend processing

\- Amazon API Gateway - REST API integration

\- Amazon S3 - Document storage

\- Amazon DynamoDB - Vector data storage

\- AWS IAM - Roles and permissions

\- Amazon CloudWatch - Logging

\- Terraform - Infrastructure as Code

\- Python 3.11 - Backend development

\- HTML, CSS and JavaScript - Web interface

\- Git and GitHub - Version control



\## Architecture



The application is designed around the following workflow:



1\. Users upload documents through the web interface.

2\. API Gateway routes requests to AWS Lambda.

3\. Amazon S3 stores uploaded documents.

4\. DynamoDB stores vector data.

5\. Amazon Bedrock supports AI-powered responses.

6\. Results are returned to the web interface.



\## Project Objectives



\- Build a serverless cloud architecture.

\- Explore Retrieval-Augmented Generation.

\- Automate infrastructure provisioning using Terraform.

\- Integrate AWS AI and serverless services.

\- Apply cloud security and access management practices.



\## Deployment Preparation



Prerequisites:



\- AWS account

\- AWS CLI

\- Terraform

\- Appropriate IAM permissions

\- Amazon Bedrock model access



Review the infrastructure configuration before deployment.



Terraform commands:



&#x20;   terraform init

&#x20;   terraform validate

&#x20;   terraform plan



Review the deployment plan, permissions and potential AWS costs before running terraform apply.



Configure the frontend with your own API Gateway endpoint after deployment.



\## Security



Terraform state files, local backups and generated deployment packages are excluded from version control.



AWS credentials must never be committed to GitHub.



\## Project Status



Cloud engineering and generative AI portfolio project.



Deployment and end-to-end functionality require validation.



\## Author



Dawit Cherenet



Cloud Engineering | AWS | Infrastructure as Code | Generative AI

