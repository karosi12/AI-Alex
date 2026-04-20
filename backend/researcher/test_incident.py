import boto3
import json
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv(override=True)

sqs = boto3.client("sqs", region_name="us-east-1")

QUEUE_URL = f"https://sqs.us-east-1.amazonaws.com/{os.getenv('AWS_ACCOUNT_ID')}/alex-incident-queue"
print(f"Using SQS Queue URL: {QUEUE_URL}")
test_message = {
    "incident_id": "test-123",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "service": "alex-researcher",
    "error_type": "TestError",
    "description": "This is a test incident",
    "severity": "medium",
    "resolver_email": "your-email@example.com",
}

print(f"Sending test incident message: {test_message['incident_id']}")

response = sqs.send_message(QueueUrl=QUEUE_URL, MessageBody=json.dumps(test_message))

message_id = response.get("MessageId")
md5 = response.get("MD5OfMessageBody")
print(f"Message sent successfully!")
print(f"  MessageId: {message_id}")
print(f"  MD5:      {md5}")
