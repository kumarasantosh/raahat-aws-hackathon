# Raahat · Voice-over v3 (≈2:55, ~390 words · keep the final cut under 3:00)

"/" = short pause · "//" = long pause · *[screen]* = what to show while you say it

**[0:00–0:08] HOOK** *[black, clock ticking at 01:40 AM]*
It's one-forty in the morning. / Five degrees. //
Somewhere in Delhi, / a man is falling asleep / on cold concrete.

**[0:08–0:24] THE PROBLEM, LIVE DATA** *[landing page; hover shelter bubbles]*
Last night, Delhi's shelters had beds for twenty thousand people. / Only five thousand got inside. //
This is the real shelter board data, / every shelter, / and which ones never reported. //
The beds aren't the problem. / Reaching people / before four AM / is.

**[0:24–0:36] WHO IT'S FOR** *[Watch a simulated night → control room]*
Raahat is a dispatch planner / for Delhi's night rescue: / the control room, / thirteen van crews, / and the shelter caretakers. //
Shelters, vans and weather are real. / Tonight's calls are simulated.

**[0:36–0:54] FEATURE: REPORT INTAKE · AWS: BEDROCK** *[Report → type Hinglish → Extract fields with Bedrock → Confirm]*
A call comes in, / in Hinglish. //
"Kashmere Gate. / An old man under the flyover. / No blanket." //
Amazon Bedrock, / running Nova through Strands Agents, / turns those words into fields / the operator checks. //
It only reads. / It never decides.

**[0:54–1:20] FEATURES: PRIORITY · MERGING · BEDS · ROUTING · 112** *[queue reorders → Why? panel → route on map → red Call 102/112 row]*
The planner decides, / and shows why. //
Priority rises with cold, / waiting time, / age, / wet clothes, / no blanket. //
Repeat calls about the same person / merge into one rescue. //
Shelters that didn't report / count as uncertain, / not empty. //
Then it matches each person to a shelter that fits, / women, families, children, / and routes all thirteen vans / within six seats / and the four AM cutoff. //
Anyone unresponsive / never goes to a shelter. / Raahat says: / call one-one-two. //
And every plan / is checked live / by a separate auditor: / seats, / shelter rules, / the four AM deadline. / Plan audited.

**[1:20–1:44] FEATURES: LIVE RE-PLANNING · CREW & CARETAKER VIEWS** *[music stops · caretaker taps Mark full · board redraws · crew taps Picked up]*
Two AM. / His shelter fills up. //
*(silence)*
The caretaker taps once. //
*(music returns)*
Raahat re-plans in seconds. / New shelter. / New route. / And the crew's phone / shows exactly where to go next.

**[1:44–2:14] AWS** *[architecture image → EC2 instance → CloudFront → map chip "Road matrix" → Bedrock log line → /health]*
All of this runs on AWS. //
An EC2 instance runs the planner, / OR-Tools optimisation, / behind CloudFront for a secure public link. //
Amazon Location Service / gives real road travel times / across Delhi, / so routes follow streets, / not straight lines. //
Amazon Bedrock reads every report. //
An IAM role gives the server / only those permissions, / and CloudWatch keeps the logs. //
And the serverless version, / API Gateway, Lambda, DynamoDB and EventBridge, / is defined with AWS SAM / in the repo, / ready to scale.

**[2:14–2:32] FEATURE: REPLAY & PROOF** *[drag the timeline · Full night tab · landing 19.0 vs 31.2]*
You can replay / any minute of the night. //
And we did, / twenty simulated nights, / same calls, / Raahat versus oldest-call-first. //
Thirty-nine percent fewer people / still outside at four AM. / And twenty-three percent less driving.

**[2:32–2:42] CLOSE** *[clock ticks to 04:00 · logo · links · "Simulation · not an emergency service"]*
Every winter night, / the clock runs out at four. //
Raahat helps make sure / no one's still waiting / when it does.

---

## Coverage check (tick while editing)
| Feature / AWS service | Said at | Must be visible on screen |
|---|---|---|
| Real DUSIB shelter data + non-reporting shelters | 0:08 | Landing headline + shelter map |
| Who it's for (operator, crews, caretakers) | 0:24 | Control room |
| Simulated calls disclosed | 0:24 | SIMULATED NIGHT badge |
| Report intake (Hinglish) | 0:36 | Report form |
| **Amazon Bedrock (Nova) + Strands Agents** | 0:36, 1:44 | Fields filling after "Extract fields with Bedrock"; log line |
| Priority score + explanation | 0:54 | Queue order + Why? panel |
| Duplicate merging | 0:54 | A merged report (count / cluster) or the Why? text |
| Uncertain (stale) shelter beds | 0:54 | Grey shelter pins / "stale" in shelter view |
| Shelter-type matching | 0:54 | Why? panel naming the shelter |
| Van routing (6 seats, 4 AM cutoff) | 0:54 | Routes on map, seat dots |
| Medical escalation (Call 102/112) | 0:54 | Red row at top of queue |
| Independent live plan audit | 1:16 | Map chip **✓ Plan audited** (optional 2 s cut: `e2e.audit` → Finished 361 checks) |
| Live re-planning on "shelter full" | 1:20 | Mark full → route changes |
| Caretaker view + crew view | 1:20 | Both phone screens |
| **Amazon EC2** | 1:44 | EC2 console: instance running |
| **Amazon CloudFront** | 1:44 | Distribution + https link |
| **Amazon Location Service** (road matrix) | 1:44 | Map chip reads **Road matrix** |
| **AWS IAM**, **Amazon CloudWatch** | 1:44 | Role in console, log stream |
| **AWS SAM** serverless design (API Gateway, Lambda, DynamoDB, EventBridge) | 1:44 | template.yaml or serverless diagram for 2 s |
| Timeline replay | 2:14 | Dragging the timeline |
| Benchmark result | 2:14 | Full night tab, 19.0 vs 31.2 |

**Timing:** if the cut runs over 2:55, drop "You can replay any minute of the night", then the IAM/CloudWatch sentence, then "Shelters that didn't report count as uncertain, not empty" (keep it visible on screen). Never cut the Bedrock, Location, re-planning or EC2/CloudFront lines.
**Truth check:** only say the Amazon Location sentence if the live map chip reads **Road matrix**; only say the Bedrock lines if the fields actually fill in on the live link.
