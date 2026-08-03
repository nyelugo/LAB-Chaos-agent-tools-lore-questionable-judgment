# LAB | Chaos agent: tools, lore, questionable judgment

A LangChain tool-calling agent handling complaints about the Upside Down, with four themed tools it
may call in any combination and any order — Ironhack AI Consulting Bootcamp, Week 4 Day 3.

**Author:** Nnanyelugo Ahukannah

## Start here

**[`lab_proof.md`](lab_proof.md)** — the reviewer's entry point. One answer traced back to the tool
output that produced it, and then the same design producing a confident answer that no tool output
supports.

## Files

| File | Role |
|---|---|
| [`lab_proof.md`](lab_proof.md) | **Entry point.** Proof of learning. |
| [`normalobjects_langchain.py`](normalobjects_langchain.py) | The agent: four tools, the tool-call ledger, the traced run. |
| [`normalobjects_langchain.ipynb`](normalobjects_langchain.ipynb) | Executed notebook, outputs embedded. |
| [`trace_all_complaints.txt`](trace_all_complaints.txt) | Captured output of the run quoted in the proof. |

## Running it

```bash
pip install -r requirements.txt
python normalobjects_langchain.py                 # all sample complaints
python normalobjects_langchain.py --seed 42       # reproducible tool output
python normalobjects_langchain.py --query "..."   # one complaint, full trace
```

Or double-click `run_lab.command` on macOS (`run_lab.bat` on Windows).

API keys load from `~/.config/ironhack/.env.local` and are never stored in this repo.

## Two things worth knowing

**Built on the LangChain v1 agent API (`create_agent`).** The lab page's own import block is written
for LangChain 0.x and raises `ImportError` on 1.x — the evidence is in `lab_proof.md`. `requirements.txt`
deliberately omits `langchain-classic` for the same reason.

**The tools are partly random, which is why there is a ledger.** The agent's message history shows
which tools it called, but re-running a tool later returns different text — so a reviewer could not
confirm the answer was grounded. The ledger records what each call actually returned at the moment it
ran.

## Sequel

Week 5 rebuilt this same domain as a LangGraph state machine, inverting the control model — the path
is fixed and the model only fills in each step:
[LAB-Chaos-agent-tools-lore-less-questionable-judgments](https://github.com/nyelugo/LAB-Chaos-agent-tools-lore-less-questionable-judgments).
