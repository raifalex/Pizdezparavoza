import {
  maskSecretValues,
  maskSecretValuesFixedLength,
  resolveSecretValues,
  extractSecretFieldNames,
  isUnchangedSecret,
} from './secretFields';

// ---------------------------------------------------------------------------
// maskSecretValues
// ---------------------------------------------------------------------------

describe('maskSecretValues', () => {
  it('masks secret fields with asterisks matching value length', () => {
    const stored = { clientId: 'abc', apiKey: 'sk-12345678', domain: 'example.com' };
    const result = maskSecretValues(stored, ['apiKey']);

    expect(result.clientId).toBe('abc');
    expect(result.apiKey).toBe('**********'); // 10 chars
    expect(result.domain).toBe('example.com');
  });

  it('returns empty string for empty/null secret fields', () => {
    const stored = { apiKey: '', token: undefined as unknown as string };
    const result = maskSecretValues(stored, ['apiKey', 'token']);

    expect(result.apiKey).toBe('');
  });

  it('does not mask non-secret fields', () => {
    const stored = { clientId: 'my-client', secret: 'my-secret' };
    const result = maskSecretValues(stored, ['secret']);

    expect(result.clientId).toBe('my-client');
    expect(result.secret).toBe('*********'); // 9 chars
  });

  it('handles empty secretFields list', () => {
    const stored = { a: '1', b: '2' };
    const result = maskSecretValues(stored, []);

    expect(result).toEqual({ a: '1', b: '2' });
  });

  it('handles empty stored values', () => {
    const result = maskSecretValues({}, ['apiKey']);
    expect(result).toEqual({});
  });
});

// ---------------------------------------------------------------------------
// maskSecretValuesFixedLength
// ---------------------------------------------------------------------------

describe('maskSecretValuesFixedLength', () => {
  it('masks with fixed-length asterisks regardless of real value length', () => {
    const stored = { apiKey: 'sk-12345678' };
    const result = maskSecretValuesFixedLength(stored, ['apiKey'], 8);

    expect(result.apiKey).toBe('********');
  });

  it('defaults to 8 asterisks', () => {
    const stored = { apiKey: 'short' };
    const result = maskSecretValuesFixedLength(stored, ['apiKey']);

    expect(result.apiKey).toBe('********');
  });

  it('returns empty string for empty secret fields', () => {
    const stored = { apiKey: '' };
    const result = maskSecretValuesFixedLength(stored, ['apiKey']);

    expect(result.apiKey).toBe('');
  });
});

// ---------------------------------------------------------------------------
// resolveSecretValues
// ---------------------------------------------------------------------------

describe('resolveSecretValues', () => {
  const storedValues = {
    clientId: 'old-client',
    apiKey: 'sk-real-secret-key',
    domain: 'old-domain.com',
  };
  const secretFields = ['apiKey'];

  it('preserves old value when incoming is all asterisks', () => {
    const incoming = { clientId: 'new-client', apiKey: '******************', domain: 'new.com' };
    const result = resolveSecretValues(incoming, storedValues, secretFields);

    expect(result.apiKey).toBe('sk-real-secret-key');
    expect(result.clientId).toBe('new-client');
    expect(result.domain).toBe('new.com');
  });

  it('saves new secret value when provided', () => {
    const incoming = { apiKey: 'sk-brand-new-key' };
    const result = resolveSecretValues(incoming, storedValues, secretFields);

    expect(result.apiKey).toBe('sk-brand-new-key');
  });

  it('clears secret field when empty string is sent', () => {
    const incoming = { apiKey: '' };
    const result = resolveSecretValues(incoming, storedValues, secretFields);

    expect(result.apiKey).toBe('');
  });

  it('handles non-secret fields as-is', () => {
    const incoming = { clientId: 'updated', domain: 'updated.com' };
    const result = resolveSecretValues(incoming, storedValues, secretFields);

    expect(result.clientId).toBe('updated');
    expect(result.domain).toBe('updated.com');
  });

  it('returns empty string for asterisks when no stored value exists', () => {
    const incoming = { apiKey: '********' };
    const result = resolveSecretValues(incoming, {}, secretFields);

    expect(result.apiKey).toBe('');
  });

  it('handles mixed changed and unchanged secret fields', () => {
    const stored = { key1: 'secret1', key2: 'secret2', key3: 'secret3' };
    const incoming = { key1: '*******', key2: 'new-secret2', key3: '*******' };
    const result = resolveSecretValues(incoming, stored, ['key1', 'key2', 'key3']);

    expect(result.key1).toBe('secret1');     // unchanged
    expect(result.key2).toBe('new-secret2'); // updated
    expect(result.key3).toBe('secret3');     // unchanged
  });
});

// ---------------------------------------------------------------------------
// extractSecretFieldNames
// ---------------------------------------------------------------------------

describe('extractSecretFieldNames', () => {
  it('extracts names of fields marked as secret', () => {
    const schema = [
      { name: 'clientId', secret: false },
      { name: 'apiKey', secret: true },
      { name: 'domain' },
      { name: 'token', secret: true },
    ];

    expect(extractSecretFieldNames(schema)).toEqual(['apiKey', 'token']);
  });

  it('returns empty array when no fields are secret', () => {
    const schema = [{ name: 'clientId' }, { name: 'domain' }];
    expect(extractSecretFieldNames(schema)).toEqual([]);
  });
});

// ---------------------------------------------------------------------------
// isUnchangedSecret
// ---------------------------------------------------------------------------

describe('isUnchangedSecret', () => {
  it('returns true for all-asterisk strings', () => {
    expect(isUnchangedSecret('***')).toBe(true);
    expect(isUnchangedSecret('*')).toBe(true);
    expect(isUnchangedSecret('**********')).toBe(true);
  });

  it('returns false for non-asterisk strings', () => {
    expect(isUnchangedSecret('abc')).toBe(false);
    expect(isUnchangedSecret('***abc')).toBe(false);
    expect(isUnchangedSecret('abc***')).toBe(false);
    expect(isUnchangedSecret('')).toBe(false);
    expect(isUnchangedSecret('sk-12345')).toBe(false);
  });
});
