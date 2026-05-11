from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
import re


class UppercaseValidator:
    """Validate that password contains at least one uppercase letter"""

    def validate(self, password, user=None):
        if not re.findall('[A-Z]', password):
            raise ValidationError(
                _("Password must contain at least one uppercase letter."),
                code='password_no_upper',
            )

    def get_help_text(self):
        return _("Your password must contain at least one uppercase letter.")


class SpecialCharacterValidator:
    """Validate that password contains at least one special character"""

    def validate(self, password, user=None):
        if not re.findall(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _("Password must contain at least one special character."),
                code='password_no_special',
            )

    def get_help_text(self):
        return _("Your password must contain at least one special character.")


class CardNumberValidator:
    """Validate card number format"""

    def __call__(self, value):
        card_num = value.replace(' ', '')

        if not card_num.isdigit():
            raise ValidationError(_("Card number must contain only digits."))

        if len(card_num) not in [15, 16]:
            raise ValidationError(_("Card number must be 15 or 16 digits."))

        # Luhn algorithm
        if not self._luhn_check(card_num):
            raise ValidationError(_("Invalid card number."))

    def _luhn_check(self, card_num):
        def digits_of(n):
            return [int(d) for d in str(n)]

        digits = digits_of(card_num)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)

        for d in even_digits:
            checksum += sum(digits_of(d * 2))

        return checksum % 10 == 0


class CVVValidator:
    """Validate CVV format"""

    def __call__(self, value):
        if not value.isdigit():
            raise ValidationError(_("CVV must contain only digits."))

        if len(value) not in [3, 4]:
            raise ValidationError(_("CVV must be 3 or 4 digits."))