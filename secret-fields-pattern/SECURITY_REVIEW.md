# Security Review — Secret Fields Pattern

**For**: @Alex Raif, @Liav Gutman
**Date**: 2026-02-12
**Context**: Extracting secret fields pattern from AI Builder into Glow

---

## 1. What This Pattern Does (Security Summary)

The pattern ensures that **secret values (API keys, passwords, tokens) are never transmitted from server to client**. Instead:

- Server sends asterisks (`*`) matching the stored value's length
- Client displays asterisks in a password input (double protection — even if HTML is inspected, it's just `*` characters)
- On save, server detects asterisk-only values as "unchanged" and retains the original stored value
- New values typed by the user are sent in plaintext over HTTPS (same as any password form)

---

## 2. Security Properties

### What IS protected

| Property | How |
|----------|-----|
| Secrets never in API GET responses | `maskSecretValues()` replaces all secret field values with asterisks before response |
| Secrets never in browser DevTools network tab | Only asterisks appear in response payloads |
| Secrets never in client-side JavaScript state | React state only holds asterisks (pristine) or user-typed input (dirty) — never the real stored value |
| Secrets never in browser memory after page load | The real value never leaves the server on read operations |
| No accidental logging of secrets | Server-side `resolveSecretValues()` doesn't log; audit should log field names only |

### What is NOT protected (by design)

| Limitation | Risk Level | Notes |
|------------|-----------|-------|
| Secret length exposed via asterisk count | **Low** | API keys/tokens have known fixed formats. Use `maskSecretValuesFixedLength()` if needed. |
| New secret values sent in plaintext on save | **N/A** | Standard for all password/secret forms. Requires HTTPS (enforced at infra level). |
| User can set a value to all-asterisks | **Negligible** | No real credential is all-asterisks. Server treats `^\*+$` as "unchanged". |
| Timing side-channel on save | **Very Low** | An attacker observing response times can't distinguish "kept old" from "saved new" in practice. |

---

## 3. Attack Scenarios Considered

### 3.1 Client-side XSS Attempts to Read Secrets
**Scenario**: Attacker injects XSS that reads form field values.
**Result**: XSS can only read asterisks (pristine) or user-typed input that hasn't been saved yet. The real stored secrets are never in the DOM or JS state.
**Verdict**: Pattern mitigates this. XSS is still bad but can't extract stored secrets.

### 3.2 Man-in-the-Middle on Save
**Scenario**: Attacker intercepts the PUT/save request.
**Result**: If HTTPS is compromised, the attacker could see new secret values being submitted. This is identical to any password form.
**Verdict**: Out of scope — HTTPS enforcement is an infrastructure concern.

### 3.3 API Response Logging
**Scenario**: Server logs or monitoring tools capture API responses.
**Result**: GET responses only contain asterisks for secret fields. Safe to log.
**Verdict**: Pattern mitigates accidental secret exposure in logs.

### 3.4 Browser Extension Reading Form Data
**Scenario**: A malicious browser extension reads input field values.
**Result**: Same as XSS — only asterisks or user-typed (unsaved) input available.
**Verdict**: Pattern limits exposure. User-typed values before save are inherently exposed to browser extensions (unavoidable).

### 3.5 Brute-Force Secret Extraction via Save Endpoint
**Scenario**: Attacker sends guessed values to the PUT endpoint and observes behavior.
**Result**: The save endpoint doesn't return the stored value or indicate whether the guess was correct. There's no oracle.
**Verdict**: Not vulnerable to this attack.

### 3.6 Replay Attack on Save
**Scenario**: Attacker captures a save request with a new secret and replays it.
**Result**: Standard CSRF protection (tokens, same-site cookies) prevents this. Not specific to this pattern.
**Verdict**: Out of scope — CSRF protection is separate concern.

---

## 4. Implementation Checklist for Security

### Server Side
- [ ] `secretFields` is **always** derived from the schema on the server — never from client input
- [ ] `maskSecretValues()` is called **before** any response serialization
- [ ] `resolveSecretValues()` reads the `storedValues` from the database, not from a client-sent "original values" field
- [ ] No endpoint exists that returns unmasked secret values
- [ ] Secret values are encrypted at rest in the database (separate concern but important)
- [ ] Audit log records field name changes but **never** field values for secret fields
- [ ] Rate limiting on save endpoint prevents rapid-fire attempts

### Client Side
- [ ] `autoComplete="off"` is set on secret inputs (prevents browser autofill leaking values)
- [ ] No `console.log` or debug output of secret field values
- [ ] The eye toggle only works in dirty state (user-typed values), never for server-provided asterisks
- [ ] React DevTools in production builds don't expose secret state (standard React production build behavior)

### Infrastructure
- [ ] HTTPS enforced on all endpoints that handle secrets
- [ ] CSRF protection on PUT/save endpoints
- [ ] Content-Security-Policy headers prevent inline script injection
- [ ] No caching headers on responses containing secret fields (`Cache-Control: no-store`)

---

## 5. Recommendations

### For @Alex Raif

1. **Approve the asterisk-length approach** for standard integrations. The alternative (fixed-length) adds complexity without meaningful security gain for API keys and tokens.

2. **Add `Cache-Control: no-store`** to GET responses that include `secretFields`. Even though the values are asterisks, this prevents any future regression where a real value might leak into a cached response.

3. **Consider adding a `changedSecretFields` array** to the save request as a defense-in-depth measure. The server can cross-reference: if a field is in `changedSecretFields` but its value is all asterisks, reject the request as malformed.

### For @Liav Gutman

1. **Rate limiting**: Add rate limiting on the save endpoint (e.g., 10 saves per minute per user). This isn't strictly necessary for secret extraction prevention (there's no oracle), but it's good defense-in-depth.

2. **Re-authentication**: For high-security contexts (e.g., changing OAuth client secrets), consider requiring the user to re-enter their password before saving. This prevents session-hijacking from modifying secrets.

3. **Audit logging**: Ensure the existing audit system logs `"user X changed fields [apiKey, clientSecret] on block Y"` without logging the values.

### For @Yoch Peled (Management)

1. **Glow package scope**: This should be a new package `@glow/secret-fields` with both server and client exports. It's small enough to be a single package.

2. **Migration**: Existing inline implementations in AI Builder should be replaced with the Glow package. This is a non-breaking change — the behavior is identical.

3. **Documentation**: Add usage examples to Glow's storybook/docs for the `SecretFieldInput` component and the server utilities.

4. **Versioning**: Start at `1.0.0` — this is a well-tested pattern extracted from production code, not experimental.

---

## 6. Verdict

The secret fields pattern is **secure for its intended purpose**: preventing server-stored secret values from being transmitted to the client while providing a good editing UX.

It does **not** replace:
- Encryption at rest for stored secrets
- HTTPS for transport security
- CSRF protection for save endpoints
- Access control for who can view/edit integrations

These are separate infrastructure concerns that must be in place regardless of this pattern.

**Recommendation**: Approve for extraction into Glow.
