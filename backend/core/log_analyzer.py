"""Parse runtime logs pasted in chat and correlate with code defects."""
import re
from typing import List, Dict, Tuple


LOG_LINE = re.compile(
    r'^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d+\s+-\s+(INFO|WARNING|ERROR|DEBUG|CRITICAL)\s+-\s+(.+)$',
    re.MULTILINE,
)

BUG_MARKERS = (
    (r'1\s*-\s*cosine_similarity', 'app.py', 'Inverted similarity formula'),
    (r'INTENTIONAL\s+BUG', 'app.py', 'Marked intentional defect'),
    (r"round\(result\['score'\]\)", 'app.py', 'Rounded QA confidence score'),
)


def contains_runtime_logs(text: str) -> bool:
    if LOG_LINE.search(text):
        return True
    markers = ('WARNING -', 'ERROR -', 'INFO -', 'BUGGED', 'SIMILARITY_CHECK', 'Traceback')
    return sum(1 for m in markers if m in text) >= 2


def extract_log_alerts(text: str) -> List[Dict]:
    alerts = []
    for match in LOG_LINE.finditer(text):
        level, message = match.group(1), match.group(2).strip()
        if level in ('WARNING', 'ERROR', 'CRITICAL') or 'BUGGED' in message.upper():
            alerts.append({'level': level, 'message': message})

    # Non-standard lines users paste
    for line in text.splitlines():
        upper = line.upper()
        if 'BUGGED' in upper and line not in [a['message'] for a in alerts]:
            alerts.append({'level': 'WARNING', 'message': line.strip()})

    return alerts


def detect_similarity_anomaly(log_text: str) -> List[str]:
    """Detect impossible similarity results from pasted logs."""
    findings = []
    if 'BUGGED' in log_text.upper() and 'Similarity Score = 0' in log_text:
        findings.append(
            'Identical sentences produced similarity **0.0** — expected ~1.0. '
            'This indicates an inverted or broken similarity formula.'
        )
    if re.search(r'Sentence 1:\s*(\S+).*Sentence 2:\s*(\S+)', log_text, re.DOTALL):
        m = re.search(r'Sentence 1:\s*(.+?)\s*\n.*?Sentence 2:\s*(.+?)\s*\n', log_text, re.DOTALL)
        if m and m.group(1).strip() == m.group(2).strip() and '0.0' in log_text:
            word = m.group(1).strip()
            findings.append(
                f'Both sentences are identical (`{word}`) but similarity scored 0.0 — definite bug.'
            )
    return findings


def scan_chunks_for_bugs(chunks) -> List[Dict]:
    """Scan indexed code chunks for known defect patterns."""
    hits = []
    seen = set()
    for chunk in chunks:
        content = getattr(chunk, 'content', '') or (chunk.get('content', '') if isinstance(chunk, dict) else '')
        path = getattr(chunk, 'file_path', '') or (chunk.get('file_path', '') if isinstance(chunk, dict) else '')
        start = getattr(chunk, 'start_line', '?') if not isinstance(chunk, dict) else chunk.get('start_line', '?')
        end = getattr(chunk, 'end_line', '?') if not isinstance(chunk, dict) else chunk.get('end_line', '?')
        for pattern, likely_file, title in BUG_MARKERS:
            if re.search(pattern, content, re.IGNORECASE):
                key = (path, pattern)
                if key in seen:
                    continue
                seen.add(key)
                snippet = _extract_snippet(content, pattern)
                hits.append({
                    'file_path': path,
                    'title': title,
                    'pattern': pattern,
                    'lines': f"{start}-{end}",
                    'snippet': snippet,
                })
    return hits


def _extract_snippet(content: str, pattern: str, context: int = 3) -> str:
    lines = content.splitlines()
    for i, line in enumerate(lines):
        if re.search(pattern, line, re.IGNORECASE):
            start = max(0, i - context)
            end = min(len(lines), i + context + 1)
            return '\n'.join(lines[start:end])
    return content[:400]


def build_log_analysis_context(
    user_message: str,
    code_chunks: List[Dict],
    indexed_chunks,
) -> str:
    parts = ['\n--- Runtime Logs Pasted by User ---']
    parts.append(user_message[:8000])

    alerts = extract_log_alerts(user_message)
    if alerts:
        parts.append('\n--- Extracted Log Alerts ---')
        for a in alerts:
            parts.append(f"[{a['level']}] {a['message']}")

    anomalies = detect_similarity_anomaly(user_message)
    if anomalies:
        parts.append('\n--- Detected Anomalies ---')
        parts.extend(f'- {x}' for x in anomalies)

    bugs = scan_chunks_for_bugs(indexed_chunks)
    if bugs:
        parts.append('\n--- Matching Code Defects in Repository ---')
        for b in bugs:
            parts.append(
                f"\n**{b['title']}** in `{b['file_path']}` (lines {b['lines']})\n"
                f"```python\n{b['snippet']}\n```"
            )

    return '\n'.join(parts)
