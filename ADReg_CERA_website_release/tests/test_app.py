import tempfile
from pathlib import Path
import pandas as pd
import app as project


def test_validate_gwas():
    frame = pd.DataFrame({'variant_id':['rs1'], 'p_value':[1e-8], 'mapped_gene':['GENE1']})
    assert project.validate_table(frame, 'gwas') == []


def test_validate_rejects_bad_score():
    frame = pd.DataFrame({'variant_id':['rs1'], 'gene_id':['GENE1'], 'link_score':[1.4]})
    assert project.validate_table(frame, 'variant_gene')


def test_evidence_integration():
    v = pd.DataFrame({'variant_id':['rs1'], 'gene_id':['GENE1'], 'link_score':[0.8]})
    e = pd.DataFrame({'gene_id':['GENE1'], 'cell_type':['Microglia'], 'expression_score':[0.5]})
    r = pd.DataFrame({'transcription_factor':['TF1'], 'target_gene':['GENE1'], 'cell_type':['Microglia'], 'regulon_score':[0.9]})
    joined, ranked = project.evidence_analysis(v,e,r)
    assert len(joined) == 1
    assert ranked.iloc[0]['gene_id'] == 'GENE1'
    assert 0 < ranked.iloc[0]['evidence_score'] < 1


def test_pages_render():
    client = project.app.test_client()
    for path in ['/', '/associations', '/datasets', '/lab', '/learn', '/contribute', '/api/overview']:
        response = client.get(path)
        assert response.status_code == 200, path
