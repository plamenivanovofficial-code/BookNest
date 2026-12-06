import re

from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.deconstruct import deconstructible


@deconstructible
class ISBNValidator:
    """Checks ISBN-10 and ISBN-13, check digit included. Made-up numbers don't pass."""

    message = "Невалиден ISBN. Въведи 10 или 13 цифри с вярна контролна цифра."
    code = "invalid_isbn"

    def __call__(self, value):
        digits = self.normalize(value)
        if len(digits) == 10 and self._valid_isbn10(digits):
            return
        if len(digits) == 13 and self._valid_isbn13(digits):
            return
        raise ValidationError(self.message, code=self.code)

    @staticmethod
    def normalize(value):
        return re.sub(r"[\s-]", "", str(value or "")).upper()

    @staticmethod
    def _valid_isbn10(digits):
        if not re.fullmatch(r"\d{9}[\dX]", digits):
            return False
        total = sum((10 - i) * (10 if ch == "X" else int(ch)) for i, ch in enumerate(digits))
        return total % 11 == 0

    @staticmethod
    def _valid_isbn13(digits):
        if not digits.isdigit():
            return False
        total = sum(int(ch) * (1 if i % 2 == 0 else 3) for i, ch in enumerate(digits))
        return total % 10 == 0

    def __eq__(self, other):
        return isinstance(other, ISBNValidator)


def validate_not_future_year(value):
    if value and value > timezone.now().year:
        raise ValidationError("Годината не може да е в бъдещето.", code="future_year")


@deconstructible
class MaxFileSizeValidator:
    """Rejects files bigger than ``max_mb`` MB. The server is not a warehouse."""

    def __init__(self, max_mb=2):
        self.max_mb = max_mb

    def __call__(self, file):
        if file and file.size > self.max_mb * 1024 * 1024:
            raise ValidationError(f"Файлът е твърде голям. Максимум {self.max_mb} MB.", code="file_too_large")

    def __eq__(self, other):
        return isinstance(other, MaxFileSizeValidator) and other.max_mb == self.max_mb
