// The same rules as AuthRequests.PASSWORD_REGEX of the backend (8–72, lower, upper, digit).
export const passwordRules = (value) => [
  { label: 'Tối thiểu 8 ký tự', ok: value.length >= 8 && value.length <= 72 },
  { label: 'Có chữ hoa và chữ thường', ok: /[a-z]/.test(value) && /[A-Z]/.test(value) },
  { label: 'Có ít nhất 1 chữ số', ok: /\d/.test(value) },
];

export const isStrongPassword = (value) => passwordRules(value).every((r) => r.ok);

export const PASSWORD_ERROR = 'Tối thiểu 8 ký tự, gồm chữ hoa, chữ thường và số.';
export const MISMATCH_ERROR = 'Mật khẩu nhập lại không khớp.';

/** { field: message } from a VALIDATION_ERROR answer. */
export const fieldErrors = (err) => Object.fromEntries((err?.details || []).map((d) => [d.field, d.message]));
