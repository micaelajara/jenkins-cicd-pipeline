import pytest

from app.validators import InvalidOrderError, calculate_order_total, luhn_checksum, validate_email


class TestValidateEmail:
    def test_accepts_a_normal_address(self):
        assert validate_email("micaela@example.com") is True

    @pytest.mark.parametrize(
        "bad",
        ["", "no-at-sign.com", "missing-domain@", "@missing-local.com", "spaces in@it.com", None, 42],
    )
    def test_rejects_malformed_input(self, bad):
        assert validate_email(bad) is False


class TestLuhnChecksum:
    @pytest.mark.parametrize(
        "card",
        [
            "4111111111111111",  # standard Visa test number
            "5500005555555559",  # standard Mastercard test number
            "4111 1111 1111 1111",  # with spaces
            "4111-1111-1111-1111",  # with dashes
        ],
    )
    def test_accepts_valid_test_numbers(self, card):
        assert luhn_checksum(card) is True

    def test_rejects_a_single_transposed_digit(self):
        # Same as the valid Visa test number above, last digit off by one —
        # this is exactly the kind of typo Luhn exists to catch.
        assert luhn_checksum("4111111111111112") is False

    @pytest.mark.parametrize("bad", ["not-a-number", "123", "", "1234-abcd-5678-9012"])
    def test_rejects_non_numeric_or_too_short(self, bad):
        assert luhn_checksum(bad) is False


class TestCalculateOrderTotal:
    def test_sums_price_times_quantity(self):
        items = [{"price": 10.0, "quantity": 2}, {"price": 5.5, "quantity": 1}]
        assert calculate_order_total(items) == 25.5

    def test_applies_the_save10_coupon(self):
        items = [{"price": 100.0, "quantity": 1}]
        assert calculate_order_total(items, coupon="SAVE10") == 90.0

    def test_unknown_coupon_is_silently_ignored_not_applied(self):
        items = [{"price": 100.0, "quantity": 1}]
        assert calculate_order_total(items, coupon="NOT-REAL") == 100.0

    def test_empty_order_is_rejected(self):
        with pytest.raises(InvalidOrderError):
            calculate_order_total([])

    def test_negative_quantity_is_rejected(self):
        # The exact bug class from juice-shop-checkout-security: an API
        # that accepts quantity: -5 and honors the resulting negative
        # total at checkout. Validated here at the boundary instead.
        items = [{"price": 10.0, "quantity": -5}]
        with pytest.raises(InvalidOrderError):
            calculate_order_total(items)

    def test_zero_quantity_is_rejected(self):
        items = [{"price": 10.0, "quantity": 0}]
        with pytest.raises(InvalidOrderError):
            calculate_order_total(items)

    def test_negative_price_is_rejected(self):
        items = [{"price": -10.0, "quantity": 1}]
        with pytest.raises(InvalidOrderError):
            calculate_order_total(items)

    def test_non_integer_quantity_is_rejected(self):
        items = [{"price": 10.0, "quantity": 1.5}]
        with pytest.raises(InvalidOrderError):
            calculate_order_total(items)
