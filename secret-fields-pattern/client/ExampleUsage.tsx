/**
 * Example: Using the secret fields pattern in an integration config form.
 *
 * This shows how a consumer would integrate @glow/secret-fields
 * into a typical block configuration form.
 */

import React, { useCallback, useState } from 'react';
import { SecretFieldInput, useSecretFields } from './index';

// ---------------------------------------------------------------------------
// Types (from your API)
// ---------------------------------------------------------------------------

interface ConfigResponse {
  values: Record<string, string>;
  secretFields: string[];
}

interface FieldSchema {
  name: string;
  label: string;
  placeholder?: string;
  secret?: boolean;
}

// ---------------------------------------------------------------------------
// Example: Integration Block Config Form
// ---------------------------------------------------------------------------

// Schema defines all fields — the `secret` flag is the source of truth
const BLOCK_FIELDS: FieldSchema[] = [
  { name: 'clientId', label: 'Client ID', placeholder: 'Enter client ID' },
  { name: 'clientSecret', label: 'Client Secret', placeholder: 'Enter client secret', secret: true },
  { name: 'tenantId', label: 'Tenant ID', placeholder: 'Enter tenant ID' },
  { name: 'apiKey', label: 'API Key', placeholder: 'Enter API key', secret: true },
  { name: 'webhookUrl', label: 'Webhook URL', placeholder: 'https://...' },
];

interface IntegrationConfigFormProps {
  /** Initial config from server (secrets are already masked with asterisks) */
  config: ConfigResponse;
  /** Save handler */
  onSave: (values: Record<string, string>) => Promise<ConfigResponse>;
}

export const IntegrationConfigForm: React.FC<IntegrationConfigFormProps> = ({
  config,
  onSave,
}) => {
  const [saving, setSaving] = useState(false);

  // useSecretFields manages all the pristine/dirty state
  const { fieldProps, getSubmitValues, resetToServer, hasChanges } = useSecretFields(
    config.values,
    config.secretFields,
  );

  // Track non-secret field values separately (or combine into one state)
  const [nonSecretValues, setNonSecretValues] = useState<Record<string, string>>(config.values);

  const handleNonSecretChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setNonSecretValues((prev) => ({ ...prev, [name]: value }));
  }, []);

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      setSaving(true);

      try {
        // getSubmitValues() returns correct values:
        // - Unchanged secrets → original asterisks (server keeps old value)
        // - Changed secrets → new user-typed value
        // - Non-secret fields → current value
        const secretValues = getSubmitValues();
        const allValues = { ...nonSecretValues, ...secretValues };

        // Save and get new config (with re-masked values)
        const newConfig = await onSave(allValues);

        // Reset to new server state (asterisks for secrets)
        resetToServer(newConfig.values);
        setNonSecretValues(newConfig.values);
      } finally {
        setSaving(false);
      }
    },
    [getSubmitValues, nonSecretValues, onSave, resetToServer],
  );

  return (
    <form onSubmit={handleSubmit} className="integration-config-form">
      {BLOCK_FIELDS.map((field) =>
        config.secretFields.includes(field.name) ? (
          // Secret field → use SecretFieldInput
          <SecretFieldInput
            key={field.name}
            {...fieldProps(field.name, field.label, field.placeholder)}
          />
        ) : (
          // Non-secret field → regular text input
          <div key={field.name} className="form-field">
            <label htmlFor={field.name}>{field.label}</label>
            <input
              id={field.name}
              type="text"
              name={field.name}
              value={nonSecretValues[field.name] ?? ''}
              onChange={handleNonSecretChange}
              placeholder={field.placeholder}
              disabled={saving}
            />
          </div>
        ),
      )}

      <button type="submit" disabled={saving}>
        {saving ? 'Saving...' : 'Save Configuration'}
      </button>
    </form>
  );
};
