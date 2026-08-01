# Sentinel's Security Journal 🛡️

This journal records critical security findings, learnings, and reusable patterns identified within the AI Study Planner codebase.

## 2025-02-15 - Missing Registration Validations & Security Headers
**Vulnerability:** Although assumed to be present by design expectations, there was an complete absence of input validation (username format/length constraints, email pattern checks, and minimum password complexity) at the `/api/register` endpoint, and outgoing responses lacked critical defense-in-depth security headers (`X-Frame-Options`, `X-Content-Type-Options`, `X-XSS-Protection`, `Referrer-Policy`).
**Learning:** Relying solely on downstream client-side validation or implicit expectations leaves the backend open to malicious payloads, SQL-adjacent issues, or script injection. Without explicit security headers, the application is also vulnerable to clickjacking or MIME sniffing attacks.
**Prevention:** Always implement explicit, robust server-side input validation using robust regex and strict length constraints, and employ Flask's `@app.after_request` middleware to systematically enforce security headers on all responses.

## 2025-02-16 - Password Hashing DoS and Unbounded Plan Parameter DoS
**Vulnerability:** The login and registration endpoints allowed arbitrarily long passwords, presenting a CPU-exhaustion Denial of Service (DoS) vulnerability via cryptographic hashing. Furthermore, the plan generation API lacked range limits on the `days` parameter, allowing an attacker to request extremely large plans, causing heavy memory allocation or CPU loops.
**Learning:** Without strict maximum length and range constraints, endpoints that perform CPU-intensive or iterative operations can easily be exploited to degrade system performance or crash the application.
**Prevention:** Enforce strict upper boundaries on password lengths (e.g., max 128 characters) before invoking any hashing functions, and validate all numeric parameters (e.g., restricting plan days to [1, 365]) to prevent resource-exhaustion scenarios.
