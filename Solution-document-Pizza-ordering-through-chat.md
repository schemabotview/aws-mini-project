## Requirement Specification
This documents specifies the requirements for the Pizza Ordering through Chat application. It also includes
- natural chat/voice interface
- serverless architecture on AWS
- use AI to understand and respond to user requests using context and logs
- also save Feedback

## Architecture
The architecture of the Pizza Ordering through Chat application is serverless, using AWS services such as Lambda, API Gateway, and DynamoDB. The AI model is a custom ML model hosted on Amazon S3.

## Dataflow
The dataflow of the Pizza Ordering through Chat application is as follows:
- User sends a request through the chat/voice interface (application is hosted in Amazon S3 as static website)
- Application also shared via AWS CloudFront
- User logs in through Amazon Cognito, which authenticates the user and issues temporary security credentials
- API Gateway triggers a Core Lambda function
- Core Lambda uses Amazon Lex to understand the user request (intent)
- Core Lambda interacts with the AI model hosted on Amazon S3
- Based on the intent, Core Lambda invokes other Lambda functions
- Order Management Lambda persists and manages order data in DynamoDB (Orders & Menus tables)
- Feedback Management Lambda saves feedback data in DynamoDB (Feedback table)
- Weather Lambda retrieves weather data from the optional external weather service API
- Conversation logs and context are saved in DynamoDB (Logs & Context tables)
- AWS Systems Manager provides secure configuration/parameters used by the Lambda functions
- Core Lambda uses Amazon Polly to convert text responses to speech
- Response is sent back to the user through the chat/voice interface

## Components - and usage
- Application is hosted in Amazon S3 as static website
- Application is shared via AWS CloudFront
- Amazon Cognito used for authentication, and it will authenticate users and issue tokens
- API Gateway triggers a Core Lambda function
- Core Lambda uses the custom ML model stored in Amazon S3 (Brain) to generate responses.
- Train Model Lambda periodically trains/updates that model in Amazon S3.
- Core lambda invokes other Lambda functions 
- a. Order Management Lambda - to persist and manage order data in DynamoDB
- b. Feedback Management Lambda - to persist and manage feedback data in DynamoDB
- c. Lambda function to retrieve weather data
- Core Lambda uses Amazon Lex to understand and respond to user requests
- Core Lambda uses Amazon Polly to convert text responses to speech
