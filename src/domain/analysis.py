from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from src.domain.templates import TECH_TEMPLATES


SERVER_RE = re.compile(r"(?i)\bsrv-[a-z0-9][a-z0-9-]*\b")
UNKNOWN_TECH = "__UNKNOWN_TECH__"


def adf_to_text(value: Any) -> str:
    """
    Jira 'description' may be:
      - plain string
      - ADF (dict/list). We extract all text nodes.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value

    out: List[str] = []

    def walk(node: Any) -> None:
        if node is None:
            return
        if isinstance(node, dict):
            # ADF text node can be { "type": "text", "text": "..." }
            if node.get("type") == "text" and isinstance(node.get("text"), str):
                out.append(node["text"])
            # Many nodes include "content": [...]
            content = node.get("content")
            if isinstance(content, list):
                for ch in content:
                    walk(ch)
        elif isinstance(node, list):
            for it in node:
                walk(it)

    walk(value)
    return " ".join(out).strip()


def extract_servers(text: str) -> List[str]:
    if not text:
        return []
    # unique lowercase matches
    return list({m.group(0).lower() for m in SERVER_RE.finditer(text)})


def build_tech_classifier(samples_per_template: int = 50) -> Tuple[TfidfVectorizer, LogisticRegression]:

    X: List[str] = []
    y: List[str] = []

    server_variants = ["srv-123", "SRV-123", "Srv-123", "UNKNOWN", "svr-123"]
    server2_variants = ["srv-456", "SRV-456", "UNKNOWN", "svr-456"]
    db_variants = ["customers", "orders", "billing", "auth", "analytics"]

    for tech, templates in TECH_TEMPLATES.items():
        for t in templates:
            for i in range(samples_per_template):
                sample = (
                    t.replace("{server}", server_variants[i % len(server_variants)])
                     .replace("{server2}", server2_variants[i % len(server2_variants)])
                     .replace("{db_name}", db_variants[i % len(db_variants)])
                )
                X.append(sample)
                y.append(tech)

    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(3, 5))
    Xv = vectorizer.fit_transform(X)

    clf = LogisticRegression(max_iter=500)
    clf.fit(Xv, y)
    return vectorizer, clf


def classify_technology(
    text: str,
    vectorizer: TfidfVectorizer,
    clf: LogisticRegression,
    min_conf: float = 0.25,
) -> str:
    if not text:
        return UNKNOWN_TECH

    xv = vectorizer.transform([text])
    probs = clf.predict_proba(xv)[0]
    best_i = int(probs.argmax())
    best_conf = float(probs[best_i])
    pred = str(clf.classes_[best_i])

    return pred if best_conf >= min_conf else UNKNOWN_TECH
