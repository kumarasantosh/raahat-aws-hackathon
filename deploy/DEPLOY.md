# Raahat operator stack

Use [edge.yaml](edge.yaml) for operator dispatch. The earlier manual EC2 scripts and the separate root SAM development project are outside the production build. The [build script](build-image.sh) copies an explicit list of application files. It excludes fixtures, historical shelter snapshots, local sessions and development entry points.

## Request path

CloudFront accepts HTTPS requests from the configured IPv4 address. A private EC2 VPC origin serves the console on port 8080. The gateway verifies a bearer key against AWS Secrets Manager, signs the JSON request with its instance role and calls the IAM-protected API Gateway route. The generated key stays out of the frontend bundle and stack outputs.

Lambda runs the dispatch service from the same ARM64 image using a separate entry point. DynamoDB stores one revisioned record per shift. The operator can maintain up to 200 active entries within a 350 KB serialized payload. Each write checks the current revision. The shift rolls over at 04:00 IST. DynamoDB TTL is set 24 hours after the most recent write. Physical deletion is asynchronous.

Proposals expire after five minutes or earlier when availability expires or the shift ends. Operators must refresh after other edits, verify every destination with the crew and update remaining capacity themselves. The console does not track vehicles or send dispatch orders.

## Local verification

Use Python 3.12 in a virtual environment, Docker with ARM64 support and pipx. These commands do not provision resources.

```sh
python -m pip install -r requirements-dev.txt -r backend/requirements.txt
python -m pytest -q
pipx run cfn-lint -r ap-south-1 -t template.yaml deploy/edge.yaml
./deploy/build-image.sh
docker run --rm -d --name raahat-check --user 10001 -p 127.0.0.1:8097:8080 raahat-operations:local
# After startup, check the console and expect HTTP 403 for an unauthenticated call.
curl -fsS http://127.0.0.1:8097/
curl -i -X POST http://127.0.0.1:8097/dispatch
docker stop raahat-check
```

[Operator tests](../backend/tests/test_operations.py) exercise authorization, SigV4 signing, DynamoDB writes, conflict rejection, routing, expiry and rollover. [Service tests](../backend/tests/test_aws_services.py) use Botocore Stubber to exercise Bedrock Converse and Amazon Location CalculateRouteMatrix. They do not establish live model accuracy, service permissions or cloud availability.

## Infrastructure prerequisites

- Supply an existing VPC with DNS, an internet gateway, a private subnet with NAT egress and the regional CloudFront origin-facing managed prefix list ID. Choose one trusted operator IPv4 address.
- Supply the same-region private ECR repository and an ARM64 single-image SHA-256 digest. Both runtimes use this digest. The instance boot script runs on first boot. Replace the instance when changing the image.
- Leave NovaProfile empty and UseRoutes at 0 until the services are authorized. Enabling either grants the corresponding Lambda permission. Use only de-identified call notes. Bedrock receives those notes on request. Location receives coordinates when enabled.
- The console supports a single shared operator key. Restrict Secrets Manager access and rotate the key when access changes. Require individual identities and an audit policy before wider operational use.
- Review charges for networking, hosting, storage and API calls before provisioning. Verify the stack, access controls, dispatch rules and data handling with authorized operators before using real cases.
