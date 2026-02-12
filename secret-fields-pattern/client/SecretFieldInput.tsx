/**
 * @glow/secret-fields — SecretFieldInput component
 *
 * A form input that handles secret values with the following behavior:
 *
 * PRISTINE (unchanged): Shows asterisks, type=password, no eye icon.
 *   The user cannot reveal server-stored secrets.
 *
 * DIRTY (user typed): Shows user input as password, eye icon to toggle
 *   visibility of what the user typed. Once saved, resets to pristine.
 */

import React, { useState, useCallback, useRef, useEffect } from 'react';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface SecretFieldInputProps {
  /** Field name / key */
  name: string;

  /** Current value (asterisks from server if pristine, or user-typed value) */
  value: string;

  /** The original server-provided value (asterisks) for dirty detection */
  serverValue: string;

  /** Whether the user has modified this field */
  isDirty: boolean;

  /** Standard onChange handler */
  onChange: (name: string, value: string) => void;

  /** Label for the field */
  label?: string;

  /** Placeholder text */
  placeholder?: string;

  /** Whether the field is disabled */
  disabled?: boolean;

  /** Additional CSS class name */
  className?: string;

  /** Test ID for automated testing */
  testId?: string;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export const SecretFieldInput: React.FC<SecretFieldInputProps> = ({
  name,
  value,
  serverValue,
  isDirty,
  onChange,
  label,
  placeholder,
  disabled = false,
  className = '',
  testId,
}) => {
  // Only allow reveal when the user has typed a new value (dirty state)
  const [isRevealed, setIsRevealed] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  // Reset reveal state when field goes back to pristine (e.g., after save)
  useEffect(() => {
    if (!isDirty) {
      setIsRevealed(false);
    }
  }, [isDirty]);

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onChange(name, e.target.value);
    },
    [name, onChange],
  );

  const handleToggleReveal = useCallback(() => {
    setIsRevealed((prev) => !prev);
    // Keep focus on the input after toggling
    inputRef.current?.focus();
  }, []);

  // Determine if the field has a stored value (non-empty asterisks from server)
  const hasStoredValue = serverValue.length > 0;

  // Input type: text only when dirty AND revealed, otherwise always password
  const inputType = isDirty && isRevealed ? 'text' : 'password';

  // Show eye icon only when dirty (user has typed something)
  const showToggle = isDirty;

  return (
    <div
      className={`glow-secret-field ${className}`}
      data-testid={testId ?? `secret-field-${name}`}
    >
      {label && (
        <label
          className="glow-secret-field__label"
          htmlFor={`secret-input-${name}`}
        >
          {label}
        </label>
      )}

      <div className="glow-secret-field__input-wrapper">
        <input
          ref={inputRef}
          id={`secret-input-${name}`}
          type={inputType}
          name={name}
          value={value}
          onChange={handleChange}
          placeholder={placeholder ?? (hasStoredValue ? undefined : 'Enter value...')}
          disabled={disabled}
          className="glow-secret-field__input"
          autoComplete="off"
          data-dirty={isDirty}
          data-has-stored={hasStoredValue}
          aria-label={label ?? name}
        />

        {showToggle && (
          <button
            type="button"
            className="glow-secret-field__toggle"
            onClick={handleToggleReveal}
            disabled={disabled}
            aria-label={isRevealed ? 'Hide value' : 'Show value'}
            tabIndex={-1}
          >
            {isRevealed ? <EyeOffIcon /> : <EyeIcon />}
          </button>
        )}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Icons (inline SVG — replace with Glow icon system)
// ---------------------------------------------------------------------------

const EyeIcon: React.FC = () => (
  <svg
    width="16"
    height="16"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
    <circle cx="12" cy="12" r="3" />
  </svg>
);

const EyeOffIcon: React.FC = () => (
  <svg
    width="16"
    height="16"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24" />
    <line x1="1" y1="1" x2="23" y2="23" />
  </svg>
);
