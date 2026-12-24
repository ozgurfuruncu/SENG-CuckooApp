import { useId, useLayoutEffect, useState, type ComponentPropsWithoutRef } from "react";
import { createPortal } from "react-dom";

type Control = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;

const hints: Record<string, string> = {
  activeRole: "Devam etmek için bir profil seç.",
  firstName: "Adını gir.",
  lastName: "Soyadını gir.",
  operatingCity: "Şehrini seç.",
  city: "Görevin yapılacağı şehri seç.",
  email: "Geçerli bir e-posta adresi gir.",
  password: "Parolanı gir.",
  invitationToken: "Sana iletilen kodu gir.",
  title: "En az 5 karakterlik bir görev başlığı yaz.",
  description: "Görevi en az 20 karakterle açıkla.",
  requiredEvidence: "Hangi fotoğrafları istediğini belirt.",
  requestedBy: "Teslim için gelecekte bir tarih seç.",
  budgetKurus: "1 ₺ ile 100.000 ₺ arasında bir bütçe gir.",
  minBudgetKurus: "En düşük tutarı kontrol et.",
  maxBudgetKurus: "En yüksek tutarı kontrol et.",
  privateInstructions: "Özel talimatları en fazla 1.000 karakterle yaz.",
  occupation: "Listeden bir meslek seç.",
  skills: "Listeden geçerli beceriler seç.",
  permission: "Görev için gerekli izinleri aldığını onayla.",
  permissionConfirmed: "Çekim ve paylaşım izinlerini onayla.",
  photos: "Teslim için en az bir fotoğraf seç.",
  notes: "Çekimini en az 10 karakterle açıkla.",
};

export function fieldHint(name: string) {
  return hints[name] ?? "Bu alanı kontrol et.";
}

function issue(field: Control) {
  if (field.name === "requestedBy" && field.value && Date.parse(field.value + ":00+03:00") <= Date.now())
    return fieldHint(field.name);
  if (field.name === "password" && field.validity.tooShort) return "En az 8 karakterlik bir parola gir.";
  if (!field.validity.valid) return fieldHint(field.name);
  if (field.required && field.name !== "password" && !(field instanceof HTMLSelectElement)
    && field.value.trim().length < Math.max(field.minLength, 1)) return fieldHint(field.name);
  return "";
}

type ErrorItem = { field: Control; message: string };

function InlineError({ field, message }: ErrorItem) {
  const id = useId();
  useLayoutEffect(() => {
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-errormessage", id);
    return () => {
      field.removeAttribute("aria-invalid");
      field.removeAttribute("aria-errormessage");
    };
  }, [field, id]);
  const container = field.closest(".field, .check, fieldset") ?? field.parentElement!;
  return createPortal(<small className="field-error" id={id} role="alert">{message}</small>, container);
}

// Preserve native constraints and the caller's FormData, replacing browser-language tooltips.
export function ValidatedForm({ onSubmit, children, ...props }: ComponentPropsWithoutRef<"form">) {
  const [errors, setErrors] = useState<ErrorItem[]>([]);
  return (
    <form {...props} noValidate
      onInput={(e) => {
        props.onInput?.(e);
        const field = e.target as Control;
        if (errors.length) setErrors(errors.filter(item => item.field.name !== field.name));
      }}
      onSubmit={(event) => {
        event.preventDefault();
        const issues = new Map<string, ErrorItem>();
        let first: Control | undefined;
        for (const field of event.currentTarget.elements) {
          if (!(field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement ||
            field instanceof HTMLSelectElement) || !field.willValidate) continue;
          if (field.hasAttribute("data-own-error")) {
            if (!field.checkValidity()) first ??= field;
            continue;
          }
          const message = issue(field);
          if (message && !issues.has(field.name)) {
            issues.set(field.name, { field, message });
            first ??= field;
          }
        }
        setErrors([...issues.values()]);
        if (first) first.focus();
        else onSubmit?.(event);
      }}
    >
      {children}
      {errors.map(item => <InlineError key={item.field.name} {...item} />)}
    </form>
  );
}
