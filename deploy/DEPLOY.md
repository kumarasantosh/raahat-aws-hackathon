# Deploy Raahat on AWS (about 45 minutes, all in the AWS console)

Live stack: **Amazon EC2** runs the tested FastAPI + OR-Tools server and the static Next.js app; **Amazon CloudFront** gives it an HTTPS URL; **Amazon Bedrock (Nova via Strands Agents)** extracts report fields; **Amazon Location Service** supplies the road travel-time matrix; **Amazon CloudWatch** keeps logs. The fully serverless design in `template.yaml` (API Gateway, Lambda, DynamoDB, EventBridge, S3) is the scale-out path and is documented, not claimed as live.

Region: **ap-south-1 (Mumbai)** unless a step says otherwise. Keep an AWS Budget alert at $5 on.

## 0. Push the code (on your Mac, repo root)
```sh
git add -A && git commit -m "Live weather, Bedrock parse and Location matrix in the single server; EC2 deploy; stronger evidence" && git push -u origin main
```
Repo must be public. Confirm the history starts today.

## 1. Bedrock model id (2 min)
CloudShell (top bar icon) in ap-south-1:
```sh
aws bedrock list-inference-profiles --region ap-south-1 --query "inferenceProfileSummaries[?contains(inferenceProfileId,'nova')].inferenceProfileId"
```
Copy a Nova Lite id (e.g. `apac.amazon.nova-lite-v1:0`). If empty, repeat with `--region us-east-1` and use `us-east-1` as NOVA_REGION.
Quick test: `aws bedrock-runtime converse --region ap-south-1 --model-id <id> --messages '[{"role":"user","content":[{"text":"hi"}]}]'`

## 2. Amazon Location check (2 min)
Console → Amazon Location Service. If it opens in ap-south-1, keep LOCATION_REGION=ap-south-1. If the service is not offered there, switch to the nearest region that has it (for example ap-southeast-1) and use that value. No resource needs creating: the route matrix API is called with the instance role.

## 3. IAM role for the instance (5 min)
IAM → Roles → Create role → AWS service → EC2 → Next → Create policy → JSON → paste `deploy/iam-policy.json` → name `RaahatPolicy` → attach to role `RaahatEC2Role`. Also attach `CloudWatchAgentServerPolicy` (optional).

## 4. Launch the instance (10 min)
EC2 → Launch instance:
- Name `raahat` · AMI **Ubuntu Server 24.04 LTS** · Type **t3.small** (t3.micro works but builds slowly; free-tier credits cover t3.small for days)
- Key pair: proceed without one (use EC2 Instance Connect)
- Network: allow **HTTP (80)** from anywhere; SSH from My IP
- Storage 20 GiB
- Advanced → IAM instance profile **RaahatEC2Role**
- Advanced → User data: paste `deploy/ec2-user-data.sh` after editing REPO_URL, NOVA_PROFILE, NOVA_REGION, LOCATION_REGION, USE_ROUTES
Launch. Wait ~8 minutes, then open `http://<public-dns>/health`: expect `{"ok":true,"bedrock":true,"routes":true}`.
Logs: EC2 Instance Connect → `sudo journalctl -u raahat -f` (setup log: `sudo tail -f /var/log/cloud-init-output.log`).

## 5. HTTPS with CloudFront (10 min)
CloudFront → Create distribution:
- Origin domain: the instance **Public IPv4 DNS**, protocol **HTTP only**, port 80
- Viewer protocol: Redirect HTTP to HTTPS · Allowed methods: **GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE**
- Cache policy **CachingDisabled** · Origin request policy **AllViewerExceptHostHeader** (forwards the Authorization header)
- No WAF needed for the demo
Wait until Deployed; your live URL is `https://dxxxx.cloudfront.net`.
Tip: give the instance an **Elastic IP** first so the origin DNS never changes.

## 6. Verify on the live URL (incognito and phone)
1. Landing shows the DUSIB snapshot and the proof strip.
2. Watch a simulated night → board header shows **°C feels like** (live Open-Meteo), not "assumed".
3. Report → paste `Kashmere Gate ISBT ke bahar flyover ke neeche ek buzurg aadmi so rahe hain, kambal nahi hai` → **Extract fields with Bedrock** → chips fill (elderly, no blanket).
4. Map info chip no longer says "Approx. travel" when the Location matrix answered.
5. Manage shelter → mark full → route changes.

## 7. Updating
Push to GitHub, then on the instance: `sudo bash /home/ubuntu/raahat/deploy/update.sh`.

## 8. After results
Stop the instance and delete the CloudFront distribution to stop charges.

## Before pushing: rebuild and check the redesign on your Mac
```sh
npm run build --prefix web && .venv/bin/python local.py   # open http://127.0.0.1:8080
.venv/bin/python e2e/smoke.py                              # refreshes docs/*.png screenshots
```
