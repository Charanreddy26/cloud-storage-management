# Cloud Vault — Cloud Storage Management System

A **new reconstruction of an earlier academic project idea**, created after the original device and source code were lost. It is a new implementation, not recovered code. Built using Python, Django, SQLite and cryptography's Fernet authenticated encryption.

Cloud Vault offers a personal file library with account authentication, encrypted file content, filename search and download/delete actions. It is a local educational prototype, not an internet-hosted or production-certified cloud storage service.

## Features

- Sign up, sign in and sign out using Django authentication.
- A responsive dashboard showing file count, original file sizes and searchable metadata.
- Upload a non-empty file up to 5 MiB.
- Encrypt uploaded bytes and store the encrypted value in the database.
- Download the original content as an attachment; confirm deletion using a POST form.
- Isolate every upload, download and deletion by user ID.
- Detect malformed or tampered ciphertext and fail safely.
- CSRF protection, Django password validation and UUID-based file identifiers.
- Tests covering cross-account access controls, upload and retrieval, deletion, size checks, CSRF, signup and tamper detection.

## Quick start (Python 3.11+)

Clone or extract this directory, then open a terminal inside it.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/. Register a test account, upload a small sample text file, search by name, download it and delete it. No external API keys or cloud account are needed.

## Test

```bash
python manage.py test -v 2
python manage.py check
python manage.py makemigrations --check --dry-run
```

Tests use an isolated temporary SQLite database, not your actual files.

## Architecture

```mermaid
flowchart LR
  Browser -->|Auth and multipart upload| Django
  Django --> Ownership[Ownership and validation]
  Ownership --> Crypto[Fernet encryption and decryption]
  Crypto --> DB[(SQLite: encrypted bytes and metadata)]
  Django --> Browser
```

- `vault/views.py`: authenticated workflows.
- `vault/models.py`: UUID, user relationship, metadata, ciphertext and creation time.
- `vault/crypto.py`: invokes Fernet with a persistent key; no custom cryptography.
- `vault/files.py`: bounded byte buffering and filename normalization.
- `vault/templates/`: responsive server-rendered interface.
- `vault/tests.py`: end-to-end route and helper tests.

Django's standard ORM and migrations manage SQLite. The files are stored in the database rather than written to a publicly accessible media directory. The listing loads metadata only and returns up to 200 recent matches. SQLite keeps this demo simple; MySQL would be a future infrastructure extension. 

## Key management and security limitations

For convenience the first local launch creates two unpredictable keys under the ignored `local-keys/` directory. They persist across restarts. Keep them private. Losing the Fernet key means losing access to previously encrypted content. Back up database and keys separately in protected storage if retaining demo data. Replace values with `VAULT_KEY` (a valid Fernet key) and `DJANGO_SECRET_KEY` environment variables only before creating the vault or with an explicit migration strategy.

The application uses one server-side encryption key, not per-user keys or end-to-end encryption. It encrypts uploaded **content**, not filenames, dates, user records or file-size metadata. Temporary upload files may briefly be unencrypted. No claim of compliance, secure deletion, malware protection, rate limiting, quotas, production scaling or multi-tenant cryptographic isolation is made. Use synthetic files; never expose the local development server publicly. A production deployment would need hardened settings, HTTPS, separate key management and rotation, encrypted temporary storage, traffic limits, vulnerability review, backups and tests.

## Suggested GitHub setup

Create a new repository named `cloud-storage-management`, upload only the source and docs (the included `.gitignore` excludes local keys, SQLite and virtual environment), and set this README as the landing page. Do not present this reconstruction as the original recovered project.

During interviews, explain data flow, why ownership filtering occurs before decryption, why authenticated encryption is used, and why database blobs have size and scalability limitations.
