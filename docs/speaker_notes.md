# Speaker Notes — Building Agent Harnesses

**Format:** 90-minute tutorial
**Audience:** Developers who've used an LLM API and want to build agents
**Pace:** ~2.4 minutes per slide on average (38 slides). Code slides take longer; dividers are 15 seconds.

## Timing Overview

| Block | Slides | Time | Cumulative |
|---|---|---|---|
| Opening | 1–3 | 5 min | 0:05 |
| Part 1: Foundations | 4–11 | 20 min | 0:25 |
| Part 2: Real tools | 12–17 | 18 min | 0:43 |
| Part 3: Context & scale | 18–25 | 22 min | 1:05 |
| Part 4: Production | 26–31 | 15 min | 1:20 |
| Worked example + close | 32–35 | 5 min | 1:25 |
| Resources, Q&A | 36–38 | 5 min | 1:30 |

Build buffer: aim to finish content at minute 75. Demo (~3 min) + Q&A (~10 min) fits the rest. Cut the multi-agent slide (25) and the metrics chart slide (29) first if you're running long.

---

## Per-Slide Notes

### Slide 1 — Title (30s)
Open with the deck on screen as people walk in. Don't start talking until you've got attention. First line: *"Show of hands — who here has written a script that calls an LLM API? Keep your hand up if it does more than one call in a loop. That second loop iteration is where this tutorial begins."*

### Slide 2 — Who you are (1 min)
Calibration check. Tells the room they're in the right place. Resist the urge to also tell them who you are — they read your bio in the program.

### Slide 3 — Agenda (1 min)
Don't read the bullets. Say: *"Four parts. We'll spend most of our time in parts 2 and 3 — that's where the real engineering is."* Mention you'll do a live demo around slide 35.

### Slide 4 — Part 1 divider (15s)
Pause. Sip water.

### Slide 5 — What is a harness (3 min)
This is the most important conceptual slide in the deck. Don't rush.
- The left panel: *"This is what you get from the API. A function. Text in, text out."*
- The right panel: *"This is what people mean when they say 'agent.' All the interesting engineering is in the right box."*
- Anchor it: *"The model is the engine. The harness is the car. Both matter; only one of them you build."*

### Slide 6 — Three principles (3 min)
Spend 45 seconds on each. The third one ("trajectories not turns") is the one developers most often miss — emphasize it. Story: *"I've debugged harnesses that worked perfectly on turn 1 and went off the rails by turn 15 because the system prompt assumed only one turn would happen."*

### Slide 7 — The loop diagram (3 min)
Walk the diagram left to right. The model box is in dark because that's where the API call happens — everything else is your code. Trace the dashed loop with your laser pointer or hand. End with: *"That's it. Every harness in the world, no matter how elaborate, is this loop with garnish."*

### Slide 8 — Minimal harness code (2.5 min)
Read the code aloud — slowly. Point out the `messages` list growing. Emphasize "the API is stateless" — this surprises people. Many think there's a session.

### Slide 9 — Tool use protocol (2.5 min)
The five-step list is the *contract* between you and the API. Each numbered ball is a thing you have to get right. Tell them the `stop_reason` field is what drives the loop — they'll see it again in slide 11.

### Slide 10 — Tool declaration (2 min)
Don't dwell on the JSON Schema mechanics. The teaching moment is the description string: *"This paragraph is the entire documentation the model has for your tool. Write it like you'd write a function docstring for a smart but new coworker."*

### Slide 11 — Full loop in 20 lines (3 min)
Walk through it section by section. Top: build the message. Middle: handle `end_turn`. Bottom: handle `tool_use`. Note that the *full* response.content list goes back into history — not just text — this trips people up. *"If you only put text back, the API can't match your tool_results to anything and it'll error."*

### Slide 12 — Part 2 divider (15s)
*"Now we leave toy land."*

### Slide 13 — Tool description quality (2 min)
Read the bad version first; let the silence sit. Read the good version. Ask: *"What changed? It's not just longer — it tells the model when to use this tool, what to expect back, and a critical anti-pattern."*

### Slide 14 — Tool design checklist (3 min)
Six cards, ~25 seconds each. Pick favorites to dwell on:
- **Idempotent** is the one people don't naturally think about. Story: *"I once had an agent that double-charged a customer because retry-on-timeout hit a non-idempotent payment endpoint."*
- **Helpful errors** previews slide 17.

### Slide 15 — Sandbox pattern (3 min)
This is real code people will copy-paste. Walk through `safe_path` carefully. Highlight both checks: the absolute path block, and the `relative_to` check that catches `../`. Then drive home the warning at the bottom: *"This is a soft fence. If you're running untrusted code — really running it — you need a container."*

### Slide 16 — Bash containment ladder (3 min)
Level 3 is highlighted because that's where most production agents land. Walk up the ladder: *"setrlimit is what your CS textbook taught you. Useful, easy to bypass. User isolation is better. Container is where I'd land for almost any product. VM is for when you genuinely don't know what code is going to run."* Mention Docker's `network_mode='none'` specifically — that's the single highest-value setting.

### Slide 17 — Error messages (2.5 min)
Three columns, increasing usefulness. Frame: *"Tool errors aren't exception cases. They're the normal case. Design for them like you'd design a 404 page."* The bottom line about `is_error=True` is the actionable takeaway — circle it.

### Slide 18 — Part 3 divider (15s)
*"You've got an agent working. Now it's burning $4 per task. Let's fix that."*

### Slide 19 — Token breakdown (2.5 min)
Walk the bars top to bottom — they're sorted by size. The big reveal is at the bottom: history dominates. Then pivot to the right panel: *"But the per-turn overhead — system prompt + tool defs — is the cheapest to fix. That's why caching matters so much."*

### Slide 20 — Prompt caching (2 min)
One-line change in code. *"This is the single highest-ROI change in this deck. Two lines of config, often half the cost of long agent runs."* Note that tools are cached automatically when the system prompt is.

### Slide 21 — Three context strategies (2.5 min)
Three cards, 45 seconds each. Order matters — truncate first (cheap), summarize when you have to (expensive but powerful), curate proactively (best but hardest).

### Slide 22 — Streaming (2 min)
This is more about UX than cost, so brief. The trick is detecting the `content_block_start` event for tool_use so you can show "calling X..." before the call completes.

### Slide 23 — Parallel execution (2.5 min)
Walk the diagram. *"One model response, three tool requests, parallel I/O. For browser agents fetching 10 pages, this is a 10x speedup."* Then the warning: *"Don't parallelize tools with side effects. Mark them in a config."*

### Slide 24 — Extended thinking (2 min)
Quick. *"You enable it with one parameter. Worth the cost when the model needs to plan; waste of money for simple tool routing. The key API detail: thinking blocks have to be preserved in subsequent messages or the API errors."*

### Slide 25 — Multi-agent (3 min)
The most contested slide. Have a strong opinion: *"Multi-agent is sometimes the right answer. It's almost never the FIRST right answer. Try one well-designed agent first. Add agents only when you can articulate why one isn't enough."* Use the diagram to explain the manager-worker pattern.

### Slide 26 — Part 4 divider (15s)
*"The last 20% — and 80% of the work."*

### Slide 27 — Permissions table (2.5 min)
Walk the table. The interesting row is `bash`: *"You don't want to confirm every command — the model will run `ls` constantly. You also don't want to auto-approve `rm -rf`. The answer is an allowlist for read-only commands; ask for the rest."*

### Slide 28 — Observability code (2.5 min)
JSONL trajectories pay for themselves the first time something goes wrong. *"Build the replay tool early. You're going to spend more time reading trajectory logs than writing harness code."*

### Slide 29 — Metrics chart (2.5 min)
The chart shows what good monitoring looks like — success rate climbing, iteration count dropping, both moving the right direction. Right panel: the five metrics every harness should track. *"If you only track one, track success rate over N runs per task."*

### Slide 30 — Model routing pyramid (2 min)
*"You don't need Opus for everything. Summarization, classification, reranking — Haiku does these fine for 1/10th the cost. Treat your harness like a microservice architecture: the right model for each job."*

### Slide 31 — Evaluation (3 min)
The most under-invested area in most teams. Four pillars:
- Benchmark suite — *"build 10-50 tasks you care about. Run them on every change."*
- Multiple runs — *"agents are stochastic. Single-run results lie."*
- Diff comparisons — *"baseline vs experiment, same tasks, count regressions."*
- Qualitative review — *"read trajectories. Metrics miss things humans see in 30 seconds."*

### Slide 32 — Worked example trajectory (3 min)
Trace the trajectory step by step. *"This is what a working agent looks like in production. Read the test, run it, see the failure, fix the code, verify. The canonical loop."* Sets up the demo on slide 35.

### Slide 33 — Pitfalls (2 min)
Six things people do wrong. Pick two to tell stories about. Suggested:
- *"Vague descriptions" — I've seen tool names like `do_action` with descriptions like "performs an action." The model never used it.*
- *"Single-run evals" — I've watched a team celebrate a 5% improvement that disappeared on the next run.*

### Slide 34 — Production checklist (2 min)
Read the list. Tell the room: *"Screenshot this slide. If you can check seven of these eight, you're ahead of most production agents I've seen."*

### Slide 35 — Demo (3 min)
Live demo. Have a fallback recording cued up — laptops fail at conferences. Show:
1. The buggy `calculator.py` in your editor
2. Run the agent
3. Narrate as it reads, runs, fails, edits, verifies
Keep it short. The demo is to make it real, not to teach new content.

### Slide 36 — Resources (1.5 min)
Don't read all eight. Point at the QR code (if you add one to the GitHub URL). *"Everything from this tutorial — code, slides, the longer write-up — is in the repo."*

### Slide 37 — Takeaways (2 min)
Five things. Read each one. Pause briefly after each. This is the slide they'll photograph.

### Slide 38 — Q&A (rest of time)
Start with: *"I'll take questions for the next 10 minutes. There's no bad question. The worst-case outcome is I say 'I don't know' and that's fine."* Have 2-3 seeded questions ready in case the room is shy — friend in the audience or your own *"a question I get a lot is..."*.

---

## Demo Setup Checklist

Before the talk:

- [ ] Sandbox directory created with buggy `calculator.py` and `test_calculator.py`
- [ ] `ANTHROPIC_API_KEY` set in shell
- [ ] Terminal font bumped to 18pt minimum
- [ ] `coding_agent.py` script tested end-to-end in the last 24 hours
- [ ] Recording of a successful run saved locally as fallback
- [ ] Wifi tested at venue OR mobile hotspot ready
- [ ] Editor open in second window with the buggy file visible

If wifi fails mid-demo: cut to recording. *"In the interest of time I'll show you a recording of this from yesterday."* Nobody minds.

---

## Audience Q&A — Likely Questions

**"Should I use [LangChain / LlamaIndex / framework X] instead of building from scratch?"**
Honest answer: frameworks are fine for prototyping. For production, you usually end up reaching past them anyway. The patterns in this tutorial apply regardless of framework. If you only need to ship something fast, use a framework. If you need to debug it at 2am, write the loop yourself.

**"What model should I use?"**
Depends on the job. Opus for complex planning. Sonnet for solid agentic work at lower cost. Haiku for utilities (summarize, classify). Most production setups mix two or three.

**"How do you handle prompt injection?"**
Layered defenses. Compartmentalize agents that read untrusted content from agents that take actions. Sanitize where you can. Mark untrusted content explicitly in the prompt. Require human confirmation for high-stakes actions. No single defense is complete.

**"How big should the system prompt be?"**
Big enough to specify the workflow, small enough to leave room for context. A few hundred to a few thousand tokens is typical. Cache it.

**"What's MCP and should I care?"**
Model Context Protocol — standard way for tools/data sources to expose themselves to models. Useful if you're building reusable tools that multiple agents will share. Less critical if you're building one focused agent.

**"How do you test agents?"**
Benchmark suite of representative tasks with known good outcomes. Multiple runs per task because of stochasticity. Diff against baseline on every change. Read trajectories qualitatively. See slide 31.

**"My agent gets stuck in loops. What do I do?"**
Three causes, usually:
1. The model can't see why something failed (improve error messages — slide 17)
2. The model has tried similar approaches three times and won't pivot (add a system prompt rule: "if you've tried the same approach twice, stop and reconsider")
3. Genuinely impossible task (hard iteration cap — slide 9 / 24)

**"What about cost? This sounds expensive."**
Yes. A complex task might be $1-5. At scale that adds up. Prompt caching cuts it roughly in half. Model routing cuts more. Token budgets per session prevent runaways. See part 4.

---

## What to Cut If You're Running Long

In order of removal:

1. **Slide 25 (multi-agent)** — interesting but optional. Save 3 min.
2. **Slide 29 (metrics chart)** — slide 31 covers evaluation. Save 2.5 min.
3. **Slide 24 (extended thinking)** — niche feature. Save 2 min.
4. **Slide 22 (streaming)** — UX detail, can skip. Save 2 min.

Don't cut: 5, 7, 11, 15, 17, 27, 31, 32, 37. These carry the spine of the talk.
