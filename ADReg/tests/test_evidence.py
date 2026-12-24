import pytest

from adreg.integration.evidence import EvidenceRecord


def test_evidence_record_accepts_valid_confidence() -> None:
    record = EvidenceRecord(
        feature_id="ENSG000001",
        evidence_type="expression",
        source="synthetic-example",
        method="example-summary",
        confidence=0.8,
    )
    assert record.confidence == 0.8


def test_evidence_record_rejects_out_of_range_confidence() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        EvidenceRecord(
            feature_id="ENSG000001",
            evidence_type="expression",
            source="synthetic-example",
            method="example-summary",
            confidence=1.5,
        )
