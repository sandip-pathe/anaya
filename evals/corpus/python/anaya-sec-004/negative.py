import boto3
import os

client = boto3.client("s3")
aws_key = os.environ["AWS_ACCESS_KEY_ID"]
