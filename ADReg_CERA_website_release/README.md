# ADReg-CERA — Alzheimer’s Regulatory Evidence & Research Atlas

A multi-page Flask research website for exploring GWAS associations, registering datasets, running a transparent exploratory evidence integration, learning the biology, and submitting contribution proposals.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000.

## Pages
- `/` dashboard and study overview
- `/associations` searchable GWAS association explorer
- `/datasets` dataset registry and CSV/TSV upload with schema validation
- `/lab` variant-to-gene × expression × regulon integration
- `/learn` learning library with lesson pages
- `/contribute` contribution proposal form
- `/api/overview`, `/api/datasets`, `/api/associations` JSON endpoints

## Data integrity
The bundled `data/gwas_catalog_bellenguez_preview.csv` contains only five preview records attributed to GWAS Catalog accession GCST90027158. It is not the complete study dataset. The website must not be presented as a clinical tool. The geometric-mean evidence score in the lab is an exploratory ranking statistic, not a probability, p-value, causal effect, or validated prediction. Input datasets must have compatible gene identifiers and cell-type labels. The current prototype does not correct cohort overlap or dependence between evidence sources.

## Upload schemas
See `data_templates/`. Dataset provenance, genome build, source DOI/URL, processing details and licensing should be recorded.

## Deployment
A `Procfile` is included for Gunicorn-based hosting. Set a strong `ADREG_SECRET_KEY`, configure persistent storage for `instance/` and `uploads/`, disable debug mode, and add authentication/rate limiting before accepting public contributions. The current contribution form stores submissions locally; it does not send email or publish submissions.
