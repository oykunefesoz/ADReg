"""Evidence representation for future multi-omics integration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceRecord:
    """A traceable evidence item; this is a data container, not a scoring model."""

    feature_id: str
    evidence_type: str
    source: str
    method: str
    direction: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        if not self.feature_id.strip():
            raise ValueError("feature_id must not be empty")
        if not self.evidence_type.strip():
            raise ValueError("evidence_type must not be empty")
        if self.confidence is not None and not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
