# Publish ADReg-CERA online

1. Upload the contents of this folder to a GitHub repository.
2. Sign in to Render and choose New → Blueprint.
3. Connect that GitHub repository. Render reads `render.yaml`, installs dependencies and starts `gunicorn app:app`.
4. Open the public HTTPS URL Render provides. Visit `/health`; it should return `{"status":"ok","service":"ADReg-CERA"}`.

Before accepting public submissions, add authentication, CSRF protection, moderation, persistent storage, backups, a privacy policy and abuse controls. The included GWAS file is a five-record preview, not the complete study. Do not upload identifiable or restricted patient data.
