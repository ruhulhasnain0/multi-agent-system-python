# 3 AI Agents, One Team — Multi-Agent System in Python

Companion code for the AI with Hasnain video (Long #20):
"3 AI Agents Ek Team Ki Tarah — Multi-Agent System Python Me Banao"

Three roles work as a team:
- **Researcher** — reads `notes.txt`, finds top keywords and key points
- **Writer** — drafts a short post from the Researcher's key points only
- **Reviewer** — checks keywords, word count and banned claims; sends
  the draft back for revision when a check fails

## Offline test (no API key, no internet, no installs)

Python 3.11 or newer. Standard library only.

```bash
python multi_agent.py
```

Verified run (19 Dec 2026, Python 3.12.3) — see `run-output.txt`:
the first draft scored 3/4 (38 words, below the 40-word minimum), the
Writer revised it, and the second check passed 4/4 APPROVED (52 words,
keywords 5/5). This offline mode is a pipeline/handoff test with small
Python functions per role — it is **not** a live LLM run.

## Live team with CrewAI (your own API key)

```bash
pip install crewai
export OPENAI_API_KEY=<redacted>
python multi_agent.py --live
```

The same three roles become CrewAI agents (role, goal, backstory) with
three tasks and a sequential crew (`Process.sequential`). The live path
was syntax-checked but not run for the video, because it needs your own
API key. Live runs cost whatever your provider charges — check their
pricing page, start with a small task, and keep your key in an
environment variable, never inside the code.
