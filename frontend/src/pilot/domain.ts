export const categories = {
  VEHICLE_PHOTO_CHECK: "Araç dış görünümü",
  STOREFRONT_PHOTO: "Mağaza ve vitrin",
  PRODUCT_PHOTO: "Ürün fotoğrafı",
};
export const statuses = {
  OPEN: "Başvuruya açık",
  ASSIGNED: "Görevli seçildi",
  EVIDENCE_SUBMITTED: "İncelemede",
  REVISION_REQUESTED: "Düzeltme istendi",
  COMPLETED: "Tamamlandı",
  CANCELLED: "İptal edildi",
  EXPIRED: "Süresi doldu",
};
export const results = {
  PENDING: "Bekliyor",
  ACCEPTED: "Kabul edildi",
  REJECTED: "Seçilmedi",
  WITHDRAWN: "Geri çekildi",
  CANCELLED: "İptal edildi",
};
export interface Task {
  id: string;
  employerId: string;
  assignedWorkerId: string | null;
  title: string;
  description: string;
  city: string;
  category: keyof typeof categories;
  status: keyof typeof statuses;
  budgetKurus: number | null;
  version: number;
  requiredEvidence: string;
  privateInstructions: string | null;
  requestedBy: string | null;
  createdAt: string;
  applicationStatus: keyof typeof results | null;
  applicationCount: number | null;
  cancellationReason: string | null;
  inactivityWarning: boolean;
  canViewThread: boolean;
}
export interface ApplicantProfile {
  operatingCity: string | null;
  description: string;
  occupation: string | null;
  skills: string[];
  preferredTaskTypes: (keyof typeof categories)[];
}
export interface Application {
  id: string;
  workerId: string;
  workerName: string | null;
  workerProfile: ApplicantProfile | null;
  hasAvatar: boolean;
  note: string | null;
  task: Task | null;
  status: keyof typeof results;
  submittedAt: string;
}
const minimumKurus = 100;
const maximumKurus = 10_000_000;
export function budgetFilter(input: string | null) {
  if (!input || !/^\d+$/.test(input)) return undefined;
  const kurus = Number(input);
  return kurus >= minimumKurus && kurus <= maximumKurus ? kurus : undefined;
}
function ungroup(value: string) {
  // Require a decimal comma after grouping. A bare "1.234" could be a mistyped decimal.
  return /^[1-9]\d{0,2}\.\d{3},\d{1,2}$/.test(value) ? value.replace(".", "") : value;
}
export function budgetDraft(input: string): string | null {
  const value = ungroup(input);
  if (!value) return "";
  const match = /^(\d{1,6})(?:[.,](\d{0,2}))?$/.exec(value);
  if (!match || Number(match[1]) * 100 + Number((match[2] || "").padEnd(2, "0")) > maximumKurus) return null;
  return value;
}
export function amount(input: string): number {
  const normalized = ungroup(input.trim());
  const parts = /^(\d{1,6})(?:[.,](\d{1,2}))?$/.exec(normalized);
  if (!parts) throw new Error("Tutarı 750,50 veya 1.250,50 biçiminde gir.");
  const result = Number(parts[1]) * 100 + Number((parts[2] || "").padEnd(2, "0"));
  if (result < minimumKurus || result > maximumKurus) throw new Error("1 ₺ ile 100.000 ₺ arasında bir tutar gir.");
  return result;
}
const lira = new Intl.NumberFormat("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const formatAmount = (kurus: number) => lira.format(kurus / 100);
export const money = (value: number | null) =>
  value === null
    ? "Bütçe belirtilmemiş"
    : new Intl.NumberFormat("tr-TR", {
        style: "currency",
        currency: "TRY",
        minimumFractionDigits: value % 100 ? 2 : 0,
      }).format(value / 100);
export const date = (iso: string) =>
  new Intl.DateTimeFormat("tr-TR", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "Europe/Istanbul",
  }).format(new Date(iso));
export function listingSort(scope: "created" | "assigned" | "discover", sort: string | null) {
  if (sort === "newest" || sort === "deadline") return sort;
  return scope === "created" ? "activity" : "newest";
}
export function filters(fields: FormData) {
  const params = new URLSearchParams();
  for (const name of ["city", "category", "status", "sort", "scope"]) {
    const value = fields.get(name);
    if (value) params.set(name, String(value));
  }
  for (const key of ["minBudgetKurus", "maxBudgetKurus"]) {
    const value = fields.get(key);
    if (value) params.set(key, String(amount(String(value))));
  }
  if (Number(params.get("minBudgetKurus")) > Number(params.get("maxBudgetKurus") || maximumKurus))
    throw new Error("En yüksek tutar, en düşük tutardan küçük olamaz.");
  return params;
}
