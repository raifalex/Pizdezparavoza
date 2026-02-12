/**
 * @glow/secret-fields — Client-side hook
 *
 * Manages pristine/dirty state for secret fields in a config form.
 * Tracks which fields have been edited by the user and provides
 * the correct values for submission.
 */

import { useState, useCallback, useMemo } from 'react';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface SecretFieldState {
  /** Whether the user has modified this field since last load/save */
  isDirty: boolean;
  /** The current display value (asterisks if pristine, user input if dirty) */
  value: string;
  /** The original server-provided value (asterisks or empty) */
  serverValue: string;
}

export interface SecretFieldProps {
  name: string;
  value: string;
  serverValue: string;
  isDirty: boolean;
  onChange: (name: string, value: string) => void;
  label?: string;
  placeholder?: string;
  disabled?: boolean;
}

export interface UseSecretFieldsReturn {
  /** Get props for a SecretFieldInput component */
  fieldProps: (fieldName: string, label?: string, placeholder?: string) => SecretFieldProps;

  /** Get all current form values (with asterisks for unchanged secrets) */
  getSubmitValues: () => Record<string, string>;

  /** Get current value for a specific field */
  getValue: (fieldName: string) => string;

  /** Set value for a specific field programmatically */
  setValue: (fieldName: string, value: string) => void;

  /** Reset all fields to server values (e.g., after save) */
  resetToServer: (newServerValues: Record<string, string>) => void;

  /** Check if any secret field has been modified */
  hasChanges: boolean;

  /** Set of dirty field names */
  dirtyFields: Set<string>;
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

/**
 * Hook to manage secret field state in a config form.
 *
 * @param initialValues - Initial values from the server (secrets are asterisks)
 * @param secretFields - List of field names that are secret
 * @returns Object with field props, submit values, and state management
 */
export function useSecretFields(
  initialValues: Record<string, string>,
  secretFields: string[],
): UseSecretFieldsReturn {
  const secretSet = useMemo(() => new Set(secretFields), [secretFields]);

  // Track server-provided values (asterisks for secrets)
  const [serverValues, setServerValues] = useState<Record<string, string>>(initialValues);

  // Track current form values (may differ from server values when user edits)
  const [formValues, setFormValues] = useState<Record<string, string>>(initialValues);

  // Track which fields the user has modified
  const [dirtyFields, setDirtyFields] = useState<Set<string>>(new Set());

  const onChange = useCallback(
    (name: string, value: string) => {
      setFormValues((prev) => ({ ...prev, [name]: value }));

      if (secretSet.has(name)) {
        setDirtyFields((prev) => {
          const next = new Set(prev);
          next.add(name);
          return next;
        });
      }
    },
    [secretSet],
  );

  const fieldProps = useCallback(
    (fieldName: string, label?: string, placeholder?: string): SecretFieldProps => ({
      name: fieldName,
      value: formValues[fieldName] ?? '',
      serverValue: serverValues[fieldName] ?? '',
      isDirty: dirtyFields.has(fieldName),
      onChange,
      label,
      placeholder,
    }),
    [formValues, serverValues, dirtyFields, onChange],
  );

  const getSubmitValues = useCallback((): Record<string, string> => {
    const result: Record<string, string> = {};

    for (const [key, value] of Object.entries(formValues)) {
      if (secretSet.has(key) && !dirtyFields.has(key)) {
        // Unchanged secret: send original asterisks so server knows to keep old value
        result[key] = serverValues[key] ?? '';
      } else {
        result[key] = value;
      }
    }

    return result;
  }, [formValues, serverValues, secretSet, dirtyFields]);

  const getValue = useCallback(
    (fieldName: string): string => formValues[fieldName] ?? '',
    [formValues],
  );

  const setValue = useCallback(
    (fieldName: string, value: string) => {
      onChange(fieldName, value);
    },
    [onChange],
  );

  const resetToServer = useCallback((newServerValues: Record<string, string>) => {
    setServerValues(newServerValues);
    setFormValues(newServerValues);
    setDirtyFields(new Set());
  }, []);

  const hasChanges = useMemo(() => dirtyFields.size > 0, [dirtyFields]);

  return {
    fieldProps,
    getSubmitValues,
    getValue,
    setValue,
    resetToServer,
    hasChanges,
    dirtyFields,
  };
}
