# Scientific scope and validation plan

## Primary question

How does Alzheimer's disease genetic susceptibility relate to cell-type-specific
transcriptional and epigenetic regulation in the human brain?

The initial focus is microglia, with expansion to other cell types only where
datasets and biological rationale support it.

## Evidence layers

1. GWAS association and fine-mapping evidence.
2. Molecular QTL and colocalization evidence, with tissue and ancestry context.
3. Single-cell/single-nucleus expression and cell-state evidence.
4. Transcription-factor, regulon and regulatory-element evidence.
5. Epigenomic evidence such as DNA methylation and chromatin accessibility.

## Methodological safeguards

- Harmonize genome builds, variant identifiers and alleles before joining datasets.
- Do not equate gene-level association with causal-gene identification.
- Document ancestry, tissue, assay, cell annotation and cohort overlap.
- Treat donors/participants as the biological replication unit where appropriate.
- Avoid double-counting correlated evidence sources.
- Keep evidence provenance and uncertainty attached to every integrated result.

## Validation expectations

Before any method is described as validated, provide unit and integration tests,
simulations with known truth, comparisons with relevant established methods,
sensitivity analyses, external validation where possible, and transparent reporting
of failure cases and limitations.

## Current implementation status

This repository currently contains package scaffolding, basic file/schema checks,
and an evidence-record data structure. It does not yet implement GWAS analysis,
single-cell differential expression, regulatory-network inference, epigenomic
analysis, or multi-omics scoring.
