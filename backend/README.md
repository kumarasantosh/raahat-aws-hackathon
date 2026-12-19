# AWS simulation stack

The local demo runs without an account. These commands create potentially billable resources. Use a sandbox with a budget and restricted access. From the project root with SAM CLI, AWS CLI, Docker and a configured Mumbai account, run:

```sh
sam validate --lint
sam build --use-container
sam deploy --parameter-overrides Origin=https://YOUR-AMPLIFY-DOMAIN
sam list stack-outputs --stack-name raahat --region ap-south-1
```

Set NEXT_PUBLIC_API_URL and NEXT_PUBLIC_WS_URL to the ApiUrl and WsUrl outputs, then rebuild the static web app. Restrict the optional Amazon Location style key by domain. Configure UseRoutes=1 and UsePlaces=1 only after checking regional availability and costs. Route matrices can be expensive, with up to 160,000 elements per call. LocationRegion selects the endpoint. Without these options the engine uses estimated distances and bundled coordinates. Warm planner containers retain route matrices in 10-minute windows and Delhi weather in 15-minute windows. Missing weather yields a simulated 5°C with weather=null. A fresh ingest runs at 04:00 and 16:00 UTC. Data and history go to S3 and shelter rows to DynamoDB. Initial runs read the packaged snapshot. Historical simulation checkpoints use the packaged history.

For optional parsing, set NovaRegion and NovaProfile to an accessible Amazon Nova inference profile ID in that region. Check with `aws bedrock list-inference-profiles --region ap-south-1`. No profile means HTTP 503 and manual input. Only submit fictional reports. Never include personal data. The parser has no dispatch tools.

## Protocol

POST /nights with {"seed":7} issues a random session token, stored as a digest with an eight-hour expiry. Send Authorization: Bearer TOKEN on subsequent HTTP requests. POST /nights/ID/start accepts minute (0–360) and speed (0, 1, 30 or 60). POST /nights/ID/events takes one bed, report, split or crew action. Mutations return HTTP 202. GET /nights/ID returns 202 until the first result, then the last completed board. Subscribe to WsUrl?nightId=ID&token=TOKEN for refresh messages and fetch again. Keep query strings out of logs. Reconnect after WebSocket expiry. POST /parse accepts nightId and text. GET /snapshot is public.

The schedule queries only active sessions via a sparse index. Events and clock state share a revision-checked META row with a cap of 100 edits. Plans include compressed snapshots of vans, reports and beds, avoiding per-minute fan-out writes to separate rows. Conditional pointers prevent stale plans replacing newer revisions. DynamoDB TTL removes demo sessions and plans asynchronously. There is no account login, role separation or signed crew authorization. Anyone able to reach the API can create sessions. Protect the endpoints before public use, especially when enabling billable features. One-minute ticks may skip simulated minutes at high speed.

To remove the stack, empty the stack's snapshot bucket first if it contains data you no longer need, then use `sam delete --stack-name raahat --region ap-south-1`. Check retained log groups, build artifacts and image repositories separately.
