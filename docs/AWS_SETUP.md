# Lantern 2.0 — AWS Cloud Setup & Integration Matrix

Lantern 2.0 is designed for **full local determinism** when offline/unconfigured and **real AWS integration** when credentials and resource identifiers are provided via environment variables or IAM roles.

## Service Implementation Status

| AWS Service | Implementation Location | Behavior When Configured | Behavior When Unconfigured |
| :--- | :--- | :--- | :--- |
| **Amazon DynamoDB** | `backend/app/integrations/aws_adapter.py` | Calls `boto3` `Table.put_item` on every optimization decision | Uses in-memory session state (`LOCAL_FALLBACK`) |
| **Amazon Bedrock** | `backend/app/integrations/aws_adapter.py` | Calls `bedrock-runtime.converse` with strict ETA fact-grounding check | Uses deterministic Python template generator (`LOCAL_FALLBACK`) |
| **Amazon Location Service** | `backend/app/integrations/aws_adapter.py` | Reads configured map/calculator env settings | Explicitly displays simulated Meridian Metro map (`LOCAL_FALLBACK`) |
| **Amazon SNS** | `backend/app/integrations/aws_adapter.py` | Calls `sns.publish` when `publish_via_sns=true` | Marks notifications `LOCAL_PREVIEW_NOT_SENT` |
| **AWS Lambda & EventBridge** | `infrastructure/template.yaml`, `infrastructure/lambda_handler.py` | SAM template provisions Lambda + DynamoDB + SNS + optional EventBridge rule | Run FastAPI + Uvicorn locally |

## Enabling AWS Services

1. Copy `.env.example` to `backend/.env`.
2. Deploy the SAM infrastructure from `infrastructure/template.yaml`:
   ```bash
   sam build --template-file infrastructure/template.yaml
   sam deploy --guided
   ```
3. Configure IAM credentials via `aws configure` or an IAM role (never commit keys).
4. Set environment variables in `backend/.env`:
   - `LANTERN_ENABLE_AWS=true`
   - `AWS_REGION=us-east-1`
   - `LANTERN_DYNAMODB_TABLE=<your-table-name>`
   - `LANTERN_ENABLE_BEDROCK=true` (requires Bedrock model access enabled in your AWS account)
   - `LANTERN_BEDROCK_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0`
   - `LANTERN_SNS_TOPIC_ARN=<your-sns-topic-arn>`

## Verification

Inspect `/api/health` or the **System Configuration** page in the UI. Each service dynamically reports `CONNECTED` or `LOCAL_FALLBACK` based on live `boto3` credential and environment checks.
