import { test } from "node:test";
import assert from "node:assert/strict";
import { amount, budgetFilter, formatAmount, filters, listingSort, money, date, categories, budgetDraft } from "../src/pilot/domain.ts";

test("budget drafts allow temporary decimal edits and normalize grouped paste without changing scale", () => {
  for (const draft of ["", "0", "7", "750,", "750.", "750,5", "0.09", "100000,00"])
    assert.equal(budgetDraft(draft), draft);
  assert.equal(budgetDraft("1.250,50"), "1250,50");
  for (const invalid of ["-1", "₺7", "5e1", "1.234", "5,55,0", "1234567", "100000,01", "5 0", "+3", "1a"])
    assert.equal(budgetDraft(invalid), null);
});

for (const bad of [
  "",
  "-1",
  "0",
  "0,99",
  "12,345",
  "NaN",
  "1e4",
  "1.234",
  "1.250,123",
  "01.250,50",
  "1,250.50",
  "1.20,50",
  "1.2.50,50",
  "100.000,01",
  "-1.000,00",
  "750,",
  "1 000",
  "100000,01",
  "∞",
  ".5",
  "+2",
  "1000000",
]) {
  test("rejects unsupported budget " + JSON.stringify(bad), () => assert.throws(() => amount(bad)));
}
for (const [raw, expected] of [
  ["1", 100],
  ["1,1", 110],
  ["15,01", 1501],
  ["15.01", 1501],
  ["750", 75000],
  ["1.000,00", 100000],
  ["1.250,50", 125050],
  ["1.250,5", 125050],
  ["100.000,00", 10000000],
  ["100000", 10000000],
] as const) {
  test("converts lira to exact kuruş " + raw, () => assert.equal(amount(raw), expected));
}
test("displayed Turkish amounts round-trip to the same integer kuruş", () => {
  assert.equal(formatAmount(125050), "1.250,50");
  assert.equal(formatAmount(75000), "750,00");
  for (const kurus of [100, 101, 99999, 100000, 125050, 9999999, 10000000]) {
    assert.equal(amount(formatAmount(kurus)), kurus);
  }
});
test("budget filters restore integer kuruş without coercing malformed URL values", () => {
  assert.equal(budgetFilter("125050"), 125050);
  for (const invalid of [null, "", "0", "-100", "1e3", "NaN", "750.50", "10000001"]) {
    assert.equal(budgetFilter(invalid), undefined);
  }
});
test("only creator listings use activity, with explicit ordering preserved", () => {
  assert.equal(listingSort("created", null), "activity");
  assert.equal(listingSort("created", "newest"), "newest");
  assert.equal(listingSort("created", "deadline"), "deadline");
  for (const scope of ["discover", "assigned"] as const) {
    assert.equal(listingSort(scope, null), "newest");
    assert.equal(listingSort(scope, "activity"), "newest");
    assert.equal(listingSort(scope, "deadline"), "deadline");
  }
});
test("creator filters preserve sort and skip optional blank monetary bounds", () => {
  const form = new FormData();
  form.set("scope", "created");
  form.set("sort", "activity");
  form.set("minBudgetKurus", "");
  form.set("maxBudgetKurus", "2.000,50");
  assert.deepEqual(Object.fromEntries(filters(form)), {
    scope: "created",
    sort: "activity",
    maxBudgetKurus: "200050",
  });
});
test("filters combine without losing Turkish city or category", () => {
  const form = new FormData();
  form.set("city", "İzmir");
  form.set("category", "PRODUCT_PHOTO");
  form.set("minBudgetKurus", "7,99");
  form.set("maxBudgetKurus", "8");
  assert.deepEqual(Object.fromEntries(filters(form)), {
    city: "İzmir",
    category: "PRODUCT_PHOTO",
    minBudgetKurus: "799",
    maxBudgetKurus: "800",
  });
  form.set("maxBudgetKurus", "7");
  assert.throws(() => filters(form));
  assert.equal(filters(new FormData()).toString(), "");
});
test("shows local date, amounts and coordinated categories", () => {
  assert.match(date("2026-01-01T09:05:00Z"), /12:05/);
  assert.match(money(75001), /750,01/);
  assert.equal(Object.keys(categories).length, 3);
});
