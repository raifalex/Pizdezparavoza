/**
 * @glow/secret-fields — Server-side utilities
 *
 * Provides masking and resolution logic for secret fields in config forms.
 * The server is the single source of truth for which fields are secret.
 */

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface SecretFieldsConfig {
  /**
   * List of field names that are considered secret (passwords, tokens, etc.)
   * Defined by the block schema / field definition on the server.
   */
  secretFields: string[];
}

// ---------------------------------------------------------------------------
// Masking (for GET responses)
// ---------------------------------------------------------------------------

const ASTERISK = '*';

/**
 * Mask secret field values before sending to the client.
 *
 * - Secret fields with a stored value → replaced with asterisks matching the value's length
 * - Secret fields that are empty/null/undefined → empty string
 * - Non-secret fields → returned as-is
 *
 * @param storedValues - The real config values from the database
 * @param secretFields - List of field names that are secret
 * @returns A new object with secret values replaced by asterisks
 */
export function maskSecretValues(
  storedValues: Record<string, string>,
  secretFields: string[],
): Record<string, string> {
  const secretSet = new Set(secretFields);
  const masked: Record<string, string> = {};

  for (const [key, value] of Object.entries(storedValues)) {
    if (!secretSet.has(key)) {
      masked[key] = value;
      continue;
    }

    // Secret field: mask or empty
    if (value != null && value.length > 0) {
      masked[key] = ASTERISK.repeat(value.length);
    } else {
      masked[key] = '';
    }
  }

  return masked;
}

/**
 * Variant of maskSecretValues that uses a fixed asterisk length instead of
 * the real value's length. Use this when secret length exposure is a concern.
 *
 * @param storedValues - The real config values from the database
 * @param secretFields - List of field names that are secret
 * @param fixedLength - Number of asterisks to use (default: 8)
 * @returns A new object with secret values replaced by fixed-length asterisks
 */
export function maskSecretValuesFixedLength(
  storedValues: Record<string, string>,
  secretFields: string[],
  fixedLength: number = 8,
): Record<string, string> {
  const secretSet = new Set(secretFields);
  const masked: Record<string, string> = {};
  const fixedMask = ASTERISK.repeat(fixedLength);

  for (const [key, value] of Object.entries(storedValues)) {
    if (!secretSet.has(key)) {
      masked[key] = value;
      continue;
    }

    masked[key] = value != null && value.length > 0 ? fixedMask : '';
  }

  return masked;
}

// ---------------------------------------------------------------------------
// Resolution (for PUT/save requests)
// ---------------------------------------------------------------------------

const ALL_ASTERISKS_REGEX = /^\*+$/;

/**
 * Resolve incoming values on save, preserving unchanged secrets.
 *
 * For secret fields:
 * - If the incoming value is all asterisks → keep the old stored value (unchanged)
 * - If the incoming value is empty → clear the field
 * - Otherwise → use the new value
 *
 * For non-secret fields:
 * - Always use the incoming value
 *
 * @param incomingValues - Values submitted by the client
 * @param storedValues - Current values in the database
 * @param secretFields - List of field names that are secret
 * @returns Resolved values ready to be saved to the database
 */
export function resolveSecretValues(
  incomingValues: Record<string, string>,
  storedValues: Record<string, string>,
  secretFields: string[],
): Record<string, string> {
  const secretSet = new Set(secretFields);
  const resolved: Record<string, string> = {};

  for (const [key, value] of Object.entries(incomingValues)) {
    if (!secretSet.has(key)) {
      // Non-secret: save as-is
      resolved[key] = value;
      continue;
    }

    if (ALL_ASTERISKS_REGEX.test(value)) {
      // All asterisks: user didn't change this field → keep old value
      resolved[key] = storedValues[key] ?? '';
    } else {
      // New value provided (or cleared)
      resolved[key] = value;
    }
  }

  return resolved;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/**
 * Build a secretFields list from a field schema definition.
 * Useful when your block/form schema marks fields with `secret: true`.
 *
 * @param schema - Array of field definitions
 * @returns Array of field names that are marked as secret
 */
export function extractSecretFieldNames(
  schema: Array<{ name: string; secret?: boolean }>,
): string[] {
  return schema.filter((f) => f.secret === true).map((f) => f.name);
}

/**
 * Check whether a value looks like an unchanged masked secret (all asterisks).
 */
export function isUnchangedSecret(value: string): boolean {
  return ALL_ASTERISKS_REGEX.test(value);
}
