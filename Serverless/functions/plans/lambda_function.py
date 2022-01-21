import boto3
import json
import uuid

from boto3.dynamodb.conditions import Key, Attr

dynamo = boto3.client("dynamodb")
plans_table = boto3.resource("dynamodb").Table("mtnfuzzplans")

s3 = boto3.client("s3")

data_store_name = "mtnfuzz-data-store"
plan_prefix = "mtn_"


def lambda_handler(event, context):
    # default response headers required for CORS
    response = {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Origin": "Access-Control-Allow-Origin": "localhost, mtnfuzz.thebadsoftwareclub.net"
        },
    }

    # check any authorization stuff not handled by the authorizer
    # if "authorizer" in event["requestContext"]:
    #     userid = event["requestContext"]["authorizer"]["claims"]["sub"]
    # else:
    #     # print(event['requestContext'])
    #     response["statusCode"] = 401
    #     response["body"] = json.dumps(
    #         {"message": "No Authorization claims sent with request"}
    #     )
    #     return response

    if event["httpMethod"] == "GET":

        response["headers"]["Access-Control-Allow-Methods"] = "GET"

        if event["resource"] == "/plans/createdBy":
            # print('scanning table')
            scan_results = plans_table.scan(
                FilterExpression=Attr("createdBy").eq(userid),
                ProjectionExpression="planId, planTitle",
            )
            # print('response: ', scan_results)
            response["body"] = json.dumps(scan_results)

        elif "planId" in event["pathParameters"]:
            # print('get plan id: ', event['pathParameters']['planId'])
            s3_response = s3.get_object(
                Bucket=data_store_name,
                Key=plan_prefix + event["pathParameters"]["planId"],
            )

            document = s3_response["Body"].read().decode("utf-8")
            # encodeddocument = base64.b64encode(jsondocument)
            response["body"] = document

    elif event["httpMethod"] == "POST":
        response["headers"]["Access-Control-Allow-Methods"] = "POST"
        # print('New Mtn')
        uid = uuid.uuid4()
        uid = str(uid)
        s3_response = s3.put_object(
            Body=bytes(json.dumps(json.loads(event["body"])).encode("UTF-8")),
            Bucket=data_store_name,
            Key=plan_prefix + uid,
        )

        # print('s3 response: ', s3_response)
        item = json.loads(
            json.dumps(
                {
                    "planId": uid,
                    "planTitle": event["queryStringParameters"]["title"],
                    "createdBy": userid,
                }
            )
        )
        # print('putting: ', item)
        results = plans_table.put_item(Item=item, ReturnConsumedCapacity="TOTAL")
        # print(results)
        response["body"] = json.dumps(results)

    elif event["httpMethod"] == "PUT":
        response["headers"]["Access-Control-Allow-Methods"] = "PUT"
        # print('Updating Mtn')
        planId = event["pathParameters"]["planId"]
        s3_response = s3.put_object(
            Body=bytes(json.dumps(json.loads(event["body"])).encode("UTF-8")),
            Metadata={"createdBy": userid},
            Bucket=data_store_name,
            Key=plan_prefix + planId,
        )

        # print(s3_response)
        dynamokey = {"planId": planId, "createdBy": userid}
        expressionattributes = {":t": event["queryStringParameters"]["title"]}

        updateexpression = "set planTitle=:t"
        results = plans_table.update_item(
            Key=dynamokey,
            UpdateExpression=updateexpression,
            ExpressionAttributeValues=expressionattributes,
            ReturnConsumedCapacity="TOTAL",
        )
        # print(results)
        response["body"] = json.dumps(results)

    elif event["httpMethod"] == "DELETE":
        response["headers"]["Access-Control-Allow-Methods"] = "DELETE"
        # print('deleting, event: ')
        # print(event)
        if "planId" in event["pathParameters"]:
            planId = event["pathParameters"]["planId"]
            # remove doc from s3
            s3_response = s3.delete_object(
                Bucket=data_store_name, Key=plan_prefix + planId
            )
            # print('s3 response: ', s3_response['ResponseMetadata'])
            if s3_response["ResponseMetadata"]["HTTPStatusCode"] not in [200, 204]:
                response["statusCode"] = 500
                return response
            else:
                dynamokey = {"planId": planId, "createdBy": userid}
                dynamo_response = plans_table.delete_item(Key=dynamokey)

                if dynamo_response["ResponseMetadata"]["HTTPStatusCode"] not in [
                    200,
                    204,
                ]:
                    response["statusCode"] = 500
                    return response
                else:
                    response["body"] = "delete complete"

    return response
