import { useState } from "react";
import { amount, budgetDraft, formatAmount } from "./domain";
import "./marketplace.css";

type Props = {
  name: "budget" | "minBudgetKurus" | "maxBudgetKurus";
  label: string;
  initialKurus?: number | null;
};

function inserted(field: HTMLInputElement, text: string) {
  return field.value.slice(0, field.selectionStart ?? 0) + text + field.value.slice(field.selectionEnd ?? 0);
}

export function MoneyInput({ name, label, initialKurus }: Props) {
  const required = name === "budget";
  const [value, setValue] = useState(() => initialKurus == null ? "" : formatAmount(initialKurus));
  const [error, setError] = useState("");
  function reject(field: HTMLInputElement) {
    const message = "En fazla iki ondalık basamak kullan. Tutar 100.000 ₺’yi geçemez.";
    field.setCustomValidity(message);
    setError(message);
  }
  function update(field: HTMLInputElement, text: string, blur = false) {
    const draft = budgetDraft(text);
    if (draft === null) return reject(field);
    let next = draft;
    let message = "";
    if (!draft) {
      if (required) message = "Görev için bir bütçe gir.";
    } else {
      try {
        const kurus = amount(draft);
        if (blur) next = formatAmount(kurus);
      } catch (err) {
        message = (err as Error).message;
      }
    }
    setValue(next);
    field.setCustomValidity(message);
    setError(blur ? message : "");
  }
  const hint = name + "-hint";
  return (
    <div className="field money-field">
      <label htmlFor={name}>{label} <span className="sr-only">(₺)</span></label>
      <div className="money-entry">
      <input
        name={name}
        id={name}
        inputMode="decimal"
        placeholder="0,00"
        required={required}
        value={value}
        data-own-error
        aria-invalid={!!error}
        aria-describedby={error || required ? hint : undefined}
        onFocus={() => setValue(budgetDraft(value) ?? value)}
        onBeforeInput={(event) => {
          if (event.data && budgetDraft(inserted(event.currentTarget, event.data)) === null) {
            event.preventDefault();
            reject(event.currentTarget);
          }
        }}
        onPaste={(event) => {
          const pasted = event.clipboardData.getData("text");
          if (budgetDraft(inserted(event.currentTarget, pasted)) === null) {
            event.preventDefault();
            reject(event.currentTarget);
          }
        }}
        onDrop={(event) => {
          event.preventDefault();
          const field = event.currentTarget;
          const text = event.dataTransfer.getData("text");
          if (text) update(field, inserted(field, text));
        }}
        onChange={(event) => update(event.currentTarget, event.currentTarget.value)}
        onBlur={(event) => {
          if (!error || (!required && !value)) update(event.currentTarget, value, true);
        }}
        onInvalid={(event) => setError(event.currentTarget.validationMessage && event.currentTarget.validity.customError
          ? event.currentTarget.validationMessage : "Görev için bir bütçe gir.")}
      />
      <span aria-hidden="true">₺</span>
      </div>
      {error ? (
        <small id={hint} role="alert">{error}</small>
      ) : required && (
        <small id={hint}>1 ₺ – 100.000 ₺</small>
      )}
    </div>
  );
}
