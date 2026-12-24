# ADReg
### Alzheimer's Disease Regulatory Network Analysis

ADReg is an open-source research software project being developed to investigate how Alzheimer's disease (AD) genetic susceptibility relates to cell-type-specific transcriptional and epigenetic regulation.

The initial biological emphasis is on microglia. The planned framework will connect genetic association evidence, single-cell/single-nucleus transcriptomics, gene-regulatory evidence and epigenomic data while preserving the provenance and uncertainty of each result.

> **Development status: pre-alpha.** This repository is a software scaffold. The analytical modules are interfaces/placeholders; ADReg does not yet perform GWAS fine-mapping, differential expression, regulatory-network inference or multi-omics integration. No biological findings are claimed.

## Research objectives
1. Prioritize candidate genes and loci supported by AD genetic association evidence.
2. Characterize candidate genes across brain cell types and disease-associated cellular states.
3. connect genetic evidence to transcriptional and epigenetic regulatory mechanisms.
4. Integrate evidence transparently, retaining source, method, parameters and uncertainty.
5. Evaluate robustness through sensitivity analyses, benchmarking and independent cohorts.

## Planned modules

| Module | Intended responsibility | Status |
|---|---|---|
| `io` | Read supported input formats and metadata | Scaffold |
| `genetics` | GWAS harmonization, fine-mapping and gene-prioritization interfaces | Planned |
| `single_cell` | AnnData validation, cell-level metadata and cell-type summaries | Planned |
| `regulatory` | TF activity, regulons and gene-regulatory network interfaces | Planned |
| `epigenetics` | DNA methylation and chromatin-accessibility interfaces | Planned |
| `integration` | Evidence integration with provenance and uncertainty | Planned |
| `validation` | Input checks and reproducibility utilities | Initial utilities |

## Installation

Python 3.10 or newer is required.

```bash
git clone https://github.com/oykunefesoz/ADReg.git
cd ADReg
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Run tests

```bash
pytest
```

## Example: validate a tabular input schema

```python
from adreg.validation import validate_required_columns

validate_required_columns(
    observed=["variant_id", "p_value", "effect_allele"],
    required=["variant_id", "p_value"],
    table_name="GWAS summary statistics",
)
```

This example checks column names only. It does not validate statistical correctness, genome build, allele harmonization or biological validity.

## Suggested workflow

1. Record dataset accession, release, access date, tissue, assay and cohort.
2. Validate identifiers, genome assembly, metadata and sample-level structure.
3. Analyze each evidence layer using documented methods.
4. Integrate results without treating correlated evidence as independent.
5. Test sensitivity to thresholds and analytical choices.
6. Validate findings in non-overlapping datasets where possible.

## Data policy and reproducibility

- Do not commit controlled-access, identifiable or individual-level human data.
- Do not commit large raw datasets or local analysis outputs.
- Use `data/README.md` to document data accessions and retrieval steps.
- Keep only small synthetic or explicitly redistributable examples in `examples/`.
- Record genome build, annotation release, dataset versions, software versions, parameters and random seeds.
- Check donor/cohort overlap before describing validation as independent.
- In single-cell analyses, account for donor-level replication; cells from one donor are not independent biological replicates.

## Scientific interpretation

ADReg is intended to generate and evaluate hypotheses. A prioritized gene, variant-to-gene link or inferred regulatory edge is not proof of causality, mechanism or therapeutic efficacy. Each result should retain its evidence sources and limitations.

## Contributing

Please open an issue before proposing a major analytical component. Contributions should include the scientific rationale, references, input assumptions, tests and limitations.

## License

MIT. See [LICENSE](LICENSE).
