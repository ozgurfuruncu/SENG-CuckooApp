import type { PaymentStatus } from "./types";

/** Amounts in TRY for one task under the ADR-003 simulated milestone split. */
export interface PaymentBreakdown {
  total: number;
  firstHalf: number;
  secondHalf: number;
  funded: number;
  releasedToTaker: number;
  held: number;
  refundedToEmployer: number;
}

/**
 * Mirrors the backend ledger in kuruş: the first half is floor(total / 2) and the
 * second half is the remainder (PAY-3). Display only: it moves no money.
 */
export function paymentBreakdown(
  proposedCompensation: number,
  status: PaymentStatus,
): PaymentBreakdown {
  const total = Math.round(proposedCompensation * 100);
  const first = Math.floor(total / 2);
  const second = total - first;
  const funded = status === "NOT_FUNDED" ? 0 : total;
  const released =
    status === "FULLY_RELEASED" ? total : status === "NOT_FUNDED" ? 0 : first;
  const refunded = status === "REMAINDER_REFUNDED" ? second : 0;
  return {
    total: total / 100,
    firstHalf: first / 100,
    secondHalf: second / 100,
    funded: funded / 100,
    releasedToTaker: released / 100,
    held: (funded - released - refunded) / 100,
    refundedToEmployer: refunded / 100,
  };
}
