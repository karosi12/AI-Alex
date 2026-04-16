# SQS Incident Notification Flow

## Overview

This guide explains how to set up an SQS-based incident notification system where:
1. The Researcher service sends error messages to an SQS queue
2. A Lambda function picks up the message and sends an email notification to the incident resolver

---

## Architecture

```
Researcher Service → SQS Queue → Lambda Function → SES (Email) → Incident Resolver
```

---

## Step 1: Create SQS Queue

Create an SQS queue for incident notifications:

```bash
aws sqs create-queue \
  --queue-name alex-incident-queue \
  --region us-east-1
```

Or via Terraform in `alex/backend/researcher/terraform/`:

```hcl
resource "aws_sqs_queue" "incident_queue" {
  name = "alex-incident-queue"
}
```

---

## Step 2: Send Error to SQS

Add this code to your Researcher service to send incident notifications:

```python
import boto3
import json
from datetime import datetime

sqs_client = boto3.client('sqs', region_name='us-east-1')
QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/alex-incident-queue"

def send_incident_notification(error_type: str, error_message: str, incident_id: str):
    """Send incident notification to SQS queue."""
    
    incident_payload = {
        "incident_id": incident_id,
        "timestamp": datetime.utcnow().isoformat(),
        "service": "alex-researcher",
        "error_type": error_type,
        "description": error_message,
        "severity": "high",
        "resolver_email": "user@example.com"  # Configure per incident
    }
    
    sqs_client.send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps(incident_payload)
    )
```

### Example Usage in Researcher Service

```python
# In your exception handler
@app.exception_handler(Exception)
async def handle_exception(request, exc):
    incident_id = str(uuid.uuid4())
    
    send_incident_notification(
        error_type=type(exc).__name__,
        error_message=str(exc),
        incident_id=incident_id
    )
    
    return JSONResponse(
        status_code=500,
        content={"incident_id": incident_id, "message": "Incident reported"}
    )
```

---

## Step 3: Create Lambda Function

Create a Lambda function that processes SQS messages and sends emails via SES.

### Lambda Function Code (`lambda_handler.py`)

```python
import os
import json
import boto3
from datetime import datetime

ses_client = boto3.client('ses', region_name='us-east-1')
sqs_client = boto3.client('sqs', region_name='us-east-1')

QUEUE_URL = os.environ.get('INCIDENT_QUEUE_URL')
FROM_EMAIL = os.environ.get('FROM_EMAIL', 'alerts@example.com')

def lambda_handler(event, context):
    """Process incident messages from SQS and send email notifications."""
    
    for record in event['Records']:
        message = json.loads(record['body'])
        
        send_incident_email(message)
        
        # Delete message after processing
        sqs_client.delete_message(
            QueueUrl=QUEUE_URL,
            ReceiptHandle=record['receiptHandle']
        )
    
    return {"statusCode": 200, "body": "Processed"}

def send_incident_email(incident):
    """Send email notification about the incident."""
    
    subject = f"[{incident['severity'].upper()}] Incident: {incident['error_type']} - {incident['incident_id']}"
    
    body = f"""
Incident Report
================

Incident ID: {incident['incident_id']}
Timestamp: {incident['timestamp']}
Service: {incident['service']}
Error Type: {incident['error_type']}
Severity: {incident['severity']}

Description:
{incident['description']}

Please investigate and resolve this issue.
"""
    
    ses_client.send_email(
        Source=FROM_EMAIL,
        Destination={'ToAddresses': [incident['resolver_email']]},
        Message={
            'Subject': {'Data': subject},
            'Body': {'Text': {'Data': body}}
        }
    )
```

---

## Step 4: Configure SQS Trigger

Add SQS trigger to Lambda via console or Terraform:

```hcl
resource "aws_lambda_event_source_mapping" "incident_sqs" {
  event_source_arn = aws_sqs_queue.incident_queue.arn
  function_name    = aws_lambda.incident_notifier.function_name
  batch_size       = 1
}
```

---

## Step 5: Configure SES

1. Verify your email address in SES console
2. Or configure a domain for sending

```hcl
resource "aws_ses_email_identity" "sender" {
  email = "alerts@example.com"
}
```

---

## Required Environment Variables

| Variable | Description |
|----------|-------------|
| `INCIDENT_QUEUE_URL` | SQS queue URL |
| `FROM_EMAIL` | Verified SES sender email |

---

## Testing

### Test SQS Message

```python
import boto3
import json

sqs = boto3.client('sqs', region_name='us-east-1')

test_message = {
    "incident_id": "test-123",
    "timestamp": datetime.utcnow().isoformat(),
    "service": "alex-researcher",
    "error_type": "TestError",
    "description": "This is a test incident",
    "severity": "medium",
    "resolver_email": "your-email@example.com"
}

sqs.send_message(
    QueueUrl="https://sqs.us-east-1.amazonaws.com/123456789012/alex-incident-queue",
    MessageBody=json.dumps(test_message)
)
```

---

## Summary

1. **SQS Queue**: Stores incident messages
2. **Researcher Service**: Sends error details to SQS on failures
3. **Lambda Function**: Triggered by SQS, sends email via SES
4. **SES**: Delivers email notification to incident resolver