/**
 * @glow/secret-fields — Server entry point
 */

export {
  maskSecretValues,
  maskSecretValuesFixedLength,
  resolveSecretValues,
  extractSecretFieldNames,
  isUnchangedSecret,
} from './secretFields';

export type { SecretFieldsConfig } from './secretFields';
