import csv
import json
import os
import boto3

TARGET_BUCKET = "ganesh-aws-mini-project-target"


def lambda_handler(event, context):

    event_params = event["Records"][0]

    bucket = event_params["s3"]["bucket"]["name"]
    key = event_params["s3"]["object"]["key"]

    print("triggered by", bucket, key)

    s3 = boto3.client('s3')

    data = s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode('utf-8').splitlines()

    lines = csv.reader(data)
    headers = next(lines)
    print('headers: %s' % (headers))

    # Column layout: user(0), name(1), salary(2), location(3), date(4), attendance(5)
    totals = {}
    for row in lines:
        if not row:
            continue
        country = row[3]
        totals[country] = totals.get(country, 0) + int(row[2])

    print('salary totals by country:', totals)

    # Stateless: this file's aggregate only — no running total across invocations.
    file_content = "country,total_salary\n"
    file_content += "\n".join(f"{country},{total}" for country, total in totals.items())

    base = os.path.splitext(os.path.basename(key))[0]
    output_key = f"agg/{base}-agg.csv"

    s3.put_object(Body=file_content, Bucket=TARGET_BUCKET, Key=output_key)

    print(f"wrote aggregate to s3://{TARGET_BUCKET}/{output_key}")

    return {
        'statusCode': 200,
        'body': json.dumps({'target': TARGET_BUCKET, 'key': output_key, 'totals': totals})
    }
