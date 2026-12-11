"""Concise UUID generation."""

import functools
import math
import secrets
import uuid as _uu
from typing import Dict
from typing import List
from typing import Optional


def int_to_string(
    number: int, alphabet: List[str], padding: Optional[int] = None
) -> str:
    """
    Convert a number to a string, using the given alphabet.

    The output has the most significant digit first.
    """
    output = ""
    alpha_len = len(alphabet)
    while number:
        number, digit = divmod(number, alpha_len)
        output += alphabet[digit]
    if padding:
        remainder = max(padding - len(output), 0)
        output = output + alphabet[0] * remainder
    return output[::-1]


def string_to_int(
    string: str,
    alphabet: List[str],
    alphabet_index: Optional[Dict[str, int]] = None,
) -> int:
    """
    Convert a string to a number, using the given alphabet.

    The input is assumed to have the most significant digit first.

    The alphabet_index, if provided, should map each character to its index:
    ``{char: idx for idx, char in enumerate(alphabet)}``. This avoids rebuilding
    the index on each call when decoding multiple strings with the same alphabet.
    If this is passed, `alphabet` is ignored.
    """
    if alphabet_index is None:
        alphabet_index = {char: idx for idx, char in enumerate(alphabet)}
    number = 0
    # Derive the radix from the index so `alphabet` is truly ignored when
    # alphabet_index is passed, as documented above.
    alpha_len = len(alphabet_index)
    for char in string:
        try:
            number = number * alpha_len + alphabet_index[char]
        except KeyError:
            raise ValueError("'{}' is not in alphabet".format(char))
    return number


@functools.lru_cache(maxsize=None)
def _uuid_length(alpha_len: int) -> int:
    """Return the length that fits a 128-bit UUID in an alphabet of `alpha_len`."""
    return int(math.ceil(math.log(2**128, alpha_len)))


class ShortUUID(object):
    def __init__(
        self, alphabet: Optional[str] = None, dont_sort_alphabet: bool = False
    ) -> None:
        if alphabet is None:
            alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ" "abcdefghijkmnopqrstuvwxyz"

        self.set_alphabet(alphabet, dont_sort_alphabet=dont_sort_alphabet)

    @property
    def _length(self) -> int:
        """Return the necessary length to fit the entire UUID given the current alphabet."""
        return _uuid_length(self._alpha_len)

    def encode(self, uuid: _uu.UUID, pad_length: Optional[int] = None) -> str:
        """
        Encode a UUID into a string (LSB first) according to the alphabet.

        If leftmost (MSB) bits are 0, the string might be shorter.
        """
        if not isinstance(uuid, _uu.UUID):
            raise ValueError("Input `uuid` must be a UUID object.")
        if pad_length is None:
            pad_length = self._length
        return int_to_string(uuid.int, self._alphabet, padding=pad_length)

    def decode(self, string: str, legacy: bool = False) -> _uu.UUID:
        """
        Decode a string according to the current alphabet into a UUID.

        Raises ValueError when encountering illegal characters, or when the decoded
        value does not fit in 128 bits. Extra leading padding characters are accepted.

        If string too short, fills leftmost (MSB) bits with 0.

        Pass `legacy=True` if your UUID was encoded with a ShortUUID version prior to
        1.0.0.
        """
        if not isinstance(string, str):
            raise ValueError("Input `string` must be a str.")
        if legacy:
            string = string[::-1]
        return _uu.UUID(int=string_to_int(string, self._alphabet, self._alphabet_index))

    def uuid(self, name: Optional[str] = None, pad_length: Optional[int] = None) -> str:
        """
        Generate and return a UUID.

        If the name parameter is provided, set the namespace to the provided
        name and generate a UUID.
        """
        if pad_length is None:
            pad_length = self._length

        # If no name is given, generate a random UUID.
        if name is None:
            u = _uu.uuid4()
        elif name.lower().startswith(("http://", "https://")):
            u = _uu.uuid5(_uu.NAMESPACE_URL, name)
        else:
            u = _uu.uuid5(_uu.NAMESPACE_DNS, name)
        return self.encode(u, pad_length)

    def random(self, length: Optional[int] = None) -> str:
        """Generate and return a cryptographically secure short random string of `length`."""
        if length is None:
            length = self._length

        return "".join(secrets.choice(self._alphabet) for _ in range(length))

    def get_alphabet(self) -> str:
        """Return the current alphabet used for new UUIDs."""
        return self._alphabet_str

    def set_alphabet(self, alphabet: str, dont_sort_alphabet: bool = False) -> None:
        """Set the alphabet to be used for new UUIDs."""
        # Turn the alphabet into a set and sort it to prevent duplicates
        # and ensure reproducibility.
        new_alphabet = (
            list(dict.fromkeys(alphabet))
            if dont_sort_alphabet
            else list(sorted(set(alphabet)))
        )
        if len(new_alphabet) > 1:
            self._alphabet = new_alphabet
            self._alphabet_str = "".join(new_alphabet)
            self._alpha_len = len(self._alphabet)
            # Cache char->index mapping for O(1) lookups in decode()
            self._alphabet_index = {
                char: idx for idx, char in enumerate(self._alphabet)
            }
        else:
            raise ValueError("Alphabet with more than " "one unique symbols required.")

    def encoded_length(self, num_bytes: int = 16) -> int:
        """Return the string length of the shortened UUID."""
        return int(math.ceil(8 * num_bytes / math.log2(self._alpha_len)))


# For backwards compatibility
_global_instance = ShortUUID()
encode = _global_instance.encode
decode = _global_instance.decode
uuid = _global_instance.uuid
random = _global_instance.random
get_alphabet = _global_instance.get_alphabet
set_alphabet = _global_instance.set_alphabet
