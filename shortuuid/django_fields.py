from typing import Any
from typing import Dict
from typing import Tuple

from django.db import models
from django.utils.translation import gettext_lazy as _

from . import ShortUUID


class ShortUUIDField(models.CharField):
    description = _("A short UUID field.")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.length: int = kwargs.pop("length", 22)  # type: ignore
        self.prefix: str = kwargs.pop("prefix", "")  # type: ignore
        self.dont_sort_alphabet: bool = kwargs.pop("dont_sort_alphabet", False)  # type: ignore

        self.alphabet: str = kwargs.pop("alphabet", None)  # type: ignore

        # Fail at field definition time rather than when the first default
        # is generated (or, for a too-small max_length, when the database
        # rejects/truncates every generated value).
        if (
            not isinstance(self.length, int)
            or isinstance(self.length, bool)
            or self.length < 1
        ):
            raise ValueError("ShortUUIDField length must be a positive integer.")
        if not isinstance(self.prefix, str):
            raise ValueError("ShortUUIDField prefix must be a string.")
        if self.alphabet is not None:
            # Raises ValueError for an alphabet with fewer than two
            # unique symbols.
            ShortUUID(
                alphabet=self.alphabet,
                dont_sort_alphabet=self.dont_sort_alphabet,
            )
        if "max_length" in kwargs and kwargs["max_length"] < self.length + len(
            self.prefix
        ):
            raise ValueError(
                "ShortUUIDField max_length must be at least length plus "
                "the prefix length, otherwise generated values will not fit."
            )

        if "max_length" not in kwargs:
            # If `max_length` was not specified, set it here.
            kwargs["max_length"] = self.length + len(self.prefix)  # type: ignore

        kwargs["default"] = self._generate_uuid  # type: ignore

        super().__init__(*args, **kwargs)

    def _generate_uuid(self) -> str:
        """Generate a short random string."""
        return self.prefix + ShortUUID(
            alphabet=self.alphabet, dont_sort_alphabet=self.dont_sort_alphabet
        ).random(length=self.length)

    def deconstruct(self) -> Tuple[str, str, Tuple, Dict[str, Any]]:
        name, path, args, kwargs = super().deconstruct()
        kwargs["alphabet"] = self.alphabet
        kwargs["length"] = self.length
        kwargs["prefix"] = self.prefix
        if self.dont_sort_alphabet:
            kwargs["dont_sort_alphabet"] = self.dont_sort_alphabet
        kwargs.pop("default", None)
        return name, path, args, kwargs
