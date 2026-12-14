// Turkish UI errors. Only known API codes select specific copy.
import type { ApiError } from "../mock/types.ts";
import type { ClientFailure } from "./client.ts";

export const MESSAGES = {
  fixFields: "İşaretli alanları kontrol edin.",
  rejected:
    "Girdiğiniz bilgiler kabul edilmedi. Alanları kontrol edip tekrar deneyin.",
  duplicateEmail: "Bu e-posta adresiyle bir hesap zaten var. Giriş yapın.",
  duplicateEmailField: "Bu e-posta adresi kayıtlı.",
  badCredentials: "E-posta veya şifre hatalı.",
  sessionExpired: "Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.",
  forbidden: "Bu işlem için yetkiniz yok.",
  network: "Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.",
  unexpected: "İşlem tamamlanamadı. Lütfen tekrar deneyin.",
  invalidResponse:
    "Sunucudan beklenmeyen bir yanıt alındı. Lütfen tekrar deneyin.",
  registered: "Hesabınız oluşturuldu. Giriş yapabilirsiniz.",
} as const;

export function toUiError(failure: ClientFailure): ApiError {
  if (failure.kind === "network")
    return { code: "UNAVAILABLE", message: MESSAGES.network };
  if (failure.kind === "invalid-response")
    return { code: "UNAVAILABLE", message: MESSAGES.invalidResponse };
  switch (failure.problem?.code) {
    case "INVALID_INPUT":
      return { code: "VALIDATION_ERROR", message: MESSAGES.rejected };
    case "INVALID_CREDENTIALS":
      return { code: "UNAUTHORIZED", message: MESSAGES.badCredentials };
    case "AUTHENTICATION_REQUIRED":
      return { code: "UNAUTHORIZED", message: MESSAGES.sessionExpired };
    case "FORBIDDEN":
      return { code: "FORBIDDEN", message: MESSAGES.forbidden };
    case "EMAIL_ALREADY_REGISTERED":
      return {
        code: "CONFLICT",
        message: MESSAGES.duplicateEmail,
        fields: { email: MESSAGES.duplicateEmailField },
      };
    case "OPERATING_CITY_REQUIRED":
      return { code: "VALIDATION_ERROR", message: "Başvurmadan önce profilinize çalışma şehrinizi ekleyin." };
    case "APPLICATION_ALREADY_EXISTS":
      return { code: "CONFLICT", message: "Bu göreve zaten başvurdunuz." };
    case "TASK_NOT_OPEN":
      return { code: "CONFLICT", message: "Bu görev artık yeni işleme açık değil." };
    case "PAYMENT_FUNDING_CONFLICT":
      return { code: "CONFLICT", message: "Ödeme görevin mevcut durumunda yapılamaz." };
    case "PAYMENT_PROVIDER_ERROR":
      return { code: "UNAVAILABLE", message: "Ödeme sağlayıcısı işlemi tamamlayamadı; hiçbir değişiklik yapılmadı. Tekrar deneyin." };
    case "APPLICATION_NOT_FOUND":
      return { code: "NOT_FOUND", message: "Başvuru bulunamadı." };
    case "TASK_NOT_FOUND":
      return { code: "NOT_FOUND", message: "Görev bulunamadı." };
    case "EVIDENCE_SUBMISSION_CONFLICT":
      return { code: "CONFLICT", message: "Görevin mevcut durumunda kanıt gönderilemez." };
    case "EVIDENCE_REVIEW_CONFLICT":
      return { code: "CONFLICT", message: "Kanıt veya görev durumu değişti. Güncel gönderimi kontrol edin." };
    case "EVIDENCE_PHOTO_NOT_FOUND":
      return { code: "NOT_FOUND", message: "Kanıt fotoğrafı bulunamadı." };
    default:
      return { code: "UNAVAILABLE", message: MESSAGES.unexpected };
  }
}
