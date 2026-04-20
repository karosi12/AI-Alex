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