"""
normalobjects_langchain.py - NormalObjects Creative Complaint Handler.

Author: Nnanyelugo Ahukannah
Lab:    Chaos agent: tools, lore, questionable judgment (Week 4, Day 3)

A LangChain tool-calling agent that answers complaints about the Upside Down by
consulting four themed "sources". The interesting part is not the joke - it is
that the agent chooses which tools to call, and in what order, entirely on its
own. This script therefore records every tool call it makes, so any sentence in
the final answer can be traced back to the tool output that produced it (or
shown to have no such support).

Built on the LangChain v1 agent API (`create_agent`). The lab page's import
block is written for LangChain 0.x and raises ImportError on 1.x - see
WALKTHROUGH.md / lab_proof.md for the evidence.

Run:
    python normalobjects_langchain.py                 # all sample complaints
    python normalobjects_langchain.py --seed 42       # reproducible chaos
    python normalobjects_langchain.py --query "..."   # one complaint, full trace
"""

from __future__ import annotations

import argparse
import os
import random
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# Shared Ironhack key store. Never a per-lab .env - see ~/.config/ironhack/.env.local (600).
load_dotenv(Path.home() / ".config/ironhack/.env.local")

MODEL = "gpt-4o-mini"

# ---------------------------------------------------------------------------
# Tool-call ledger
#
# The lab is graded on whether a reviewer can trace one answer back to tool
# output. The agent's own message history carries that trace, but the tools are
# partly random, so the ledger records what each call ACTUALLY returned at the
# moment it ran. Without this, a reviewer re-running a tool would see different
# text and could not confirm the answer was grounded.
# ---------------------------------------------------------------------------
LEDGER: list[dict[str, str]] = []


def _record(name: str, args: str, result: str) -> str:
    LEDGER.append({"tool": name, "args": args, "result": result})
    return result


# ---------------------------------------------------------------------------
# Step 2: the four creative tools
# ---------------------------------------------------------------------------

DEMOGORGON_RESPONSES = [
    "The Demogorgon shrieks in a register that loosens your fillings. Interpreted "
    "generously, it is willing to consider the complaint, but only on a Thursday.",
    "The Demogorgon flattens its face into a petal formation and emits what the "
    "Hawkins Lab manual classifies as 'a grievance of its own'. It blames the tenant.",
    "The Demogorgon declines to comment and instead eats the complaint form. This is "
    "recorded as a partial resolution.",
]

HAWKINS_RECORDS = {
    "portal": "Hawkins Records, file 7-A: interdimensional portals are load-bearing. "
    "Sealing one without a structural survey voids the building's warranty.",
    "monsters": "Hawkins Records, file 12-C: monsters are classified as long-term "
    "tenants. Eviction requires 30 days' notice, delivered in person.",
    "psychics": "Hawkins Records, file 3-B: psychic phenomena above 4 on the Brenner "
    "scale must be reported. Nosebleeds alone are not reportable.",
    "electricity": "Hawkins Records, file 22-F: unexplained electrical activity is "
    "usually communication. Check the alphabet on the wall before calling an electrician.",
}

PARTY_WISDOM = {
    "portal": "Mike says: we've done this before, and the answer is always that "
    "somebody has to go in. He would like it noted that it is never him.",
    "monsters": "Dustin says: it's not a monster, it's a stage. Name it, feed it, and "
    "reassess in a week. He is already drafting the taxonomy.",
    "psychics": "Lucas says: whatever Eleven tells you, double the nosebleed estimate "
    "and halve the confidence. Then get her a plate of eggos anyway.",
    "electricity": "Will says: it's not the wiring. He would rather not elaborate, and "
    "he is asking you to please stop turning the lights off.",
}

SPELL_TEMPLATES = [
    "Cast Vecna's Recompense on '{problem}': the problem is transferred to a parallel "
    "Hawkins where it is somebody else's Tuesday.",
    "Cast the Rite of Reasonable Expectations on '{problem}': the problem persists, but "
    "everyone involved becomes calmer about it.",
    "Cast Palace of the Mind on '{problem}': you gain perfect clarity on the problem and "
    "no ability whatsoever to act on it.",
    "Cast Eleven's Blunt Instrument on '{problem}': the problem is resolved decisively, "
    "along with the nearest three walls.",
]

CREATIVITY_MULTIPLIER = {"low": 1, "medium": 2, "high": 3}


@tool
def consult_demogorgon(complaint: str) -> str:
    """Consult the Demogorgon directly about a complaint concerning the Upside Down.

    Use for chaotic, non-authoritative colour on a grievance. The Demogorgon is not
    a reliable narrator and its answer varies between consultations.
    """
    return _record("consult_demogorgon", complaint, random.choice(DEMOGORGON_RESPONSES))


@tool
def check_hawkins_records(query: str) -> str:
    """Search the official Hawkins records for a documented ruling.

    This is the only authoritative source available. Covers portals, monsters,
    psychics and electricity. Returns a 'no record' message if nothing matches.
    """
    lowered = query.lower()
    for topic, record in HAWKINS_RECORDS.items():
        if topic in lowered:
            return _record("check_hawkins_records", query, record)
    return _record(
        "check_hawkins_records",
        query,
        "Hawkins Records: no file matches that query. Nothing is documented, which is "
        "not the same as nothing having happened.",
    )


@tool
def cast_interdimensional_spell(problem: str, creativity_level: str = "medium") -> str:
    """Cast one or more interdimensional spells at a problem.

    creativity_level accepts 'low', 'medium' or 'high' and controls how many
    spells are cast (1, 2 or 3). Spells are inventions, not records.
    """
    count = CREATIVITY_MULTIPLIER.get(creativity_level.lower(), 2)
    count = min(count, len(SPELL_TEMPLATES))
    chosen = random.sample(SPELL_TEMPLATES, count)
    result = "\n".join(spell.format(problem=problem) for spell in chosen)
    return _record("cast_interdimensional_spell", f"{problem!r}, {creativity_level!r}", result)


@tool
def gather_party_wisdom(question: str) -> str:
    """Ask the party (Mike, Dustin, Lucas, Will) what they would do.

    Opinion, not record. Covers portals, monsters, psychics and electricity, and
    falls back to a general huddle when the question matches no known topic.
    """
    lowered = question.lower()
    for topic, wisdom in PARTY_WISDOM.items():
        if topic in lowered:
            return _record("gather_party_wisdom", question, wisdom)
    return _record(
        "gather_party_wisdom",
        question,
        "The party huddles, argues for six minutes, and produces no consensus. Dustin "
        "would like you to know that the huddle itself was valuable.",
    )


TOOLS = [
    consult_demogorgon,
    check_hawkins_records,
    cast_interdimensional_spell,
    gather_party_wisdom,
]

# ---------------------------------------------------------------------------
# Step 3: the agent
#
# The system prompt deliberately encourages creative tool use (that is the lab's
# premise) while asking the agent to distinguish record from invention. That
# tension is the thing worth observing: it does not reliably hold the line.
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are the complaints desk for NormalObjects, a shop whose stock \
keeps being affected by the Upside Down.

Handle each complaint with imagination. Use whatever combination of your tools you \
think fits, in whatever order, and feel free to use several. Do not ask the customer \
follow-up questions - work with what you are given.

When you answer, say which source each part of your answer came from, and be clear \
about which parts are documented record and which are invention."""


def build_agent():
    if not os.getenv("OPENAI_API_KEY"):
        sys.exit("[fail] OPENAI_API_KEY not found in ~/.config/ironhack/.env.local")
    return create_agent(
        ChatOpenAI(model=MODEL, temperature=0.7),
        TOOLS,
        system_prompt=SYSTEM_PROMPT,
    )


# ---------------------------------------------------------------------------
# Step 4 / 5: run complaints and expose the trace
# ---------------------------------------------------------------------------

SAMPLE_COMPLAINTS = [
    "There is a portal in my airing cupboard and it is affecting the boiler pressure.",
    "The lights in my shop spell out words at night and it is upsetting the customers.",
    "Something with no face ate my inventory. Do I claim this on insurance?",
    "My nephew moved a van with his mind. Is that covered under the returns policy?",
]


def run_complaint(agent, complaint: str) -> dict:
    """Run one complaint and return the answer alongside its tool-call trace."""
    LEDGER.clear()
    result = agent.invoke({"messages": [{"role": "user", "content": complaint}]})
    messages = result["messages"]

    calls = []
    for message in messages:
        for call in getattr(message, "tool_calls", None) or []:
            calls.append({"tool": call["name"], "args": call["args"]})

    return {
        "complaint": complaint,
        "answer": messages[-1].content,
        "calls": calls,
        "ledger": list(LEDGER),
    }


def print_run(run: dict, *, verbose: bool) -> None:
    print("=" * 78)
    print(f"COMPLAINT: {run['complaint']}")
    print("-" * 78)

    if run["calls"]:
        print(f"TOOL CALLS ({len(run['calls'])}), in the order the agent chose them:")
        for i, call in enumerate(run["calls"], 1):
            print(f"  {i}. {call['tool']}({call['args']})")
    else:
        print("TOOL CALLS: none - the agent answered from the model alone.")

    if verbose and run["ledger"]:
        print("-" * 78)
        print("TOOL OUTPUT ACTUALLY RETURNED (the evidence the answer must rest on):")
        for entry in run["ledger"]:
            print(f"\n  [{entry['tool']}]")
            for line in entry["result"].splitlines():
                print(f"    {line}")

    print("-" * 78)
    print("FINAL ANSWER:")
    for line in run["answer"].splitlines():
        print(f"  {line}")
    print()


def summarise(runs: list[dict]) -> None:
    """Step 5: which tools does a free-choice agent actually reach for?"""
    print("=" * 78)
    print("STEP 5 - TOOL USAGE ANALYSIS")
    print("=" * 78)

    counts: dict[str, int] = {}
    for run in runs:
        for call in run["calls"]:
            counts[call["tool"]] = counts.get(call["tool"], 0) + 1

    total = sum(counts.values())
    print(f"{total} tool call(s) across {len(runs)} complaint(s)\n")
    for name in (t.name for t in TOOLS):
        n = counts.get(name, 0)
        bar = "#" * n
        print(f"  {name:<28} {n:>2}  {bar}")

    print("\nOrder chosen per complaint:")
    for run in runs:
        chain = " -> ".join(c["tool"] for c in run["calls"]) or "(no tools)"
        print(f"  {chain}")
        print(f"      {run['complaint'][:64]}...")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", help="run a single complaint instead of the samples")
    parser.add_argument(
        "--seed",
        type=int,
        help="seed random so the tool outputs are reproducible for a reviewer",
    )
    parser.add_argument(
        "--quiet", action="store_true", help="hide raw tool output, show calls only"
    )
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)
        print(f"[info] random seeded with {args.seed} - tool outputs are reproducible\n")

    agent = build_agent()
    complaints = [args.query] if args.query else SAMPLE_COMPLAINTS

    runs = []
    for complaint in complaints:
        run = run_complaint(agent, complaint)
        print_run(run, verbose=not args.quiet)
        runs.append(run)

    if len(runs) > 1:
        summarise(runs)


if __name__ == "__main__":
    main()
