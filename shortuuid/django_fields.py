from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

from django.core import checks
from django.db import models
from django.utils.translation import gettext_lazy as _

from . import ShortUUID


class ShortUUIDField(models.CharField):
    description = _("A short UUID field.")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.length: int = kwargs.pop("length", 22)  # type: ignore
        self.prefix: str = kwargs.pop("prefix", "")  # type: ignore
        self.dont_sort_alphabet: bool = kwargs.pop("dont_sort_alphabet", False)  # type: ignore

        if "max_length" not in kwargs:
            # If `max_length` was not specified, set it here.
            kwargs["max_length"] = self.length + len(self.prefix)  # type: ignore

        self.alphabet: str = kwargs.pop("alphabet", None)  # type: ignore
        kwargs["default"] = self._generate_uuid  # type: ignore

        super().__init__(*args, **kwargs)

    def check(self, **kwargs: Any) -> List[checks.CheckMessage]:
        errors = super().check(**kwargs)
        max_length_invalid = any(
            error.id in ("fields.E120", "fields.E121") for error in errors
        )
        return [
            *errors,
            *self._check_shortuuid_options(check_max_length=not max_length_invalid),
        ]

    def _check_shortuuid_options(
        self, check_max_length: bool = True
    ) -> List[checks.CheckMessage]:
        errors = []
        if self.length < 1:
            errors.append(
                checks.Error(
                    "ShortUUIDField length must be at least 1.",
                    obj=self,
                    id="shortuuid.E001",
                )
            )
        if (
            check_max_length
            and self.max_length is not None
            and self.max_length < self.length + len(self.prefix)
        ):
            errors.append(
                checks.Error(
                    "ShortUUIDField max_length must be at least length plus "
                    "the prefix length.",
                    obj=self,
                    id="shortuuid.E002",
                )
            )
        return errors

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
