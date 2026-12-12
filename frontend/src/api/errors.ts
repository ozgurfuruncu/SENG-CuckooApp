// Turkish UI errors for US-01 failures. The UI maps by HTTP status and never shows the
// server's title/detail (open decision D10 in docs/specs/US-01-ui-mapping.md): the
// contract defines no identity `code` values yet.
import type { ApiError } from "../mock/types.ts";
import type { ClientFailure, Operation } from "./client.ts";

export const MESSAGES = {
  fixFields: "İşaretli alanları kontrol edin.",
  rejected:
    "Girdiğiniz bilgiler kabul edilmedi. Alanları kontrol edip tekrar deneyin.",
  duplicateEmail: "Bu e-posta adresiyle bir hesap zaten var. Giriş yapın.",
  duplicateEmailField: "Bu e-posta adresi kayıtlı.",
  badCredentials: "E-posta veya parola hatalı.",
  sessionExpired: "Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.",
  forbidden: "Bu işlem için yetkiniz yok.",
  conflict: "İşlem mevcut durumla çakışıyor. Sayfayı yenileyip tekrar deneyin.",
  network: "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.",
  server: "Beklenmeyen bir sunucu hatası oluştu. Lütfen tekrar deneyin.",
  invalidResponse:
    "Sunucudan beklenmeyen bir yanıt alındı. Lütfen tekrar deneyin.",
  registeredButSignInFailed:
    "Hesabınız oluşturuldu ancak giriş yapılamadı. Lütfen giriş yapın.",
} as const;

export function toUiError(op: Operation, failure: ClientFailure): ApiError {
  if (failure.kind === "network")
    return { code: "UNAVAILABLE", message: MESSAGES.network };
  if (failure.kind === "invalid-response")
    return { code: "UNAVAILABLE", message: MESSAGES.invalidResponse };
  switch (failure.status) {
    case 400:
    case 422: // Not in the contract; FastAPI's default validation status (M15).
      return { code: "VALIDATION_ERROR", message: MESSAGES.rejected };
    case 401:
      return {
        code: "UNAUTHORIZED",
        message:
          op === "createSession"
            ? MESSAGES.badCredentials
            : MESSAGES.sessionExpired,
      };
    case 403:
      return { code: "FORBIDDEN", message: MESSAGES.forbidden };
    case 409:
      return op === "registerUser"
        ? {
            code: "CONFLICT",
            message: MESSAGES.duplicateEmail,
            fields: { email: MESSAGES.duplicateEmailField },
          }
        : { code: "CONFLICT", message: MESSAGES.conflict };
    default:
      return { code: "UNAVAILABLE", message: MESSAGES.server };
  }
}
