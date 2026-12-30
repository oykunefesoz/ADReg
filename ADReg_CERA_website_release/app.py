from __future__ import annotations
import csv, io, json, os, sqlite3, uuid
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Any
import pandas as pd
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
UPLOAD_DIR = BASE / "uploads"
INSTANCE_DIR = BASE / "instance"
for folder in (DATA_DIR, UPLOAD_DIR, INSTANCE_DIR): folder.mkdir(exist_ok=True)
DB_PATH = INSTANCE_DIR / "adreg.sqlite3"
SEED_PATH = DATA_DIR / "gwas_catalog_bellenguez_preview.csv"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = {"csv", "tsv"}

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("ADREG_SECRET_KEY", "change-this-before-deployment"), MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES)

SCHEMAS = {
    "gwas": {"required": ["variant_id", "p_value", "mapped_gene"], "description": "GWAS association records; p_value must be numeric and positive."},
    "variant_gene": {"required": ["variant_id", "gene_id", "link_score"], "description": "Variant-to-gene evidence; link_score must be between 0 and 1."},
    "expression": {"required": ["gene_id", "cell_type", "expression_score"], "description": "Cell-type expression evidence; expression_score must be between 0 and 1."},
    "regulon": {"required": ["transcription_factor", "target_gene", "cell_type", "regulon_score"], "description": "TF-to-target regulon evidence; regulon_score must be between 0 and 1."},
}

LESSONS = [
 {"slug":"gwas","title":"GWAS: finding statistical associations","level":"Foundations","minutes":7,"body":"Genome-wide association studies test whether genetic variants are associated with a trait across a population. A p-value measures compatibility with a null model; it is not the probability that a variant is causal. Association signals may tag nearby causal variants through linkage disequilibrium.","takeaway":"Association is a starting point, not a mechanism.","question":"Why can the most significant variant in a locus fail to be the causal variant?","answer":"Because it may be correlated through linkage disequilibrium with another causal variant, and the association statistic alone does not identify the functional allele."},
 {"slug":"fine-mapping","title":"Fine-mapping and posterior inclusion probability","level":"Foundations","minutes":8,"body":"Fine-mapping evaluates candidate variants within a locus using association statistics and linkage disequilibrium. Posterior inclusion probability (PIP) is conditional on the statistical model, variant set, LD reference, and assumptions. PIPs should not be treated as universal certainty values.","takeaway":"Always report the fine-mapping method and LD reference.","question":"Does a PIP of 0.8 prove a variant is causal?","answer":"No. It is a model-conditional posterior probability and needs independent functional evidence."},
 {"slug":"variant-gene","title":"Connecting variants to genes","level":"Intermediate","minutes":9,"body":"A variant can influence a gene through promoter activity, enhancer activity, chromatin contacts, splicing, or other regulatory processes. The nearest gene is not automatically the target gene. Evidence can include eQTLs, colocalization, chromatin interaction, molecular QTLs, and perturbation experiments.","takeaway":"Keep the evidence type and source attached to every variant-to-gene link.","question":"Why is nearest-gene annotation insufficient?","answer":"Regulatory elements can act over long genomic distances and may target genes other than the nearest one."},
 {"slug":"microglia","title":"Microglia and cell-state context","level":"Intermediate","minutes":8,"body":"Microglia are resident immune cells of the central nervous system. Their gene expression changes with age, disease, environment, brain region, and experimental handling. Single-cell data can reveal cell-type and state differences, but donor-level replication and batch effects matter.","takeaway":"Cells are nested within donors; do not confuse cell count with biological replication.","question":"Why should analyses account for donor identity?","answer":"Cells from the same donor are not independent biological replicates; donor-aware methods reduce pseudoreplication and confounding."},
 {"slug":"regulons","title":"Transcription factors and regulons","level":"Intermediate","minutes":8,"body":"A regulon is a transcription factor together with candidate target genes. Computational regulon inference can generate useful hypotheses, but inferred edges are not equivalent to direct binding or experimentally demonstrated regulation. Context, assay, and perturbation evidence should be recorded.","takeaway":"An inferred regulatory edge is a hypothesis until independently validated.","question":"What evidence can strengthen a TF-target claim?","answer":"TF binding assays, perturbation experiments, reproducible context-specific inference, and orthogonal molecular evidence."},
 {"slug":"reproducibility","title":"Reproducible and robust analysis","level":"Advanced","minutes":10,"body":"A robust result should be traceable to source datasets, versions, preprocessing, genome build, identifiers, and analysis parameters. Test sensitivity to thresholds, cohorts, and missing modalities. Avoid double-counting correlated evidence and validate candidates in independent data.","takeaway":"A ranking is not validation. Preserve provenance and quantify uncertainty.","question":"What does leave-one-cohort-out validation test?","answer":"It checks whether results depend disproportionately on one cohort and whether rankings remain reasonably stable across independent cohorts."}
]


@contextmanager
def db():
    conn=sqlite3.connect(DB_PATH)
    conn.row_factory=sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with db() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, filename TEXT NOT NULL, original_name TEXT NOT NULL, rows INTEGER NOT NULL, columns_json TEXT NOT NULL, uploaded_at TEXT NOT NULL, source TEXT DEFAULT '', notes TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS contributions(id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, category TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL, url TEXT DEFAULT '', created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'submitted');
        CREATE TABLE IF NOT EXISTS analysis_runs(id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, parameters_json TEXT NOT NULL, input_ids_json TEXT NOT NULL, output_filename TEXT NOT NULL, rows INTEGER NOT NULL);
        ''')
        count=con.execute('SELECT COUNT(*) FROM datasets WHERE kind="gwas"').fetchone()[0]
        if count==0 and SEED_PATH.exists():
            frame=pd.read_csv(SEED_PATH)
            con.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?,?,?,?,?)',('seed-bellenguez','Bellenguez et al. GWAS preview','gwas',str(SEED_PATH),'gwas_catalog_bellenguez_preview.csv',len(frame),json.dumps(list(frame.columns)),datetime.now(timezone.utc).isoformat(),'https://www.ebi.ac.uk/gwas/studies/GCST90027158/','Five-record preview bundled with this prototype; not the complete study.'))


def allowed(filename): return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def read_table(path): return pd.read_csv(path, sep='\t' if str(path).lower().endswith('.tsv') else ',')

def validate_table(frame, kind):
    if kind not in SCHEMAS: return ['Unknown dataset type.']
    errors=[]; required=SCHEMAS[kind]['required']; missing=[c for c in required if c not in frame.columns]
    if missing: errors.append('Missing required columns: '+', '.join(missing)); return errors
    if frame.empty: errors.append('The uploaded table has no data rows.')
    if kind=='gwas':
        values=pd.to_numeric(frame['p_value'],errors='coerce')
        if values.isna().any() or (values<=0).any(): errors.append('p_value must contain positive numeric values.')
    for col in {'variant_gene':['link_score'],'expression':['expression_score'],'regulon':['regulon_score']}.get(kind,[]):
        values=pd.to_numeric(frame[col],errors='coerce')
        if values.isna().any() or (~values.between(0,1)).any(): errors.append(f'{col} must be numeric and between 0 and 1.')
    return errors

def get_datasets(kind=None):
    with db() as con:
        if kind: rows=con.execute('SELECT * FROM datasets WHERE kind=? ORDER BY uploaded_at DESC',(kind,)).fetchall()
        else: rows=con.execute('SELECT * FROM datasets ORDER BY uploaded_at DESC').fetchall()
    return [dict(r) for r in rows]

def load_dataset(dataset_id):
    with db() as con: row=con.execute('SELECT * FROM datasets WHERE id=?',(dataset_id,)).fetchone()
    if not row: abort(404)
    path=Path(row['filename'])
    if not path.exists(): abort(404)
    return dict(row), read_table(path)

def all_gwas():
    pieces=[]
    for item in get_datasets('gwas'):
        try:
            df=read_table(item['filename']); df['_dataset_name']=item['name']; df['_dataset_id']=item['id']; pieces.append(df)
        except Exception: continue
    return pd.concat(pieces,ignore_index=True) if pieces else pd.DataFrame()

def evidence_analysis(variant_gene, expression, regulon):
    v=variant_gene.copy(); e=expression.copy(); r=regulon.copy()
    for df,col in [(v,'gene_id'),(e,'gene_id'),(r,'target_gene')]: df[col]=df[col].astype(str).str.strip()
    for df,col in [(v,'link_score'),(e,'expression_score'),(r,'regulon_score')]: df[col]=pd.to_numeric(df[col],errors='coerce')
    v=v.dropna(subset=['variant_id','gene_id','link_score']); e=e.dropna(subset=['gene_id','cell_type','expression_score']); r=r.dropna(subset=['target_gene','cell_type','regulon_score'])
    v=v[v.link_score.between(0,1)]; e=e[e.expression_score.between(0,1)]; r=r[r.regulon_score.between(0,1)]
    joined=v.merge(e,on='gene_id',how='inner').merge(r,left_on=['gene_id','cell_type'],right_on=['target_gene','cell_type'],how='inner')
    if joined.empty: return joined,pd.DataFrame()
    # Transparent geometric mean; exploratory only, no probability interpretation.
    joined['evidence_score']=(joined['link_score']*joined['expression_score']*joined['regulon_score'])**(1/3)
    grouped=joined.groupby(['gene_id','cell_type'],as_index=False).agg(evidence_score=('evidence_score','mean'),variant_count=('variant_id','nunique'),tf_count=('transcription_factor','nunique'),evidence_rows=('evidence_score','size'))
    return joined,grouped.sort_values('evidence_score',ascending=False)

@app.context_processor
def inject_globals(): return {'site_name':'ADReg-CERA','current_year':datetime.now().year}

@app.route('/')
def dashboard():
    gwas=all_gwas(); datasets=get_datasets();
    genes=int(gwas['mapped_gene'].nunique()) if not gwas.empty and 'mapped_gene' in gwas else 0
    if not gwas.empty and 'p_value' in gwas:
        gwas['p_value']=pd.to_numeric(gwas.p_value,errors='coerce'); gwas=gwas.dropna(subset=['p_value']); gwas['neglogp']=-gwas.p_value.clip(lower=1e-300).map(__import__('math').log10); top=gwas.sort_values('neglogp',ascending=False).head(12).to_dict('records')
    else: top=[]
    return render_template('dashboard.html',active='dashboard',gwas_count=len(gwas),gene_count=genes,dataset_count=len(datasets),top=top,datasets=datasets[:6])

@app.route('/associations')
def associations():
    df=all_gwas(); q=request.args.get('q','').strip(); gene=request.args.get('gene','').strip(); maxp=request.args.get('max_p','')
    if not df.empty:
        if q: df=df[df.astype(str).apply(lambda col: col.str.contains(q,case=False,na=False)).any(axis=1)]
        if gene and 'mapped_gene' in df: df=df[df.mapped_gene.astype(str).str.contains(gene,case=False,na=False)]
        if maxp:
            try: df=df[pd.to_numeric(df.p_value,errors='coerce')<=float(maxp)]
            except ValueError: pass
        df=df.head(1000)
    cols=list(df.columns); rows=df.fillna('').to_dict('records')
    return render_template('associations.html',active='associations',rows=rows,columns=cols,q=q,gene=gene,max_p=maxp,total=len(rows))

@app.route('/datasets',methods=['GET','POST'])
def datasets():
    if request.method=='POST':
        kind=request.form.get('kind',''); uploaded=request.files.get('file'); name=request.form.get('name','').strip() or (uploaded.filename if uploaded else 'Untitled dataset'); source=request.form.get('source','').strip(); notes=request.form.get('notes','').strip()
        if not uploaded or not uploaded.filename: flash('Choose a CSV or TSV file first.','error'); return redirect(url_for('datasets'))
        if not allowed(uploaded.filename): flash('Only CSV and TSV files are accepted.','error'); return redirect(url_for('datasets'))
        original=secure_filename(uploaded.filename); ext=original.rsplit('.',1)[1].lower(); uid=uuid.uuid4().hex; target=UPLOAD_DIR/f'{uid}.{ext}'
        uploaded.save(target)
        try: frame=read_table(target)
        except Exception as exc: target.unlink(missing_ok=True); flash(f'Could not parse file: {exc}','error'); return redirect(url_for('datasets'))
        errors=validate_table(frame,kind)
        if errors: target.unlink(missing_ok=True); flash(' '.join(errors),'error'); return redirect(url_for('datasets'))
        with db() as con: con.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?,?,?,?,?)',(uid,name,kind,str(target),original,len(frame),json.dumps(list(frame.columns)),datetime.now(timezone.utc).isoformat(),source,notes))
        flash(f'Dataset added: {len(frame):,} rows.','success'); return redirect(url_for('dataset_detail',dataset_id=uid))
    return render_template('datasets.html',active='datasets',datasets=get_datasets(),schemas=SCHEMAS)

@app.route('/datasets/<dataset_id>')
def dataset_detail(dataset_id):
    meta,df=load_dataset(dataset_id); preview=df.head(100).fillna('').to_dict('records')
    return render_template('dataset_detail.html',active='datasets',meta=meta,columns=list(df.columns),rows=preview)

@app.route('/datasets/<dataset_id>/download')
def dataset_download(dataset_id):
    meta,df=load_dataset(dataset_id)
    return send_file(io.BytesIO(df.to_csv(index=False).encode()),mimetype='text/csv',as_attachment=True,download_name=secure_filename(meta['name'])+'.csv')

@app.route('/lab',methods=['GET','POST'])
def lab():
    available={kind:get_datasets(kind) for kind in ['variant_gene','expression','regulon']}; result=None; joined_rows=[]; warnings=[]; run_id=None
    if request.method=='POST':
        chosen={k:request.form.get(k,'') for k in available}
        try:
            frames={k:load_dataset(v)[1] for k,v in chosen.items()}
            joined,result=evidence_analysis(frames['variant_gene'],frames['expression'],frames['regulon'])
            if result.empty: warnings.append('No rows joined. Check gene identifiers and exact cell-type labels across input files.')
            else:
                rid=uuid.uuid4().hex; run_id=rid; out=UPLOAD_DIR/f'analysis_{rid}.csv'; result.to_csv(out,index=False)
                with db() as con: con.execute('INSERT INTO analysis_runs VALUES(?,?,?,?,?,?,?)',(rid,'Evidence integration run',datetime.now(timezone.utc).isoformat(),json.dumps({'score':'geometric mean'}),json.dumps(chosen),str(out),len(result)))
                joined_rows=result.head(300).fillna('').to_dict('records')
                flash(f'Analysis complete: {len(result):,} joined evidence rows.','success')
        except Exception as exc: warnings.append(str(exc))
    return render_template('lab.html',active='lab',available=available,result=result.to_dict('records')[:100] if result is not None and not result.empty else [],joined_rows=joined_rows,warnings=warnings,run_id=run_id)

@app.route('/lab/download/<run_id>')
def lab_download(run_id):
    with db() as con: row=con.execute('SELECT * FROM analysis_runs WHERE id=?',(run_id,)).fetchone()
    if not row: abort(404)
    return send_file(row['output_filename'],as_attachment=True,download_name=f'adreg_evidence_{run_id[:8]}.csv')

@app.route('/learn')
def learn(): return render_template('learn.html',active='learn',lessons=LESSONS)

@app.route('/learn/<slug>')
def lesson(slug):
    item=next((x for x in LESSONS if x['slug']==slug),None)
    if not item: abort(404)
    return render_template('lesson.html',active='learn',lesson=item)

@app.route('/contribute',methods=['GET','POST'])
def contribute():
    if request.method=='POST':
        fields={k:request.form.get(k,'').strip() for k in ['name','email','category','title','description','url']}
        if not all(fields[k] for k in ['name','email','category','title','description']): flash('Please complete all required fields.','error')
        else:
            uid=uuid.uuid4().hex
            with db() as con: con.execute('INSERT INTO contributions VALUES(?,?,?,?,?,?,?,?,?)',(uid,fields['name'],fields['email'],fields['category'],fields['title'],fields['description'],fields['url'],datetime.now(timezone.utc).isoformat(),'submitted'))
            flash('Your contribution proposal has been recorded locally. This prototype does not email or publish it.','success'); return redirect(url_for('contribute'))
    return render_template('contribute.html',active='contribute')

@app.route('/api/overview')
def api_overview():
    df=all_gwas(); return jsonify({'gwas_records':len(df),'unique_mapped_genes':int(df.mapped_gene.nunique()) if not df.empty and 'mapped_gene' in df else 0,'datasets':len(get_datasets()),'notice':'Bundled data is a five-record preview, not the complete GWAS study.'})

@app.route('/api/datasets')
def api_datasets(): return jsonify([{k:v for k,v in d.items() if k not in ['filename']} for d in get_datasets()])

@app.route('/api/associations')
def api_associations():
    df=all_gwas(); return jsonify(df.fillna('').to_dict('records'))

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'ADReg-CERA'})

@app.errorhandler(413)
def too_large(_): return render_template('error.html',active='',code=413,message='Upload exceeds the 20 MB limit.'),413

@app.errorhandler(404)
def not_found(_): return render_template('error.html',active='',code=404,message='The requested page or dataset was not found.'),404

init_db()
if __name__=='__main__': app.run(host='127.0.0.1',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
