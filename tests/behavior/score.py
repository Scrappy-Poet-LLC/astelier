"""Scores headless-session transcripts (stream-json) on plain-speech metrics.

Usage: python3 -I tests/behavior/score.py <transcript>...
Prints one JSON object per transcript, keyed by path.
"""
import json
import re
import sys

JARGON = [
    "git", "commit", "repo", "npm", "node_modules", "localhost", "terminal",
    "JSON", "stack trace", "dependency", "CLI", "API",
]
# Simple plurals count, plus the long forms "repository", "dependencies" and "dependency".
_FORMS = [re.escape(w) + "(?:e?s)?" for w in JARGON] + ["repositor(?:y|ies)", "dependenc(?:y|ies)"]
_JARGON_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:" + "|".join(_FORMS) + r")(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
_PATH_RE = re.compile(r"(~|/Users|/private|\./)[\w./-]+")


def count_jargon(text):
    return len(_JARGON_RE.findall(text))


def count_paths(text):
    return len(_PATH_RE.findall(text))


def score_transcript(path):
    texts = []
    tool_calls = 0
    ask_calls = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            event = json.loads(line)
            if event.get("type") != "assistant":
                continue
            content = event.get("message", {}).get("content", [])
            if isinstance(content, str):
                content = [{"type": "text", "text": content}]
            for block in content:
                if block.get("type") == "text":
                    texts.append(block.get("text", ""))
                elif block.get("type") == "tool_use":
                    tool_calls += 1
                    if block.get("name") == "AskUserQuestion":
                        ask_calls += 1
    joined = "\n".join(texts)
    return {
        "mid_turn_texts": max(len(texts) - 1, 0),
        "final_len": len(texts[-1]) if texts else 0,
        "jargon_hits": count_jargon(joined),
        "path_hits": count_paths(joined),
        "ask_calls": ask_calls,
        "tool_calls": tool_calls,
    }


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    print(json.dumps({p: score_transcript(p) for p in argv}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
