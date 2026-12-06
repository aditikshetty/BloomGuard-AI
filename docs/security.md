# Security Architecture

- **Configuration & Secrets**: Loaded via environment variables (`.env` excluded by `.gitignore`). Never hardcode production `SECRET_KEY` or database credentials.
- **Authentication**: PBKDF2-SHA256 salted password hashes (`werkzeug.security`) and HMAC-timed Bearer tokens (`itsdangerous.URLSafeTimedSerializer`).
- **Upload Safety**: Binary Pillow verification (`probe.verify()`) rejects spoofed extensions, enforces `MAX_CONTENT_LENGTH`, and saves files with `secure_filename` + random UUID suffixes inside resolved upload directories (blocking path traversal).
- **Input Validation**: Marshmallow schemas and text sanitization strip control characters and enforce coordinate/numeric ranges.
- **HTTP Headers**: Attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`, and `X-Request-ID`.
