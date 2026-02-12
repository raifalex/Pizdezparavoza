# Secret Fields Pattern — Specification for Glow

**Status**: Ready for extraction into Glow
**Author**: Extracted from AI Builder integration block implementation
**Reviewers**: @Alex Raif, @Liav Gutman (security), @Yoch Peled (management)

---

## 1. Problem Statement

Integration blocks (and other configuration forms) contain a mix of sensitive fields (API keys, passwords, tokens) and non-sensitive fields (client IDs, domains, webhook URLs). We need a consistent, secure pattern to:

- Prevent secret values from leaking to the client
- Allow users to update secrets without revealing current values
- Distinguish between "user didn't change the secret" and "user cleared the secret"
- Provide a good UX for entering and editing secrets

---

## 2. Pattern Overview

### Roles

| Role | Responsibility |
|------|---------------|
| **Server** | Declares which fields are secret via `secretFields` list. Never sends real secret values to the client. Detects unchanged secrets on save. |
| **Client** | Renders appropriate input types based on `secretFields`. Never requests real secret values. Manages local edit state for newly typed secrets. |

### Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                        SERVER                                │
│                                                              │
│  GET /config                                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ 1. Load real config from DB                          │    │
│  │ 2. For each field in secretFields:                   │    │
│  │    - Replace value with '*' × len(realValue)         │    │
│  │    - If value is empty/null, send empty string       │    │
│  │ 3. Return { values, secretFields }                   │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  PUT /config                                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ 1. For each field in secretFields:                   │    │
│  │    - If value matches /^\*+$/ → keep old DB value    │    │
│  │    - If value is empty → clear the field             │    │
│  │    - Otherwise → save new value                      │    │
│  │ 2. Non-secret fields: save as-is                     │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                        CLIENT                                │
│                                                              │
│  Render Form                                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ For each config field:                               │    │
│  │   if (secretFields.includes(fieldName)):             │    │
│  │     → <SecretFieldInput />                           │    │
│  │       - Shows asterisks (from server) by default     │    │
│  │       - type="password" always (no reveal of server  │    │
│  │         asterisks)                                    │    │
│  │       - On user typing: clears asterisks, shows eye  │    │
│  │         icon to toggle visibility of NEW input       │    │
│  │       - On save: sends new value or original         │    │
│  │         asterisks if unchanged                       │    │
│  │   else:                                              │    │
│  │     → <TextInput /> (regular input, plain text)      │    │
│  │                                                       │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Server-Side Contract

### 3.1 Response Shape (GET)

```typescript
interface ConfigResponse {
  /** The config values — secrets are masked with asterisks */
  values: Record<string, string>;

  /** List of field names that contain secret values */
  secretFields: string[];
}
```

### 3.2 Masking Rules

| Scenario | Server Sends |
|----------|-------------|
| Field has a stored value (e.g., `"sk-abc123"`) | `"*******"` (7 asterisks matching length) |
| Field is empty or null | `""` (empty string) |
| Field is not in `secretFields` | Actual value as-is |

### 3.3 Save Rules (PUT)

```typescript
function resolveSecretValue(
  fieldName: string,
  incomingValue: string,
  secretFields: string[],
  existingValues: Record<string, string>
): string {
  // Non-secret fields: always use incoming value
  if (!secretFields.includes(fieldName)) {
    return incomingValue;
  }

  // Secret field: if all asterisks, user didn't change it → keep old value
  if (/^\*+$/.test(incomingValue)) {
    return existingValues[fieldName] ?? '';
  }

  // Secret field: new value provided (or cleared)
  return incomingValue;
}
```

### 3.4 Who Decides `secretFields`?

The **server** (or block definition/schema) is the single source of truth. This is critical:

- The client NEVER guesses which fields are secret
- The field schema (block definition) declares `secret: true` on each sensitive field
- The server reads the schema and builds the `secretFields` array
- If a field is added/removed from the schema as secret, no client changes are needed

---

## 4. Client-Side Behavior

### 4.1 State Machine for SecretFieldInput

```
                ┌──────────────┐
                │   PRISTINE   │  (showing server asterisks)
                │              │
                │ type=password│
                │ no eye icon  │
                └──────┬───────┘
                       │
                 user types / clears
                       │
                       ▼
                ┌──────────────┐
                │   DIRTY      │  (user entered new value)
                │              │
                │ type=password│
                │ eye icon ✓   │──── user clicks eye → type=text (reveal)
                │              │◄─── user clicks eye → type=password (hide)
                └──────┬───────┘
                       │
                  form saved
                       │
                       ▼
                ┌──────────────┐
                │   PRISTINE   │  (back to server asterisks)
                │              │
                │ type=password│
                │ no eye icon  │
                └──────────────┘
```

### 4.2 Key UX Rules

1. **Pristine state**: Shows asterisks from server. No eye icon. Cannot reveal server-stored secrets.
2. **Dirty state**: User has typed something. Eye icon appears to toggle visibility of what the user typed.
3. **After save**: Resets to pristine. Server returns new masked value.
4. **Empty secret**: If the server sends `""`, the input is empty (no asterisks). User can type a new value.
5. **Focus behavior**: Clicking into a pristine secret field does NOT auto-clear the asterisks. The user must actively type or select-all+delete.

### 4.3 Component Props

```typescript
interface SecretFieldInputProps {
  /** Field name / key */
  name: string;

  /** Current value (asterisks from server, or user-typed value) */
  value: string;

  /** The original server-provided value (asterisks) for dirty detection */
  serverValue: string;

  /** Standard onChange handler */
  onChange: (name: string, value: string) => void;

  /** Label for the field */
  label?: string;

  /** Placeholder text */
  placeholder?: string;

  /** Whether the field is disabled */
  disabled?: boolean;
}
```

---

## 5. Security Considerations

### 5.1 Threat Model

| Threat | Mitigation |
|--------|-----------|
| Secret leaked via API response | Server never sends real values; only asterisks |
| Secret leaked via browser DevTools/network tab | Only asterisks visible in network responses |
| Secret leaked via client-side state | Client never holds real secrets from server; only user-typed input |
| Asterisks misinterpreted as real value | Server checks `^\*+$` regex on save and keeps old value |
| User intentionally sets value to all asterisks | **Edge case** — see §5.2 |
| MITM intercepts new secret on save | Standard HTTPS/TLS required (out of scope for this pattern) |
| Secret length leaked via asterisk count | Acceptable trade-off for UX — see §5.3 |

### 5.2 Edge Case: Value That Is All Asterisks

If a user genuinely wants to set a secret to a value like `"****"`, the server would interpret this as "unchanged." Mitigation options:

1. **Accept the limitation** — No real credential/token is ever all asterisks. This is the recommended approach.
2. **Use a sentinel value** — Instead of `^\*+$`, use a specific UUID sentinel like `__UNCHANGED_<uuid>__`. More robust but uglier.
3. **Send a separate `changedFields` array** — Client explicitly tells the server which fields were modified. More complex.

**Recommendation**: Option 1. No legitimate API key, password, or token consists solely of asterisks.

### 5.3 Secret Length Exposure

Sending `'*'.repeat(realValue.length)` reveals the length of the secret. For most integration secrets (API keys, tokens), length is not meaningfully sensitive — these are typically fixed-format strings with known lengths (e.g., OpenAI keys are always 51 chars).

If length exposure is a concern for a specific use case:
- Send a fixed number of asterisks (e.g., always 8: `"********"`)
- Trade-off: "unchanged" detection still works, but user loses the visual hint of "something is stored here with this length"

**Recommendation**: Use real-length asterisks for standard integrations. Use fixed-length for extremely sensitive contexts if needed.

### 5.4 Audit Trail

On save, the server should log:
- Which secret fields were changed (field names only, NOT values)
- Who made the change (user ID)
- Timestamp

Never log the actual secret values.

---

## 6. Glow Extraction Plan

### 6.1 What Goes into Glow

| Artifact | Layer | Description |
|----------|-------|-------------|
| `SecretFieldInput` | Client component | React component with dirty detection, eye toggle, password masking |
| `useSecretFields` | Client hook | Hook that manages pristine/dirty state for a set of secret fields |
| `maskSecretValues()` | Server utility | Takes config values + secretFields list, returns masked copy |
| `resolveSecretValues()` | Server utility | On save, merges incoming values with stored values, respecting asterisk convention |
| `SecretFieldInput.scss` / styles | Client styles | Styles for the eye toggle icon and input states |

### 6.2 Integration Steps (for consumers)

#### Server side:
```typescript
import { maskSecretValues, resolveSecretValues } from '@glow/secret-fields';

// In GET handler:
const secretFields = blockSchema.fields
  .filter(f => f.secret)
  .map(f => f.name);

const maskedValues = maskSecretValues(storedValues, secretFields);
return { values: maskedValues, secretFields };

// In PUT handler:
const resolvedValues = resolveSecretValues(
  incomingValues,
  storedValues,
  secretFields
);
await db.save(resolvedValues);
```

#### Client side:
```tsx
import { SecretFieldInput, useSecretFields } from '@glow/secret-fields';

function ConfigForm({ values, secretFields, onSave }) {
  const { fieldProps, getSubmitValues } = useSecretFields(values, secretFields);

  return (
    <form onSubmit={() => onSave(getSubmitValues())}>
      {Object.entries(values).map(([key, value]) =>
        secretFields.includes(key) ? (
          <SecretFieldInput key={key} {...fieldProps(key)} />
        ) : (
          <TextInput key={key} name={key} value={value} />
        )
      )}
    </form>
  );
}
```

### 6.3 Migration Steps for Existing Implementations

1. Replace inline masking logic with `maskSecretValues()` / `resolveSecretValues()` on server
2. Replace custom secret input components with `<SecretFieldInput />` on client
3. Ensure block schemas have `secret: true` on appropriate fields
4. Test: verify asterisks display, new value entry works, unchanged detection works
5. Remove old inline implementations

---

## 7. Testing Checklist

### Server
- [ ] Secret fields are masked with correct-length asterisks in GET response
- [ ] Empty/null secret fields return empty string, not asterisks
- [ ] Non-secret fields are returned as plain text
- [ ] All-asterisk value on save → old value preserved
- [ ] New value on save → new value stored
- [ ] Empty string on save → field cleared
- [ ] Mixed payload (some changed, some unchanged) → correct merge

### Client
- [ ] Secret fields show asterisks (type=password) on load
- [ ] No eye icon in pristine state
- [ ] Typing in secret field clears asterisks and shows eye icon
- [ ] Eye icon toggles between password/text for user-typed value
- [ ] Saving resets to pristine state (asterisks, no eye icon)
- [ ] Non-secret fields show plain text with regular input
- [ ] Tab navigation works correctly between secret and non-secret fields
- [ ] Copy-paste works in dirty state
- [ ] Undo (Ctrl+Z) works correctly in secret fields
- [ ] Form validation works with secret fields

### Security
- [ ] Network responses never contain real secret values
- [ ] Browser memory/state never holds server-side secrets
- [ ] Asterisks are not selectable/copyable in pristine state (optional)
- [ ] No secret values in console logs or error messages

---

## 8. Open Questions for Review

1. **@Yoch Peled (Management)**: What's the versioning/release strategy for adding this to Glow? Should this be a minor or major version bump? Do we need a migration guide for teams already using inline implementations?

2. **@Alex Raif (Security)**: Is the secret-length-via-asterisks exposure acceptable for all our integration types? Should we offer a fixed-length mode as an option?

3. **@Liav Gutman (Security)**: Should we add rate limiting on the PUT endpoint to prevent brute-force secret extraction via timing attacks? Should we require re-authentication before saving secret field changes?

4. **General**: Should `secretFields` support nested paths (e.g., `"oauth.clientSecret"`) or only top-level field names?
