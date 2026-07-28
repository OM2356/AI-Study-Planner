# Sentinel's Security Journal 🛡️

This journal records critical security findings, learnings, and reusable patterns identified within the AI Study Planner codebase.

## 2026-07-28 - CPU Exhaustion via Password Hashing (Denial of Service)
**Vulnerability:** The `/api/register` and `/api/login` endpoints did not impose an upper limit on the size of the password string or perform early validation on login credentials format. This exposed the backend to CPU/memory exhaustion Denial of Service (DoS) attacks, because hashing extremely long inputs using computationally expensive algorithms (e.g., `scrypt`) consumes excessive server CPU resources.
**Learning:** Hashing algorithms like `scrypt`, `bcrypt`, or `argon2` are intentionally designed to be slow and CPU-intensive to thwart brute-force attacks. However, this design property can be weaponized if an attacker submits an extremely long payload (e.g., hundreds of kilobytes or megabytes), which forces the server to spend excessive CPU cycles hashing, starving legitimate traffic.
**Prevention:** Always enforce strict length limits on passwords (e.g., maximum 128 characters) at both registration and login entry points before invoking any password hashing or verification operations.

## 2025-02-15 - Missing Registration Validations & Security Headers
**Vulnerability:** Although assumed to be present by design expectations, there was an complete absence of input validation (username format/length constraints, email pattern checks, and minimum password complexity) at the `/api/register` endpoint, and outgoing responses lacked critical defense-in-depth security headers (`X-Frame-Options`, `X-Content-Type-Options`, `X-XSS-Protection`, `Referrer-Policy`).
**Learning:** Relying solely on downstream client-side validation or implicit expectations leaves the backend open to malicious payloads, SQL-adjacent issues, or script injection. Without explicit security headers, the application is also vulnerable to clickjacking or MIME sniffing attacks.
**Prevention:** Always implement explicit, robust server-side input validation using robust regex and strict length constraints, and employ Flask's `@app.after_request` middleware to systematically enforce security headers on all responses.
