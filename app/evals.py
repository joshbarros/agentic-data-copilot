import re
import sys

from . import agent

CASES = [
    {"q": "How many repositories are in the warehouse?", "tool": "query_warehouse", "check": lambda a: bool(re.search(r"\d{2,4}", a))},
    {"q": "Which language has the most repositories?", "tool": "query_warehouse", "check": lambda a: bool(a.strip())},
    {"q": "What does the Snowflake project demonstrate?", "tool": "search_docs", "check": lambda a: any(k in a.lower() for k in ["stream", "task", "time travel", "clone"])},
    {"q": "What does the Databricks project show?", "tool": "search_docs", "check": lambda a: any(k in a.lower() for k in ["delta", "medallion", "merge", "bronze"])},
    {"q": "How many paid orders are in the revenue mart?", "tool": "query_warehouse", "check": lambda a: bool(re.search(r"\d", a))},
    {"q": "Explain the evals and guardrails approach.", "tool": "search_docs", "check": lambda a: any(k in a.lower() for k in ["ground", "pii", "injection", "refus"])},
]


def main():
    passed = 0
    tokens = 0
    for c in CASES:
        ans, tr = agent.run([{"role": "user", "content": c["q"]}])
        tools = [t["name"] for t in tr.get("tools", [])]
        ok = (c["tool"] in tools) and c["check"](ans)
        tokens += tr.get("tokens", 0)
        passed += 1 if ok else 0
        print(("PASS" if ok else "FAIL"), c["q"], "| tools:", tools)
    n = len(CASES)
    print(f"\nEval pass rate: {passed}/{n} ({100 * passed // n}%)  tokens={tokens}")
    if passed < n * 0.7:
        sys.exit(1)


if __name__ == "__main__":
    main()
