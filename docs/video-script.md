# Raahat · Demo video script (target 2:40 · hard limit under 3:00)

## What the rules require (WeMakeDevs × AWS Winter Hacks, checked 19 Dec 2026)
| Rule / judging criterion | Where this script covers it |
|---|---|
| Video under 3 minutes, on YouTube, public or unlisted, opens signed-out | Timed to 2:40. Checklist at the end |
| No live demo: **if the video doesn't show it, it doesn't count**; writeup-only features don't count | Every feature below is shown on screen, not only described |
| **Project must use AWS and the video must show it**; naming AWS in the writeup isn't enough | Scene 7: AWS console, live Bedrock call, Amazon Location road times on screen |
| Demo video: show **what it does, who it is for, where AWS fits** | Scenes 2–3 (who), 4–6 (what), 7 (AWS) |
| Idea and impact: who it's for, why they'd use it **this season** | Scenes 1–2: winter nights, the shelter paradox |
| Design and usability: would someone outside the team know what to do? | Scene 6 shows all three roles using one-tap screens |
| Execution: it works ("one feature that runs beats five that almost do") | Everything recorded live in one take per scene, from the deployed link |

**Tone:** calm and urgent. A ticking clock runs through the video. Speak slowly (~130 words a minute).
**Music:** sparse cinematic pulse (YouTube Audio Library). Silence at 0:00 and at the "shelter full" moment.
**Record:** the live CloudFront link, Chrome 1440×900, zoom 110%, 1080p, notifications off. Voice recorded separately. Captions burned in.
**Before recording:** `/health` shows `"bedrock": true, "routes": true`, and the map info chip reads **Road matrix** (not "Approx. travel").

---

### 1 · Cold open: 0:00–0:10 (impact)
**Screen:** black. A white clock appears at **01:40 AM**, seconds ticking. Text fades in word by word: *Delhi. 5°C. Someone is asleep under a flyover.*
**VO:** *(silence)*

### 2 · Why this season: 0:10–0:28 (impact)
**Screen:** landing page. Slow push-in on **"5,164 people slept in Delhi's night shelters. There was room for 20,900."** Hover two bubbles on the shelter map so the readout changes.
**VO:**
> "Every winter night, Delhi's rescue teams work from ten PM to four AM. Last night its shelters had room for twenty thousand people. Five thousand got inside. The beds exist. Reaching people in time is the hard part."

**Overlay (small):** *DUSIB occupancy report · 18 Dec 2026 · NGO estimate: 474 homeless deaths in 56 days, winter 2024–25*

### 3 · Who it's for: 0:28–0:40 (who)
**Screen:** click **Watch a simulated night**. The control room opens at 01:40. Hold on the full screen.
**VO:**
> "Raahat is for the people running that rescue: the control-room operator, the van crews, the shelter caretakers. Thirteen real vans, real shelters, real weather. Tonight's calls are simulated."

**Overlay:** *Calls simulated · shelters, vans and weather real*

### 4 · A call comes in: 0:40–1:00 (what it does + AWS Bedrock)
**Screen:** click **Report**. Type: *Kashmere Gate ISBT ke bahar flyover ke neeche ek buzurg aadmi, kambal nahi hai*. Click **Extract fields with Bedrock**; the fields fill in (elderly, no blanket). Drop the pin, then **Confirm**. Back on the board, the call appears high in the queue.
**VO:**
> "A call comes in, in Hinglish, the way people actually talk. Amazon Bedrock turns it into fields the operator confirms in one glance. The AI only reads. It never decides who goes where."

### 5 · How it decides: 1:00–1:25 (what it does)
**Screen:** open the chevron on that call: van, stop, arrival time, shelter, reason. The map follows the van's route. Point at a red **Call 102 / 112** row. Tap the **High risk** filter, then back to **All**.
**VO:**
> "Code decides, and you can see why. Priority rises with cold, waiting time, age, wet clothes, no blanket. Each person gets a shelter that fits, and vans are routed within six seats and the four AM cutoff. Anyone unresponsive is never sent to a shelter. Raahat says: call one-one-two, now."

### 6 · The moment: 1:25–1:50 (usability + execution)
**Screen:** **music cuts to silence.** Open **Manage shelter** (caretaker screen, phone-sized), tap **Mark full**; the number drops to 0. Cut to the board: the route redraws and the explanation names a new shelter. Then open **Crew view** for that van and tap **Picked up**.
**VO** *(slower)*:
> "Two AM. A caretaker taps one button. Full."
> *(beat; music returns)*
> "In seconds, the plan changes, and the crew's phone shows exactly where to go next. One tap for the caretaker, one tap for the crew."

### 7 · Where AWS fits: 1:50–2:15 (Built on AWS, shown not told)
**Screen:** architecture image (docs/architecture-live.png), then quick 2–3 second cuts:
1. EC2 console: the `raahat` instance running
2. CloudFront: the distribution and the live URL
3. Map info chip reading **Road matrix** (Amazon Location road travel times)
4. CloudWatch / `journalctl` log line of the Bedrock request you just made
5. `https://<live-url>/health` → `"bedrock": true, "routes": true`

**VO:**
> "It runs on AWS. EC2 and CloudFront serve it. Amazon Location gives real road times across Delhi. Amazon Bedrock, through Strands Agents, reads every call. And a serverless version on Lambda, API Gateway and DynamoDB is in the repo, ready to scale."

### 8 · Does it work? 2:15–2:32 (execution, evidence)
**Screen:** control room, **Full night** tab, then scroll the landing page to **Against oldest-first dispatch**: big **19.0** vs grey **31.2**, then the three pills.
**VO:**
> "Same calls, twenty simulated nights, Raahat against oldest-call-first. Thirty-nine percent fewer people still outside at four AM, and twenty-three percent less driving."

**Overlay (small):** *Simulation; compares dispatch policies, not lives saved*

### 9 · Close: 2:32–2:40
**Screen:** black. The clock ticks to **04:00 AM**. Logo, live link, repo link, and *Simulation · not an emergency service · in an emergency call 112*.
**VO:**
> "Ten PM to four AM. Raahat helps get everyone inside before the clock runs out."

---

## Recording checklist
- [ ] Deployed link works signed-out; `/health` shows Bedrock and routes on; the map chip says **Road matrix**
- [ ] Fresh incognito window per take so seed 7 opens at 01:40
- [ ] Every feature in scenes 4–6 appears on screen (that's what counts)
- [ ] AWS console clips recorded (scene 7); don't just say "AWS"
- [ ] Dry run timed; final cut **under 2:50**. If long, trim scene 2 or 8, never scenes 6–7
- [ ] Export 1080p with captions; YouTube **Unlisted**; test the link signed-out
- [ ] Paste the link in the README (`{{VIDEO_URL}}`) and the submission form, with the public repo and the writeup (`docs/writeup.md`)
