# Deployment checklist

1. Install requirements and set `ADREG_SECRET_KEY` to a long random value.
2. Run behind Gunicorn (`gunicorn app:app`) and a TLS-terminating reverse proxy.
3. Use persistent disk for `instance/` and `uploads/`; ephemeral filesystems will lose uploads and SQLite data on redeploy.
4. Add authentication, role-based permissions, CSRF protection, rate limiting, malware scanning, backups, and a privacy policy before accepting public submissions.
5. Replace local contribution storage with a reviewed moderation workflow and notification system before public launch.
6. Never upload restricted, identifiable, or patient-level data to this prototype. Use de-identified, licensed, shareable research data only.
7. Keep source URL, DOI, license, genome build, cohort, assay, processing method, and download date with every dataset.
