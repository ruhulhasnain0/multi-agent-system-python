#!/usr/bin/env python3
"""3-agent team in Python: Researcher -> Writer -> Reviewer.

Offline mode (default, no API key, no internet):
    python multi_agent.py
The three roles run as small, honest Python functions so you can see the
handoff between agents. The Researcher really reads notes.txt and counts
keywords, the Writer really drafts from the Researcher's key points, and
the Reviewer really checks the draft. This is a pipeline test, not a
live LLM run.

Live mode (your own API key, CrewAI):
    pip install crewai
    export OPENAI_API_KEY=<redacted>
    python multi_agent.py --live
The same three roles become CrewAI agents with role/goal/backstory,
three tasks, and a sequential crew. Live runs cost whatever your
provider charges. Never put your key inside the code.
"""
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
STOPWORDS = {
    "a", "an", "and", "the", "with", "from", "then", "when", "one",
    "more", "never", "you", "your", "it", "its", "to", "of", "in",
    "on", "for", "is", "are", "be", "or", "at", "by", "this", "that",
}
BANNED_CLAIMS = ["guaranteed", "100%", "miracle", "overnight"]


# ---------------- Agent 1: Researcher ----------------
def researcher(notes_path):
    """Read the notes, find the most-used keywords and the key sentences."""
    with open(notes_path, encoding="utf-8") as f:
        text = f.read().strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    words = [w for w in re.findall(r"[a-z]+", text.lower())
             if w not in STOPWORDS and len(w) > 2]
    keywords = [word for word, _ in Counter(words).most_common(5)]
    key_points = []
    for sentence in sentences:
        hits = sum(1 for k in keywords if k in sentence.lower())
        if hits >= 2:
            key_points.append(sentence)
    return {"keywords": keywords, "key_points": key_points[:4],
            "sentence_count": len(sentences)}


# ---------------- Agent 2: Writer ----------------
def writer(research, topic):
    """Draft a short post using only the Researcher's key points."""
    lines = [f"Why {topic} matters", ""]
    for point in research["key_points"]:
        lines.append(f"- {point}")
    lines.append("")
    lines.append("Start small, test with real questions, and keep a human in charge.")
    return "\n".join(lines)


# ---------------- Agent 3: Reviewer ----------------
def reviewer(draft, research):
    """Check the draft: keywords present, length sane, no banned claims."""
    lower = draft.lower()
    checks = []
    found = [k for k in research["keywords"] if k in lower]
    checks.append((f"Keywords used: {len(found)}/{len(research['keywords'])}",
                   len(found) >= 3))
    word_count = len(draft.split())
    checks.append((f"Word count in range 40-120: {word_count}",
                   40 <= word_count <= 120))
    banned = [b for b in BANNED_CLAIMS if b in lower]
    checks.append((f"No banned claims found: {len(banned) == 0}",
                   len(banned) == 0))
    checks.append(("Human-in-charge line present",
                   "human" in lower))
    score = sum(1 for _, ok in checks if ok)
    return checks, score


def writer_revise(draft, checks):
    """Writer fixes what the Reviewer flagged (here: draft too short)."""
    failed = [label for label, ok in checks if not ok]
    if any("Word count" in label for label in failed):
        draft += ("\nFast replies help customers, and clear limits keep "
                  "the business safe and in control.")
    return draft


def run_offline():
    topic = "AI receptionists for small businesses"
    print("== AGENT 1: RESEARCHER ==")
    research = researcher(os.path.join(HERE, "notes.txt"))
    print(f"Notes sentences read: {research['sentence_count']}")
    print(f"Top keywords: {', '.join(research['keywords'])}")
    print(f"Key points handed to Writer: {len(research['key_points'])}")
    for point in research["key_points"]:
        print(f"  * {point}")

    print("\n== AGENT 2: WRITER ==")
    draft = writer(research, topic)
    print(draft)

    print("\n== AGENT 3: REVIEWER ==")
    checks, score = reviewer(draft, research)
    for label, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    verdict = "APPROVED" if score == len(checks) else "NEEDS REVISION"
    print(f"Reviewer score: {score}/{len(checks)} - {verdict}")

    if verdict == "NEEDS REVISION":
        print("\n== WRITER REVISES (Reviewer feedback) ==")
        draft = writer_revise(draft, checks)
        print(draft)
        print("\n== AGENT 3: REVIEWER (second check) ==")
        checks, score = reviewer(draft, research)
        for label, ok in checks:
            print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
        verdict = "APPROVED" if score == len(checks) else "NEEDS REVISION"
        print(f"Reviewer score: {score}/{len(checks)} - {verdict}")
    return 0 if verdict == "APPROVED" else 1


def run_live():
    """Same team as real CrewAI agents. Needs: pip install crewai + API key."""
    if not os.environ.get("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in your environment first (never in code).")
        return 1
    from crewai import Agent, Crew, Process, Task

    researcher_agent = Agent(
        role="Researcher",
        goal="Find the key points about AI receptionists for small businesses",
        backstory="You collect facts and hand over clean key points only.",
    )
    writer_agent = Agent(
        role="Writer",
        goal="Write a short, clear post from the researcher's key points",
        backstory="You write simply and never invent numbers or promises.",
    )
    reviewer_agent = Agent(
        role="Reviewer",
        goal="Check the draft for invented claims and unclear lines",
        backstory="You are strict: every claim must come from the research.",
    )
    research_task = Task(
        description="List 4 key points about AI receptionists for small businesses.",
        expected_output="A bullet list of 4 key points.",
        agent=researcher_agent,
    )
    writing_task = Task(
        description="Write a short post using only the research key points.",
        expected_output="A post of 80-120 words.",
        agent=writer_agent,
        context=[research_task],
    )
    review_task = Task(
        description="Review the post. Flag any invented claim or promise.",
        expected_output="PASS or NEEDS REVISION, with one line of reasons.",
        agent=reviewer_agent,
        context=[writing_task],
    )
    crew = Crew(
        agents=[researcher_agent, writer_agent, reviewer_agent],
        tasks=[research_task, writing_task, review_task],
        process=Process.sequential,
        verbose=True,
    )
    print(crew.kickoff())
    return 0


if __name__ == "__main__":
    sys.exit(run_live() if "--live" in sys.argv else run_offline())
