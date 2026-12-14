"""Payment provider port and the MVP simulated adapter.

A real integration implements PaymentProvider and is passed to create_app; routes
and the ledger do not change. Amounts are integer minor units (kuruş). The
idempotency key is stable per task milestone so a real provider can deduplicate
retries.
"""

from typing import Protocol
from uuid import uuid4


class PaymentProviderError(Exception):
    """The provider rejected or failed a money movement."""


class PaymentProvider(Protocol):
    name: str

    def charge(self, *, payer_id: str, amount_minor: int, idempotency_key: str) -> str:
        """Collect funds from the employer. Returns the provider reference."""

    def payout(self, *, payee_id: str, amount_minor: int, idempotency_key: str) -> str:
        """Pay held funds to the task taker. Returns the provider reference."""

    def refund(self, *, payee_id: str, amount_minor: int, idempotency_key: str) -> str:
        """Return held funds to the employer. Returns the provider reference."""


class SimulatedPaymentProvider:
    """Moves no money. Returns references so the ledger looks like a real one."""

    name = "SIMULATED"

    def charge(self, *, payer_id: str, amount_minor: int, idempotency_key: str) -> str:
        return f"sim_{uuid4().hex}"

    def payout(self, *, payee_id: str, amount_minor: int, idempotency_key: str) -> str:
        return f"sim_{uuid4().hex}"

    def refund(self, *, payee_id: str, amount_minor: int, idempotency_key: str) -> str:
        return f"sim_{uuid4().hex}"
