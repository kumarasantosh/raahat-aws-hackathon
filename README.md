# Raahat · Delhi winter rescue

Raahat helps dispatchers decide **who needs help first, which van has room, and which shelter can receive them before 4 AM**. The [operator console](operations/index.html) opens with an empty register. It uses reports, vehicle positions and available beds confirmed by the operator.

[Explore the AWS stack](deploy/edge.yaml) · [Review the Lambda planner](operations/service.py) · [Run the checks](deploy/DEPLOY.md)

![Raahat operator console with an empty shift register, report form and route controls](docs/operators.png)

## How Raahat plans a pickup

A nearby shelter may be full, a van may have too few seats, and two callers may describe the same person. Raahat helps the dispatcher check those constraints together.

1. **Record the call.** Enter a reference ID, coordinates, group size and exposure details. When enabled, Amazon Bedrock suggests fields from de-identified Hindi, Hinglish or English notes for operator review. The register omits the original text.
2. **Confirm available resources.** Enter the van’s location and free seats, then the shelter’s location, eligibility and free beds. Availability expires after 30 minutes. Missing updates contribute no capacity.
3. **Review priorities.** Raahat groups potential duplicate calls and weighs exposure, age, waiting time and the current temperature. It flags unresponsive people for immediate escalation and excludes them from ordinary shelter routing.
4. **Check the proposal.** OR-Tools schedules pickups and drop-offs between 10 PM and 4 AM IST. A separate check validates the route against seats, beds, eligibility and the cutoff. The dispatcher confirms the proposal with crews. Editing the register invalidates the saved plan.

## AWS usage

[CloudFormation](deploy/edge.yaml) defines the following request path. The production image contains the operator console and planner, with no seeded calls, vehicles or shelter files.

| Service | Role in Raahat |
| --- | --- |
| CloudFront and EC2 | Restrict access to an operator IP and serve the [console and gateway](operations/gateway.py) from a private instance. |
| Secrets Manager and API Gateway | Verify the operator key and accept IAM-signed dispatch requests. |
| AWS Lambda and DynamoDB | [Run the optimizer](operations/service.py) and save shift records and proposed routes with revision checks to prevent lost updates. |
| Amazon Bedrock | [Extract report fields with Nova](backend/parse_report.py) when the operator requests suggestions. |
| Amazon Location Service | [Calculate driving times](backend/adapters.py) between reported locations. The console identifies estimated travel times. |
| Amazon ECR and CloudWatch | Supply the [versioned container](deploy/Dockerfile) and collect runtime logs. |

**Verification** · Local checks cover the container, Lambda runtime, signed requests, shift persistence and routing. AWS responses in automated tests use test doubles. The stack has not been deployed or validated in a live AWS account. Bedrock and Amazon Location default to off.
