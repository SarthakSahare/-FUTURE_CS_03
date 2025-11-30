# Security Overview

## Cryptography

- **Algorithm:** AES-256 in CBC mode via PyCryptodome.
- **Key:** Single 32-byte master key stored in `keys/encryption.key`. Generated with `os.urandom()` if missing.
- **IV:** Fresh 16-byte IV per upload. IV is prepended to ciphertext for retrieval.
- **Padding:** PKCS7 to align plaintext with AES block size.
- **Storage Format:** `<sanitized_filename>.enc` = `IV || ciphertext` within `protected_files/`.

## Key Management

- Keys directory is auto-created with restricted scope.
- The master key never leaves the server process; all cryptographic operations happen in memory.
- Flask `SECRET_KEY` is also generated randomly and persisted to avoid predictable sessions.
- Recommended hardening:
  - Move both keys into a hardware-backed or managed secret store (Azure Key Vault, AWS KMS, HashiCorp Vault).
  - Implement scheduled key rotation with envelope encryption or re-encryption batches.
  - Maintain secure backups of keys with strict access control and audit trails.

## Attack Surface & Mitigations

- **Authentication:** Flask-Login sessions, bcrypt-hashed seed credentials, HTTP-only cookies.
- **Input Handling:** Werkzeug `secure_filename`, extension filter, path traversal guardrails.
- **Upload Abuse:** 16 MB cap via `MAX_CONTENT_LENGTH`, dedicated storage directory.
- **Transport Security:** Application expects deployment behind HTTPS terminator; HTTP should be blocked.
- **Session Security:** SameSite Lax cookies reduce CSRF on top-level requests; future work should add CSRF tokens.
- **Logging:** Flash messages for user feedback; extend with structured logging + alerting in production.
- **Rate Limiting:** Not enabled by default—deploy Flask-Limiter or gateway throttling to deter brute force attempts.
- **Monitoring:** Recommend file integrity monitoring and SIEM ingestion for audit events.

## Future Hardening Steps

1. Full CSRF protection using Flask-WTF or a custom token middleware.
2. MFA, SSO integration, and password policy enforcement.
3. Client-side certificate pinning or mutual TLS for administrative scenarios.
4. Automated malware scanning on upload before encryption.
5. Segregated worker for cryptographic operations with zeroized buffers post-use.
6. Detailed audit logging (who uploaded/downloaded, timestamp, IP) with tamper-proof storage.

