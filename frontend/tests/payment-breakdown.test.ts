import assert from "node:assert/strict";
import test from "node:test";

import { paymentBreakdown } from "../src/mock/payment.ts";

test("an unfunded task shows the planned split and no money moved (PAY-1, PAY-3)", () => {
  assert.deepEqual(paymentBreakdown(450, "NOT_FUNDED"), {
    total: 450,
    firstHalf: 225,
    secondHalf: 225,
    funded: 0,
    releasedToTaker: 0,
    held: 0,
    refundedToEmployer: 0,
  });
});

test("an odd kuruş total gives the first half floor(total / 2) and the remainder to the second (PAY-3)", () => {
  const split = paymentBreakdown(100.05, "FIRST_HALF_RELEASED");
  assert.equal(split.firstHalf, 50.02);
  assert.equal(split.secondHalf, 50.03);
  assert.equal(split.releasedToTaker, 50.02);
  assert.equal(split.held, 50.03);
  assert.equal(split.funded, 100.05);
});

test("approval releases the held half and nothing stays held (PAY-5)", () => {
  const split = paymentBreakdown(300, "FULLY_RELEASED");
  assert.equal(split.releasedToTaker, 300);
  assert.equal(split.held, 0);
  assert.equal(split.refundedToEmployer, 0);
});

test("a refunded remainder keeps the released half with the taker (PAY-8)", () => {
  const split = paymentBreakdown(300.01, "REMAINDER_REFUNDED");
  assert.equal(split.releasedToTaker, 150);
  assert.equal(split.refundedToEmployer, 150.01);
  assert.equal(split.held, 0);
  assert.equal(split.funded, 300.01);
});

test("a zero-amount task never shows held or refunded money", () => {
  for (const status of ["NOT_FUNDED", "FIRST_HALF_RELEASED", "FULLY_RELEASED", "REMAINDER_REFUNDED"] as const) {
    const split = paymentBreakdown(0, status);
    assert.equal(split.held, 0, status);
    assert.equal(split.refundedToEmployer, 0, status);
    assert.equal(split.releasedToTaker, 0, status);
  }
});
