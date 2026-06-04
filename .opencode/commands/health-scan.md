---
description: Run a security audit of the health app
agent: security-auditor
subtask: true
---

Run a thorough security audit on this health app. Focus on:

1. Check `.gitignore` includes `data_storage/`, `.env`, `.encryption_key`
2. Search for any `print()` or `st.write()` calls that might leak credentials or health data
3. Verify Fernet encryption is used correctly in `auth/garmin.py`
4. Check that demo data generation doesn't reference real user information
5. Look for hardcoded secrets, API keys, or tokens
6. Verify SQLAlchemy queries don't expose raw data through exceptions
