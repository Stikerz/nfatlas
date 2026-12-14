"""What Atlas keeps out of a vendor payment payload.

Written 2026-12-09 after finding that `PaystackAdapter` ran an
ALLOWLIST-shaped contract through a DENYLIST-shaped implementation: five
key names stripped, everything else persisted to
`payment_intents.raw_response` indefinitely.

The reason it survived five months is in this directory. Every existing
payload test used `paystack_fixtures`, which carries only the fields
Atlas parses — so the tests agreed with the code by construction and
neither ever saw the fields the filter was failing to strip. These tests
use a fixture shaped like Paystack's documented response instead.

The property under test is not "these particular keys are removed". It is
**only allowlisted keys survive**, which is the one that still holds when
the vendor adds a field nobody here has heard of.
"""

from __future__ import annotations

import pytest

from atlas.payment.providers import paystack_fixtures
from atlas.payment.providers.paystack import _KEEP_DATA, _KEEP_TOP, _project

REFERENCE = "atlas-testref000000000001"
EMAIL = "chinwe@example.com"
AMOUNT = 500_000


@pytest.fixture
def realistic() -> dict:
    return paystack_fixtures.verify_success_response_realistic(
        reference=REFERENCE, amount_minor=AMOUNT, email=EMAIL
    )


class TestOnlyAllowlistedFieldsSurvive:
    def test_nothing_outside_the_allowlist_is_kept(self, realistic: dict) -> None:
        projected = _project(realistic)

        assert set(projected) <= _KEEP_TOP | {"data"}
        assert set(projected["data"]) <= _KEEP_DATA

    def test_a_field_nobody_here_has_heard_of_is_dropped(
        self, realistic: dict
    ) -> None:
        """The property a denylist cannot have.

        A vendor ships a new field; it must not reach our database because
        no one happened to add it to a list of things to remove.
        """
        realistic["data"]["device_fingerprint"] = "fp_8832aa"
        realistic["unexpected_envelope_field"] = {"nested": "value"}

        projected = _project(realistic)

        assert "device_fingerprint" not in projected["data"]
        assert "unexpected_envelope_field" not in projected

    def test_an_allowlisted_name_cannot_smuggle_an_object(
        self, realistic: dict
    ) -> None:
        """Scalars only.

        Without this, widening an allowlisted key into an object would
        carry a whole payload through a list of names that looked safe.
        """
        realistic["data"]["channel"] = {"type": "card", "details": {"last4": "4081"}}

        assert "channel" not in _project(realistic)["data"]


class TestTheFieldsThatWereLeaking:
    """Each of these was persisted before 2026-12-09. Named individually so
    a regression says which protection was lost, not merely that one was."""

    def test_card_expiry_is_not_stored(self, realistic: dict) -> None:
        flat = str(_project(realistic))
        assert "exp_month" not in flat and "2030" not in flat

    def test_cardholder_account_name_is_not_stored(self, realistic: dict) -> None:
        assert "CHINWE OKAFOR" not in str(_project(realistic))

    def test_the_payers_ip_address_is_not_stored(self, realistic: dict) -> None:
        """Personal data under the NDPA, and a location proxy. Atlas reads
        it nowhere, so storing it is inventory and risk for no return."""
        assert "102.89.34.17" not in str(_project(realistic))

    def test_the_issuing_bank_is_not_stored(self, realistic: dict) -> None:
        assert "GUARANTY TRUST BANK" not in str(_project(realistic))

    def test_the_attempt_log_is_not_stored(self, realistic: dict) -> None:
        assert "log" not in _project(realistic)["data"]

    def test_the_customer_object_is_not_stored(self, realistic: dict) -> None:
        """We already hold the user's email and phone in `users`, keyed to
        an account. A second copy inside a payment blob is the same data
        with none of the controls and no reason to exist."""
        projected = str(_project(realistic))
        assert "customer" not in _project(realistic)["data"]
        assert EMAIL not in projected
        assert "+2348030000001" not in projected

    def test_pan_fragments_are_not_stored(self, realistic: dict) -> None:
        flat = str(_project(realistic))
        for fragment in ("408408", "4081", "AUTH_uh8bcl3zbn"):
            assert fragment not in flat


class TestReconciliationStillWorks:
    """Minimisation that destroys the evidence is not minimisation."""

    def test_the_fields_a_dispute_needs_are_kept(self, realistic: dict) -> None:
        data = _project(realistic)["data"]

        assert data["reference"] == REFERENCE
        assert data["amount"] == AMOUNT
        assert data["currency"] == "NGN"
        assert data["status"] == "success"
        assert data["gateway_response"] == "Successful"
        assert data["paid_at"] == "2026-12-09T09:30:00.000Z"
        assert data["fees"] > 0
        assert isinstance(data["id"], int)

    def test_projecting_twice_changes_nothing(self, realistic: dict) -> None:
        once = _project(realistic)
        assert _project(once) == once

    def test_a_payload_of_the_wrong_shape_does_not_raise(self) -> None:
        assert _project(None) == {}
        assert _project([1, 2, 3]) == {}
        assert _project({"data": "not-an-object"}) == {}
