import boto3
import json
import uuid
import numpy
from boto3.dynamodb.conditions import Key, Attr
from mtnclass import Mtn

print("Loading function")
dynamo = boto3.client("dynamodb")
plans_table = boto3.resource("dynamodb").Table("mtnfuzzplans")
runs_table = boto3.resource("dynamodb").Table("mtnfuzzruns")

s3 = boto3.client("s3")

data_store_name = "mtnfuzz-data-store"
run_prefix = "run_"
plan_prefix = "mtn_"


def lambda_handler(event, context):
    # default response headers required for CORS
    response = {
        "statusCode": 200,
        "headers": {
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Origin": "localhost, mtnfuzz.thebadsoftwareclub.net",
        },
    }

    # check any authorization stuff not handled by the authorizer
    if "authorizer" in event["requestContext"]:
        userid = event["requestContext"]["authorizer"]["claims"]["sub"]
    else:
        print(event["requestContext"])
        response["statusCode"] = 401
        response["body"] = json.dumps(
            {"message": "No Authorization claims sent with request"}
        )
        return response

    if event["httpMethod"] == "GET":
        print("getting - event: ", event)
        response["headers"]["Access-Control-Allow-Methods"] = "GET"
        if event["pathParameters"] is not None:
            if "runId" in event["pathParameters"]:
                run_id = event["pathParameters"]["runId"]
                s3_response = s3.get_object(
                    Bucket=data_store_name, Key=run_prefix + run_id
                )
                document = s3_response["Body"].read().decode("utf-8")
                response["body"] = document

        elif "planId" in event["queryStringParameters"]:
            planId = event["queryStringParameters"]["planId"]
            dynamo_results = runs_table.scan(
                FilterExpression=Attr("planId").eq(planId),
                ProjectionExpression="planId, runId",
            )
            print("scan results: ", dynamo_results)
            # return_items = results['Items']
            for run in dynamo_results["Items"]:
                print("run: ", run["runId"])
                metadata = s3.head_object(
                    Bucket=data_store_name, Key=run_prefix + run["runId"]
                )
                print("md: ", metadata["ResponseMetadata"]["HTTPHeaders"])
                run["dateModified"] = metadata["ResponseMetadata"]["HTTPHeaders"][
                    "last-modified"
                ]

            response["body"] = json.dumps(dynamo_results["Items"])

        else:
            response["statusCode"] = 500
            response["body"] = json.dumps({"message": "Incorrect parameters"})
            return response

    elif event["httpMethod"] == "POST":

        response["headers"]["Access-Control-Allow-Methods"] = "POST"

        if "planId" in event["queryStringParameters"]:
            planId = event["queryStringParameters"]["planId"]
            s3_response = s3.get_object(
                Bucket=data_store_name, Key=plan_prefix + planId
            )
            document = s3_response["Body"].read().decode("utf-8")
            new_run = Mtn(document)
            new_steps = new_run.steps
            uid = uuid.uuid4()
            uid = str(uid)

            # add run object to data store
            s3_response = s3.put_object(
                Body=bytes(json.dumps(new_steps).encode("UTF-8")),
                Metadata={"createdBy": userid},
                Bucket=data_store_name,
                Key=run_prefix + uid,
            )

            # add record to dynamodb
            item = json.loads(json.dumps({"runId": uid, "planId": planId}))
            # print('putting: ', item)
            dynamo_response = runs_table.put_item(
                Item=item, ReturnConsumedCapacity="TOTAL"
            )

            response["body"] = json.dumps(
                {"s3 Response:": s3_response, "dynamoDB Response ": dynamo_response}
            )

    elif event["httpMethod"] == "DELETE":
        if (
            "runId" in event["pathParameters"]
            and "planId" in event["queryStringParameters"]
        ):
            runId = event["pathParameters"]["runId"]
            planId = event["queryStringParameters"]["planId"]
            # delete a run
            # get the plan to post to the mtn function
            s3_response = s3.delete_object(
                Bucket=data_store_name, Key=run_prefix + runId
            )

            # item = json.loads(json.dumps({"runId": run_id, "PlanId": planId}))
            dynamo_response = runs_table.delete_item(
                Key={"runId": runId, "planId": planId}
            )

            response["body"] = json.dumps(
                {"s3 Response:": s3_response, "dynamoDB Response ": dynamo_response}
            )

    return response
