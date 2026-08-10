import csv
import json
import os
import boto3
from botocore.exceptions import ClientError

TARGET_BUCKET = "ganesh-aws-mini-project-target"
RUNNING_KEY = "agg/running-totals.csv"


def load_running_totals(s3, bucket, key):
    """Read the existing running totals object; return {} if it doesn't exist yet."""
    try:
        body = s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode('utf-8')
    except s3.exceptions.NoSuchKey:
        return {}  # first ever run — no state yet
    except ClientError as e:
        # Only "object not found" means empty state. Do NOT swallow AccessDenied here —
        # that would silently reset the running total on every read. With s3:ListBucket
        # granted, a missing key correctly returns NoSuchKey/404.
        if e.response['Error']['Code'] in ('NoSuchKey', '404'):
            return {}
        raise

    totals = {}
    for line in body.splitlines()[1:]:  # skip the "country,total_salary" header
        if not line.strip():
            continue
        country, total = line.rsplit(',', 1)
        totals[country] = int(total)
    return totals


def to_csv(totals):
    content = "country,total_salary\n"
    content += "\n".join(f"{country},{total}" for country, total in totals.items())
    return content


def lambda_handler(event, context):

    event_params = event["Records"][0]

    bucket = event_params["s3"]["bucket"]["name"]
    key = event_params["s3"]["object"]["key"]

    print("triggered by", bucket, key)

    s3 = boto3.client('s3')

    # --- 1. Read this file and compute its per-country totals ---
    data = s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode('utf-8').splitlines()
    lines = csv.reader(data)
    headers = next(lines)
    print('headers: %s' % (headers))

    # Column layout: user(0), name(1), salary(2), location(3), date(4), attendance(5)
    file_totals = {}
    for row in lines:
        if not row:
            continue
        country = row[3]
        file_totals[country] = file_totals.get(country, 0) + int(row[2])

    print('this file totals:', file_totals)

    # --- 2. Read existing running totals and add this file into them ---
    running = load_running_totals(s3, TARGET_BUCKET, RUNNING_KEY)
    for country, amount in file_totals.items():
        running[country] = running.get(country, 0) + amount

    print('new running totals:', running)

    # --- 3. Write the updated running totals back ---
    s3.put_object(Body=to_csv(running), Bucket=TARGET_BUCKET, Key=RUNNING_KEY)

    # Also keep a per-file snapshot for traceability.
    base = os.path.splitext(os.path.basename(key))[0]
    snapshot_key = f"agg/{base}-agg.csv"
    s3.put_object(Body=to_csv(file_totals), Bucket=TARGET_BUCKET, Key=snapshot_key)

    print(f"updated s3://{TARGET_BUCKET}/{RUNNING_KEY}")

    return {
        'statusCode': 200,
        'body': json.dumps({
            'file_totals': file_totals,
            'running_totals': running,
            'running_key': RUNNING_KEY,
        })
    }
