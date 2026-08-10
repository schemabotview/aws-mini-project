# AWS Mini Project — Event-Driven Employee Salary Aggregation

An event-driven data pipeline on AWS. Employee CSV files land in a source S3 bucket
(hourly). Each new file automatically triggers a Lambda that reads the CSV, sums salary
per country, and writes the aggregate to a **separate** target bucket. CloudWatch captures
all logs and metrics.

> Original design: *AWS Data Pipeline Implementation — by Om Sharma, ITC.*

## Architecture

```
CSV file ──▶ [ Source S3 bucket ] ──(s3:ObjectCreated event)──▶ [ Lambda ] ──▶ [ Target S3 bucket ]
                                                                     │
                                                                     └──▶ CloudWatch Logs
             ( Lambda execution role (IAM) grants read-source, write-target, put-logs )
```

**Flow:** `S3 → event trigger → IAM role → Lambda → S3 (agg)`, with CloudWatch watching from the side.

### What each piece does

| Component | Role |
|---|---|
| **Source S3 bucket** | Landing zone. CSVs arrive here every hour. The bucket announces new objects — nothing polls it. |
| **S3 event notification** | Configured on `s3:ObjectCreated:*`. The moment a file lands, S3 pushes an event and the pipeline starts. This is what makes it event-driven, not scheduled. |
| **IAM role** | The Lambda execution role. Least-privilege: read on the source bucket ARN, write on the target bucket ARN, and `logs:PutLogEvents` for CloudWatch. Not `s3:*`. |
| **Lambda** | The compute. Reads the CSV from the event's bucket/key, groups salary by country, writes the result out. No servers; billed per invocation + duration. |
| **CloudWatch** | Logs and metrics — every print/exception, plus invocations, duration, errors, throttles. |
| **Target S3 bucket (agg)** | Where the country-wise aggregate is dumped. **Kept separate from the source** — writing back into the source would re-trigger Lambda and loop forever. |

## Resources created

| Resource | Name |
|---|---|
| Source S3 bucket | `ganesh-aws-mini-project-bucket` |
| Target S3 bucket | `ganesh-aws-mini-project-target` |
| Lambda function | `ganesh-aws-mini-project-lambda` |

## Data schema

`employee1.csv` columns (0-indexed for the Lambda):

```
user, name, salary, location, date, attendance
  0     1      2        3       4        5
```

Aggregation keys on `[2]` = salary and `[3]` = location.

**Expected output for the sample file:** `India = 260000, US = 40000`.

## Files in this project

| File | Purpose |
|---|---|
| `AWS Mini Project.pdf` | The original design brief and architecture. |
| `employee1.csv` | Sample input (comma-separated, hyphen dates). |
| `employee1.txt` | Same data, slash-formatted dates. |
| `1lambda_function.py` | Proving step — reads and prints the CSV only. |
| `2lambda_function.py` | Real function — aggregates India vs US and writes the result. |
| `aggregated.txt` | Expected aggregate output. |

## Implementation

1. **Created source bucket** — `ganesh-aws-mini-project-bucket` (landing zone for CSVs).
2. **Created target bucket** — `ganesh-aws-mini-project-target` (aggregate output; kept separate to avoid a re-trigger loop).
3. **Created Lambda function** — `ganesh-aws-mini-project-lambda` (Python 3.12, code from `2lambda_function.py`).
4. **Create the IAM execution role** — least-privilege:
   - `s3:GetObject` on `arn:aws:s3:::ganesh-aws-mini-project-bucket/*`
   - `s3:PutObject` on `arn:aws:s3:::ganesh-aws-mini-project-target/*`
   - `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents` (or attach `AWSLambdaBasicExecutionRole`)
5. **Wire the S3 trigger** — on the Lambda, add an **S3** trigger:
   - Bucket = `ganesh-aws-mini-project-bucket`
   - Event type = **All object create events** (`s3:ObjectCreated:*`), optional suffix `.csv`
6. **Test** — upload `employee1.csv` to the source bucket, then:
   - **CloudWatch → Log groups → `/aws/lambda/ganesh-aws-mini-project-lambda`** — confirm printed totals
   - Check `ganesh-aws-mini-project-target` for the output object (expected `India = 260000, US = 40000`)

## Known issues in `2lambda_function.py` (fix before relying on it)

1. **The write is gated on `key == 'employee3.csv'`** (line 43). Uploading `employee1.csv`
   prints totals but writes **nothing**. Change/remove that condition, and set
   `Bucket='ganesh-aws-mini-project-target'` instead of the source `bucket` (writing to source re-triggers the loop).
2. **Country split is `India` vs everything-else** (`else → us`). Fine for this two-country
   sample, but any third country silently counts as US. Prefer a per-country dictionary.

## Scaling notes

- If you rewrite the aggregation with **pandas**, it is **not** in the default Lambda runtime —
  ship it as a Lambda layer or a container image.
- Large files hit Lambda's **15-minute timeout / 10 GB memory** ceiling. At that point move the
  aggregation to **Glue or EMR** and keep Lambda only as the trigger.

## Production checklist

Three things decide whether this survives production:
1. **Separate source and target buckets** (or you loop forever).
2. **A least-privilege IAM role** scoped to the two bucket ARNs.
3. **Knowing when the file is too big for Lambda** — and belongs in Glue or EMR instead.
