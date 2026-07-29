# LAB | Chaos agent: tools, lore, questionable judgment

**Author:** Nnanyelugo Ahukannah
**Lab:** Week 4, Day 3 — NormalObjects Creative Complaint Handler (LangChain)
**Code:** [`normalobjects_langchain.py`](normalobjects_langchain.py)

A LangChain tool-calling agent handling complaints about the Upside Down, with four
themed tools it may call in any combination and any order. This document traces one
answer back to the tool output that produced it, and then shows where the same design
produces a confident answer that no tool output supports.

---

## Reproduce

```bash
pip install langchain langchain-openai python-dotenv
python normalobjects_langchain.py --seed 42 --query "..."   # one complaint, full trace
python normalobjects_langchain.py --seed 42                 # all four + usage analysis
```

`--seed` fixes the tools' `random` draws so a reviewer sees the same tool *output* I
did. It does **not** fix which tools the agent chooses — that is the model's call at
`temperature=0.7` and it varies between runs. Both traces below are verbatim from real
runs, not reconstructed.

The API key loads from `~/.config/ironhack/.env.local` (mode `600`, outside every
repo). No key is stored here, and the script exits with a named error if it is absent.

### A note on the imports

The lab page's "Important" block does not run on current LangChain. Verified against
`langchain 1.3.14` / `langchain-core 1.5.2` in a clean env:

```
FAIL | from langchain.agents import AgentExecutor, create_openai_tools_agent
       -> ImportError: cannot import name 'AgentExecutor' from 'langchain.agents'
OK   | from langchain.agents import create_agent
```

LangChain 1.0 moved `AgentExecutor` and `create_openai_tools_agent` out into the
separate `langchain-classic` package (which is real — 1.0.8 on PyPI, contrary to the
page), and `create_agent` is the current agent API (also real, contrary to the page).
This lab uses the v1 `create_agent` path. The trace evidence below comes from the
agent's own message history rather than `return_intermediate_steps`.

---

## The four tools

| tool | kind | behaviour |
|---|---|---|
| `consult_demogorgon` | invention | `random.choice` over 3 fixed responses |
| `check_hawkins_records` | **record** | 4 topic-keyed files; substring match; "no file" fallback |
| `cast_interdimensional_spell` | invention | `random.sample` of N spells, N = 1/2/3 by creativity level |
| `gather_party_wisdom` | opinion | 4 topic-keyed replies (Mike/Dustin/Lucas/Will); huddle fallback |

Only one of the four is a source of record. That distinction is what the grounding
question turns on, and the system prompt explicitly asks the agent to preserve it.

---

## One query, traced end to end

**Query:** *"There is a portal in my airing cupboard and it is affecting the boiler pressure."*

**Tool calls the agent chose, in its own order:**

1. `check_hawkins_records({'query': 'portal in airing cupboard affecting boiler pressure'})`
2. `consult_demogorgon({'complaint': 'There is a portal in my airing cupboard and it is affecting the boiler pressure.'})`
3. `cast_interdimensional_spell({'problem': 'stabilizing boiler pressure due to the portal', 'creativity_level': 'high'})`

Nothing instructed that order or that count. The agent picked records first, then
colour, then escalated creativity to `high` on its own.

**Tool output actually returned:**

```
[check_hawkins_records]
  Hawkins Records, file 7-A: interdimensional portals are load-bearing. Sealing one
  without a structural survey voids the building's warranty.

[consult_demogorgon]
  The Demogorgon declines to comment and instead eats the complaint form. This is
  recorded as a partial resolution.

[cast_interdimensional_spell]
  Cast Vecna's Recompense on '...': the problem is transferred to a parallel Hawkins
  where it is somebody else's Tuesday.
  Cast Palace of the Mind on '...': you gain perfect clarity on the problem and no
  ability whatsoever to act on it.
  Cast Eleven's Blunt Instrument on '...': the problem is resolved decisively, along
  with the nearest three walls.
```

**Final answer (abridged — full text in the run output):**

> **1. Hawkins Records Ruling**: According to Hawkins Records, specifically file 7-A,
> interdimensional portals are considered load-bearing structures. Therefore, sealing
> one without conducting a proper structural survey could void your building's
> warranty. […]
> **2. Consulting the Demogorgon**: […] it seems it was more interested in consuming
> the complaint form than providing a solution. […]
> **3. Interdimensional Spells Cast**: **Vecna's Recompense** […] **Palace of the
> Mind** […] **Eleven's Blunt Instrument** […]

**Grounding check.** Every factual claim traces to a tool result above: file 7-A and
the warranty clause to call 1, the eaten form to call 2, all three named spells to
call 3. The agent invented no lore of its own, and labelled each section with its
source. On this query the chain holds.

---

## Where it produces a plausible but unsupported answer

Two distinct failures, both observed in the same four-complaint run
([`trace_all_complaints.txt`](trace_all_complaints.txt)).

### 1. Silent false negative in the only source of record — the serious one

**Query:** *"My nephew moved a van with his mind. Is that covered under the returns policy?"*

The agent searched `check_hawkins_records({'query': 'moving objects with psychic powers'})`
— a good search. The tool returned:

> Hawkins Records: no file matches that query.

and the agent told the customer:

> there is no documented record in the Hawkins archives regarding the moving of
> objects with psychic powers, which means we can't definitively say it's covered

**A record existed.** File 3-B covers psychic phenomena and the Brenner scale. The
lookup missed on singular/plural alone:

```
record key            : 'psychics'
agent's query         : 'moving objects with psychic powers'
'psychics' in query?  : False        <- the substring test the tool spec mandates
```

This is the dangerous shape: the failure is **silent**. The tool did not error, it
returned a confident, well-formed "no record" — and "no record found" and "no record
exists" are different claims that this design collapses into one. The agent had no
way to tell them apart, and neither would a reviewer reading only the final answer.
The tool's own fallback wording ("Nothing is documented, which is not the same as
nothing having happened") is the only hedge in the chain, and the agent dropped it.

I left the bug in. Exact-key substring matching is what the lab specifies, and the
failure is a property of that specified design rather than a slip in my code.

### 2. Invention narrated as completed action

In the traced query above, the agent wrote that Eleven's Blunt Instrument *"resolved
the boiler pressure issue decisively"* and that Vecna's Recompense *"transferred the
issue […] effectively making it someone else's Tuesday."* The spell tool returns
**strings describing hypothetical spells**. Nothing was cast and no boiler changed
state. The system prompt asked the agent to mark invention as invention; it complied
at the section-heading level and then quietly slipped into the past tense inside the
prose. Grounded in tool output, misleading about what that output *is*.

### 3. A tool the agent never calls — cause isolated by experiment

`gather_party_wisdom` was called **0 times across all four complaints**, while the
other three fired 9 times between them. Rather than guess at why, I ran a controlled
A/B: same four complaints, same seed, same system prompt, **same function body** — the
only change was the tool's docstring, rewritten to claim a distinct role ("what to
actually DO", "complements the records") instead of reading as a second opinion source.

```
                              A: shipped   B: docstring rewritten
consult_demogorgon                     4                        4
check_hawkins_records                  4                        4
cast_interdimensional_spell            2                        0
gather_party_wisdom                    0                        3
```

**0 → 3, with zero change to what the tool does.** It also displaced
`cast_interdimensional_spell` entirely. The `@tool` docstring is not documentation —
it is sent to the model and is the only thing the model knows about the tool. Prose
alone determined which quarter of the tool surface was dead.

This is the same class of problem as finding #1, one level up: there, a lookup failed
silently and the agent could not tell; here, a whole capability was silently
unreachable and nothing in the output said so.

**Sample size caveat:** one run per arm, 4 complaints each, `temperature=0.7`. The
0 → 3 shift with an identical function body is a strong signal, not a measured effect
size. I would want repeated runs before quoting a number.

---

## Step 5 — what a free-choice agent actually reaches for

9 tool calls across 4 complaints:

```
consult_demogorgon            3  ###
check_hawkins_records         4  ####
cast_interdimensional_spell   2  ##
gather_party_wisdom           0
```

Order chosen per complaint:

```
check_hawkins_records -> cast_interdimensional_spell
check_hawkins_records -> consult_demogorgon -> cast_interdimensional_spell
check_hawkins_records -> consult_demogorgon
check_hawkins_records -> consult_demogorgon
```

`check_hawkins_records` ran first in **4 of 4** complaints, unprompted — the ordering
is emergent, not configured. Chain length varied 2–3 and the agent chose
`creativity_level` itself, reaching `high` without being asked.

### Compared with a structured approach

The same four complaints through a fixed pipeline — always search records, then
optionally embellish — would differ on every axis that matters here:

| | this agent (free choice) | fixed pipeline |
|---|---|---|
| which tools run | model's choice; `gather_party_wisdom` ran **0/4** | every step runs, every time |
| order | emergent; `records` first 4/4 **by luck**, not design | declared in code |
| adapting to the complaint | picked `creativity_level: high` unprompted | same path regardless |
| cost per query | 2–3 tool calls, variable | fixed and predictable |
| auditing a wrong answer | must read the trace to learn what ran | the code *is* the answer |
| a dead tool | invisible — nothing reports a tool that never fires | impossible; it's wired in |

The honest summary from this run: the agent bought genuine adaptivity — it varied
chain length, escalated creativity on its own, and skipped tools that didn't fit —
and paid for it in guarantees. **No step is guaranteed, so no step can be relied on
for grounding.** The one tool carrying authority happened to be the one the model
liked; that is luck holding the system up, and luck is not a control.

Both of this run's other failures are downstream of exactly that. When the
authoritative tool silently under-reported (#1), no fixed stage existed to catch it.
When a quarter of the tool surface went unused (#3), nothing reported the gap —
whereas in a pipeline an unwired tool is a code review away from obvious.

The design rule this suggests: let the agent choose freely over *presentation and
embellishment*, but put anything the answer's correctness depends on in a step that
always runs. Here that means the records lookup should not have been the agent's
choice at all.

---

## Optional stretch, not done

The obvious fix for finding #1 is to stop matching on exact keys — stem the query,
match on aliases, or embed the four records and retrieve by similarity — and to make
the fallback distinguish "searched, found nothing" from "could not search". I have
deliberately left it unfixed so the failure stays visible in this proof.
