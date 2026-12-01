from __future__ import annotations

import hashlib
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    _HAS_SKLEARN_NLP = True
except (ImportError, OSError):
    _HAS_SKLEARN_NLP = False

from app.core.security import sanitize_text

_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_HEX_RE = re.compile(r"\b0x[0-9a-fA-F]+\b")
_PID_RE = re.compile(r"\b(?:pid|PID)[=:\s]+\d+\b")
_PATH_RE = re.compile(r"(?:[A-Za-z]:\\[^\s]+|/(?:var|tmp|home|mnt|opt|usr|etc)/[^\s]+)")
_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")


def _pure_tfidf_similarity_matrix(texts: list[str]) -> np.ndarray:
    """Pure-NumPy unigram+bigram TF-IDF cosine similarity fallback when sklearn DLLs are unavailable."""
    tokenized: list[list[str]] = []
    df: Counter[str] = Counter()
    for text in texts:
        unigrams = re.findall(r"[a-z0-9_<>]+", text.lower())
        bigrams = [f"{unigrams[i]} {unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
        terms = unigrams + bigrams
        tokenized.append(terms)
        for unique_t in set(terms):
            df[unique_t] += 1

    vocab = {term: idx for idx, term in enumerate(sorted(df.keys()))}
    n_docs = len(texts)
    if not vocab:
        return np.eye(n_docs, dtype=float)

    mat = np.zeros((n_docs, len(vocab)), dtype=float)
    for row_idx, terms in enumerate(tokenized):
        counts = Counter(terms)
        for term, cnt in counts.items():
            col_idx = vocab[term]
            idf = math.log((1.0 + n_docs) / (1.0 + df[term])) + 1.0
            mat[row_idx, col_idx] = float(cnt) * idf

    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0.0, 1.0, norms)
    normed = mat / norms
    return normed @ normed.T

CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("memory_pressure", ("oom", "out of memory", "memory", "swap", "page allocation", "rss", "heap", "leak")),
    ("disk_io", ("iowait", "nvme", "disk", "inode", "no space", "nfs", "latency", "write queue", "fsync")),
    ("thermal_throttle", ("thermal", "throttle", "temperature", "overheat", "celsius", "fan", "acpi")),
    ("network_timeout", ("timeout", "packet", "link down", "dns", "unreachable", "socket", "retransmit", "nas")),
    ("service_restart", ("systemd", "daemon", "service", "restarted", "flexnet", "dockerd", "unit failed")),
    ("process_hang", ("blocked for more than", "hung_task", "unresponsive", "deadlock", "stuck")),
    ("auth_lockout", ("authentication", "denied", "token", "license checkout")),
]


@dataclass
class ParsedLogResult:
    raw_message: str
    normalized_template: str
    severity: str
    category: str
    cluster_id: str
    keywords: list[str]


def normalize_log_message(raw_message: str) -> str:
    """Redact volatile identifiers (IPs, PIDs, paths, numbers) into structural log templates."""
    cleaned = sanitize_text(raw_message, max_length=800)
    cleaned = _IP_RE.sub("<IP>", cleaned)
    cleaned = _HEX_RE.sub("<HEX>", cleaned)
    cleaned = _PID_RE.sub("pid=<PID>", cleaned)
    cleaned = _PATH_RE.sub("<PATH>", cleaned)
    cleaned = _NUM_RE.sub("<NUM>", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def infer_severity(message: str, explicit_severity: str | None = None) -> str:
    if explicit_severity in {"info", "warning", "error", "critical"}:
        return explicit_severity
    low = message.lower()
    if any(k in low for k in ("critical", "panic", "oom-killer", "out of memory", "fatal", "emergency")):
        return "critical"
    if any(k in low for k in ("error", "failed", "timeout", "unreachable", "corrupt")):
        return "error"
    if any(k in low for k in ("warn", "throttle", "degraded", "high", "pressure", "retry", "spike", "congestion", "exceeded", "risk")):
        return "warning"
    return "info"


def categorize_log(message: str) -> tuple[str, list[str]]:
    low = message.lower()
    matched_keywords: list[str] = []
    best_cat = "system_normal"
    best_hits = 0

    for category, terms in CATEGORY_RULES:
        hits = [term for term in terms if term in low]
        if len(hits) > best_hits:
            best_hits = len(hits)
            best_cat = category
            matched_keywords = hits

    if not matched_keywords:
        tokens = [
            tok for tok in re.findall(r"[a-zA-Z]{4,}", low)
            if tok not in {"from", "with", "that", "this", "have", "been", "info", "host"}
        ]
        matched_keywords = list(dict.fromkeys(tokens))[:4]
    return best_cat, matched_keywords[:6]


def parse_log_entries(entries: list[dict[str, Any]]) -> tuple[list[ParsedLogResult], dict[str, Any]]:
    """
    Parse, normalize, categorize, and cluster a batch of log entries using local TF-IDF similarity.
    Returns parsed per-entry objects plus plain-language cluster summaries.
    """
    if not entries:
        return [], {"total_logs": 0, "clusters": [], "plain_language_summary": "No log events recorded in window."}

    templates: list[str] = []
    interim: list[dict[str, Any]] = []
    for item in entries:
        raw = sanitize_text(str(item.get("raw_message", "")), max_length=800)
        template = normalize_log_message(raw)
        severity = infer_severity(raw, item.get("severity"))
        category, keywords = categorize_log(raw)
        templates.append(template)
        interim.append(
            {
                "raw": raw,
                "template": template,
                "severity": severity,
                "category": category,
                "keywords": keywords,
            }
        )

    # Group similar normalized templates using TF-IDF cosine similarity (threshold 0.72)
    unique_templates = list(dict.fromkeys(templates))
    template_to_cluster: dict[str, str] = {}

    if len(unique_templates) >= 2:
        if _HAS_SKLEARN_NLP:
            vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
            matrix = vec.fit_transform(unique_templates)
            sim_matrix = cosine_similarity(matrix)
        else:
            sim_matrix = _pure_tfidf_similarity_matrix(unique_templates)

        assigned: dict[int, str] = {}
        for i, tmpl in enumerate(unique_templates):
            if i in assigned:
                continue
            digest = hashlib.sha1(tmpl.encode("utf-8")).hexdigest()[:8]
            cid = f"cluster-{digest}"
            assigned[i] = cid
            for j in range(i + 1, len(unique_templates)):
                if j not in assigned and float(sim_matrix[i, j]) >= 0.72:
                    assigned[j] = cid
        for idx, tmpl in enumerate(unique_templates):
            template_to_cluster[tmpl] = assigned[idx]
    else:
        tmpl = unique_templates[0]
        digest = hashlib.sha1(tmpl.encode("utf-8")).hexdigest()[:8]
        template_to_cluster[tmpl] = f"cluster-{digest}"

    parsed_results: list[ParsedLogResult] = []
    cluster_buckets: dict[str, list[ParsedLogResult]] = defaultdict(list)

    for row in interim:
        cid = template_to_cluster[row["template"]]
        res = ParsedLogResult(
            raw_message=row["raw"],
            normalized_template=row["template"],
            severity=row["severity"],
            category=row["category"],
            cluster_id=cid,
            keywords=row["keywords"],
        )
        parsed_results.append(res)
        cluster_buckets[cid].append(res)

    cluster_summaries: list[dict[str, Any]] = []
    for cid, items in sorted(cluster_buckets.items(), key=lambda kv: len(kv[1]), reverse=True):
        sev_counts = Counter(x.severity for x in items)
        cat_counts = Counter(x.category for x in items)
        top_cat = cat_counts.most_common(1)[0][0]
        top_sev = "critical" if sev_counts["critical"] else "error" if sev_counts["error"] else "warning" if sev_counts["warning"] else "info"
        all_kw = list(dict.fromkeys(kw for item in items for kw in item.keywords))[:6]
        cluster_summaries.append(
            {
                "cluster_id": cid,
                "count": len(items),
                "category": top_cat,
                "dominant_severity": top_sev,
                "representative_template": items[0].normalized_template,
                "keywords": all_kw,
            }
        )

    elevated_logs = [p for p in parsed_results if p.severity in {"warning", "error", "critical"}]
    if elevated_logs:
        top_clusters = [c for c in cluster_summaries if c["dominant_severity"] != "info"][:3]
        cat_desc = ", ".join(f"{c['category'].replace('_', ' ')} ({c['count']}x)" for c in top_clusters)
        plain_summary = (
            f"Parsed {len(parsed_results)} log events into {len(cluster_summaries)} structural templates. "
            f"{len(elevated_logs)} elevated warning/error events detected, led by: {cat_desc or 'mixed warnings'}."
        )
    else:
        plain_summary = (
            f"Parsed {len(parsed_results)} routine system log events across {len(cluster_summaries)} templates; "
            "no recurring error clusters observed."
        )

    return parsed_results, {
        "total_logs": len(parsed_results),
        "elevated_logs": len(elevated_logs),
        "clusters": cluster_summaries,
        "plain_language_summary": plain_summary,
    }
