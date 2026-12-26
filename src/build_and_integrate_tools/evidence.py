from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any


_SECRET_PATTERN = re.compile(r"(?i)(api[_-]?key|token|password|secret)\\s*[:=]\\s*[^\\s,}]+")
_EMAIL_PATTERN = re.compile(r"(?i)\\b[\\w.+-]+@[\\w.-]+\\.[a-z]{2,}\\b")


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): ("[REDACTED]" if re.search(r"(?i)(token|password|secret|api.?key)", str(k))
                         else redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return _EMAIL_PATTERN.sub("[REDACTED_EMAIL]", _SECRET_PATTERN.sub("[REDACTED]", value))
    return value


@dataclass
class EvidenceRecord:
    evidence_id: str
    correlation_id: str
    kind: str
    source: str
    verified: bool
    detail: dict[str, Any]
    created_at: str

    @classmethod
    def create(cls, correlation_id: str, kind: str, source: str,
               verified: bool, detail: dict[str, Any]) -> "EvidenceRecord":
        safe_detail = redact(detail)
        canonical = json.dumps([correlation_id, kind, source, verified, safe_detail], sort_keys=True)
        digest = hashlib.sha256(canonical.encode()).hexdigest()[:12]
        return cls(
            evidence_id=f"ev-{digest}",
            correlation_id=correlation_id,
            kind=kind,
            source=source,
            verified=verified,
            detail=safe_detail,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
