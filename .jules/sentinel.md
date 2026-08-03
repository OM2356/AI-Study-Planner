# Sentinel's Security Journal 🛡️

This journal records critical security findings, learnings, and reusable patterns identified within the AI Study Planner codebase.

## 2025-02-15 - Missing Registration Validations & Security Headers
**Vulnerability:** Although assumed to be present by design expectations, there was an complete absence of input validation (username format/length constraints, email pattern checks, and minimum password complexity) at the `/api/register` endpoint, and outgoing responses lacked critical defense-in-depth security headers (`X-Frame-Options`, `X-Content-Type-Options`, `X-XSS-Protection`, `Referrer-Policy`).
**Learning:** Relying solely on downstream client-side validation or implicit expectations leaves the backend open to malicious payloads, SQL-adjacent issues, or script injection. Without explicit security headers, the application is also vulnerable to clickjacking or MIME sniffing attacks.
**Prevention:** Always implement explicit, robust server-side input validation using robust regex and strict length constraints, and employ Flask's `@app.after_request` middleware to systematically enforce security headers on all responses.

## 2025-02-16 - DoS Vulnerability in Study Plan Generation & Authentication Endpoints
**Vulnerability:** The study plan generation `/api/generate-plan` endpoint accepted unvalidated `days` and `hours` values, making it highly vulnerable to memory exhaustion and CPU resource starvation (DoS) if excessive numbers of days were requested (triggering infinite-loop fallbacks). Furthermore, the auth endpoints lacked strict upper boundaries on password length, enabling CPU exhaustion via slow password hashing algorithms.
**Learning:** Downstream service fallback constructs must not assume reasonable user inputs. Without strict schema validation at API boundaries, small parameters can be amplified into devastating denial-of-service vectors.
**Prevention:** Always enforce strict type-checks, value boundaries (e.g. limiting days to 1-365, hours to 0.1-24), and maximum string lengths (e.g. 128 characters for passwords) at the outer controller layer before executing any loop or hash computations.
