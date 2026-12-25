# Marketplace payments · discussion only

**No implementation approval.** The current invitation pilot operates on task budgets alone. Historical simulation records remain frozen. This proposal creates no provider connection, fee, wallet, payment endpoint or balance in Cuckoo. A future decision must explicitly revise the project boundary and supersede the relevant parts of [ADR-004](ADR-004-photo-pilot.md).

## Proposed participant journey

1. The creator enters a budget and sees a quote. A qualified provider would collect the full agreed amount before publication. Verify that the provider supports collection before a worker is known, how long funds can remain unsettled and how a recipient becomes eligible. If unsupported, revisit the timing with the product owner before designing checkout.
2. The provider confirms collection. Both parties see only confirmed payment status. Do not describe the platform as holding money or providing escrow. Once funded, a change to the budget requires an agreed provider adjustment or reversal and a new quote. Preserve the transaction history even if the creator removes the listing.
3. Assignment and corrections leave settlement pending. Approval requests a provider payout. A successful task review and a settled payout are separate events. Show processing until the provider confirms transfer. Show the gross budget, service fee, any separately agreed deductions and net payout. Keep unsettled and released totals separate.
4. Cancellation, expiry or failure to find an eligible participant requires a documented refund path. Track requested, confirmed and failed refunds separately. A dispute suspends release until resolved. Define responsibility for chargebacks after settlement, unavailable recipients, provider outages, partial refunds and nonrefundable fees.

## Economic question for the product owner

Compare a percentage-only quote with a capped **5% service fee, maximum 500 ₺**. This is a hypothesis. The cap starts at 10,000 ₺ so ordinary tasks use the same percentage and larger tasks have a predictable ceiling.

| Budget | Proposed fee | Illustrative participant amount before other costs |
| ---: | ---: | ---: |
| 750 ₺ | 37.50 ₺ | 712.50 ₺ |
| 10,000 ₺ | 500 ₺ | 9,500 ₺ |
| 100,000 ₺ | 500 ₺ | 99,500 ₺ |

The maximum-budget case leaves only 0.5% to cover costs if the platform absorbs provider fees. Obtain percentage and fixed processing charges, taxes, refund costs and loss estimates across the budget range. Reject the cap if this leaves an unsustainable margin. Agree who bears each charge, rounding in integer kuruş, quote expiry and treatment of existing contracts before approving a price.

## Required evidence for a future decision

- Check the provider's applicable authorizations and scope against [TCMB's institution register](https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB%20TR/Main%20Menu/Temel%20Faaliyetler/Odeme%20Hizmetleri/Odeme%20Kuruluslari). Obtain Turkish legal, tax and privacy review covering platform obligations, payouts to individuals, disclosures, refunds, invoicing and retention.
- Obtain written confirmation of supported marketplace flows. [iyzico's marketplace approval documentation](https://docs.iyzico.com/urunler/pazaryeri/pazaryeri-entegrasyonu/onay) illustrates approval and reversal. It does not establish a commercial agreement or confirm the proposed pre-assignment timing.
- Require hosted payment collection, provider-managed participant onboarding, authenticated notifications, replay-safe event handling, idempotent requests, reconciliation against provider statements and an audit record. Test duplicate, late and out-of-order events, retries, refund failures and recovery without duplicate payouts.
- Assign operators and escalation paths before launch. Exceptional circumstances support and two-way ratings remain [future backlog items](../product-backlog.md).
