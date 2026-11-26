"""Turn raw logs into a compact, de-duplicated set of error signals."""
import re
from collections import Counter
from dataclasses import dataclass
from typing import List, Tuple

SIGNAL = re.compile(
    r"error|fatal|exception|fail|timeout|timed out|refused|denied|oom|out of memory|"
    r"killed|critical|panic|unavailable|exhaust|expire|lag|no space|\b5\d\d\b|"
    r"throttl|unreachable|nxdomain|saturat|leak|slow",
    re.I,
)
TOKEN = re.compile(r"[A-Za-z][A-Za-z_]{2,}|5xx")


@dataclass
class Signals:
    query: str
    top_lines: List[Tuple[str, int]]
    error_count: int
    total_lines: int


def normalize(line: str) -> str:
    line = re.sub(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?Z?", " ", line)
    line = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<id>", line)
    line = re.sub(r"\b\d{1,3}(\.\d{1,3}){3}(:\d+)?\b", "<ip>", line)
    line = re.sub(r"\b0x[0-9a-fA-F]+\b", "<hex>", line)
    line = re.sub(r"\b5\d\d\b", "5xx", line)
    line = re.sub(r"\d+", "<n>", line)
    return re.sub(r"\s+", " ", line).strip()


def extract_signals(logs: str, max_lines: int = 5) -> Signals:
    lines = [l for l in logs.splitlines() if l.strip()]
    matched = [l for l in lines if SIGNAL.search(l)] or lines[-50:]
    counts = Counter(normalize(l) for l in matched)
    top = counts.most_common(max_lines)
    words = []
    for line, _ in top:
        words.extend(TOKEN.findall(line))
    return Signals(
        query=" ".join(words),
        top_lines=top,
        error_count=len(matched),
        total_lines=len(lines),
    )
