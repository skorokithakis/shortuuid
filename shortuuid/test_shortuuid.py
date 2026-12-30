import io
import os
import string
import sys
import unittest
from collections import defaultdict
from contextlib import redirect_stderr
from unittest.mock import patch
from uuid import UUID
from uuid import uuid4

from shortuuid.cli import cli
from shortuuid.main import decode
from shortuuid.main import encode
from shortuuid.main import get_alphabet
from shortuuid.main import random
from shortuuid.main import set_alphabet
from shortuuid.main import ShortUUID
from shortuuid.main import string_to_int
from shortuuid.main import uuid

sys.path.insert(0, os.path.abspath(__file__ + "/../.."))


class LegacyShortUUIDTest(unittest.TestCase):
    def test_generation(self):
        self.assertTrue(20 < len(uuid()) < 24)
        self.assertTrue(20 < len(uuid("http://www.example.com/")) < 24)
        self.assertTrue(20 < len(uuid("HTTP://www.example.com/")) < 24)
        self.assertTrue(20 < len(uuid("example.com/")) < 24)

    def test_encoding(self):
        u = UUID("{3b1f8b40-222c-4a6e-b77e-779d5a94e21c}")
        self.assertEqual(encode(u), "CXc85b4rqinB7s5J52TRYb")

    def test_decoding(self):
        u = UUID("{3b1f8b40-222c-4a6e-b77e-779d5a94e21c}")
        self.assertEqual(decode("CXc85b4rqinB7s5J52TRYb"), u)

    def test_alphabet(self):
        backup_alphabet = get_alphabet()

        alphabet = "01"
        set_alphabet(alphabet)
        self.assertEqual(alphabet, get_alphabet())

        set_alphabet("01010101010101")
        self.assertEqual(alphabet, get_alphabet())

        self.assertEqual(set(uuid()), set("01"))
        self.assertTrue(116 < len(uuid()) < 140)

        u = uuid4()
        self.assertEqual(u, decode(encode(u)))

        u = uuid()
        self.assertEqual(u, encode(decode(u)))

        self.assertRaises(ValueError, set_alphabet, "1")
        self.assertRaises(ValueError, set_alphabet, "1111111")

        set_alphabet(backup_alphabet)

        self.assertRaises(ValueError, lambda x: ShortUUID(x), "0")

    def test_random(self):
        self.assertEqual(len(random()), 22)
        for i in range(1, 100):
            self.assertEqual(len(random(i)), i)


class ClassShortUUIDTest(unittest.TestCase):
    def test_generation(self):
        su = ShortUUID()
        self.assertTrue(20 < len(su.uuid()) < 24)
        self.assertTrue(20 < len(su.uuid("http://www.example.com/")) < 24)
        self.assertTrue(20 < len(su.uuid("HTTP://www.example.com/")) < 24)
        self.assertTrue(20 < len(su.uuid("example.com/")) < 24)

    def test_encoding(self):
        su = ShortUUID()
        u = UUID("{3b1f8b40-222c-4a6e-b77e-779d5a94e21c}")
        self.assertEqual(su.encode(u), "CXc85b4rqinB7s5J52TRYb")

    def test_decoding(self):
        su = ShortUUID()
        u = UUID("{3b1f8b40-222c-4a6e-b77e-779d5a94e21c}")
        self.assertEqual(su.decode("CXc85b4rqinB7s5J52TRYb"), u)

    def test_random(self):
        su = ShortUUID()
        for i in range(1000):
            self.assertEqual(len(su.random()), 22)

        for i in range(1, 100):
            self.assertEqual(len(su.random(i)), i)

    def test_alphabet(self):
        alphabet = "01"
        su1 = ShortUUID(alphabet)
        su2 = ShortUUID()

        self.assertEqual(alphabet, su1.get_alphabet())

        su1.set_alphabet("01010101010101")
        self.assertEqual(alphabet, su1.get_alphabet())

        self.assertEqual(set(su1.uuid()), set("01"))
        self.assertTrue(116 < len(su1.uuid()) < 140)
        self.assertTrue(20 < len(su2.uuid()) < 24)

        u = uuid4()
        self.assertEqual(u, su1.decode(su1.encode(u)))

        u = su1.uuid()
        self.assertEqual(u, su1.encode(su1.decode(u)))

        self.assertRaises(ValueError, su1.set_alphabet, "1")
        self.assertRaises(ValueError, su1.set_alphabet, "1111111")

    def test_unsorted_alphabet(self):
        alphabet = "123456789abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ"

        su1 = ShortUUID(alphabet, dont_sort_alphabet=True)
        su2 = ShortUUID()

        self.assertEqual(alphabet, su1.get_alphabet())

        su2.set_alphabet(alphabet, dont_sort_alphabet=True)
        self.assertEqual(alphabet, su2.get_alphabet())

        su2.set_alphabet(alphabet + "123abc", dont_sort_alphabet=True)
        self.assertEqual(alphabet, su2.get_alphabet())

        u = uuid4()
        self.assertEqual(u, su1.decode(su1.encode(u)))

        u = su1.uuid()
        self.assertEqual(u, su1.encode(su1.decode(u)))

        self.assertRaises(ValueError, su1.set_alphabet, "1")
        self.assertRaises(ValueError, su1.set_alphabet, "1111111")

    def test_alphabet_is_sorted_by_default(self):
        su = ShortUUID("zyxwzy")
        self.assertEqual("wxyz", su.get_alphabet())

    def test_set_alphabet_is_sorted_by_default(self):
        su = ShortUUID()
        su.set_alphabet("zyxwzy")
        self.assertEqual("wxyz", su.get_alphabet())

    def test_decode_legacy(self):
        su = ShortUUID()
        u = UUID("{3b1f8b40-222c-4a6e-b77e-779d5a94e21c}")
        legacy_string = "bYRT25J5s7Bniqr4b58cXC"
        self.assertEqual(su.decode(legacy_string, legacy=True), u)

    def test_encoded_length(self):
        su1 = ShortUUID()
        self.assertEqual(su1.encoded_length(), 22)

        base64_alphabet = (
            string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
        )

        su2 = ShortUUID(base64_alphabet)
        self.assertEqual(su2.encoded_length(), 22)

        binary_alphabet = "01"
        su3 = ShortUUID(binary_alphabet)
        self.assertEqual(su3.encoded_length(), 128)

        su4 = ShortUUID()
        self.assertEqual(su4.encoded_length(num_bytes=8), 11)

    def test_encoded_length_power_of_two_alphabets(self):
        base64_alphabet = (
            string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
        )
        for alphabet, bits_per_char in (("01234567", 3), (base64_alphabet, 6)):
            su = ShortUUID(alphabet)
            for num_bytes in range(17):
                with self.subTest(alphabet_size=len(alphabet), num_bytes=num_bytes):
                    expected = (8 * num_bytes + bits_per_char - 1) // bits_per_char
                    self.assertEqual(su.encoded_length(num_bytes), expected)


class ShortUUIDPaddingTest(unittest.TestCase):
    def test_padding(self):
        su = ShortUUID()
        random_uid = uuid4()
        smallest_uid = UUID(int=0)

        encoded_random = su.encode(random_uid)
        encoded_small = su.encode(smallest_uid)

        self.assertEqual(len(encoded_random), len(encoded_small))

    def test_decoding(self):
        su = ShortUUID()
        random_uid = uuid4()
        smallest_uid = UUID(int=0)

        encoded_random = su.encode(random_uid)
        encoded_small = su.encode(smallest_uid)

        self.assertEqual(su.decode(encoded_small), smallest_uid)
        self.assertEqual(su.decode(encoded_random), random_uid)

    def test_consistency(self):
        su = ShortUUID()
        num_iterations = 1000
        uid_lengths = defaultdict(int)

        for count in range(num_iterations):
            random_uid = uuid4()
            encoded_random = su.encode(random_uid)
            uid_lengths[len(encoded_random)] += 1
            decoded_random = su.decode(encoded_random)

            self.assertEqual(random_uid, decoded_random)

        self.assertEqual(len(uid_lengths), 1)
        uid_length = next(iter(uid_lengths.keys()))  # Get the 1 value

        self.assertEqual(uid_lengths[uid_length], num_iterations)


class EncodingEdgeCasesTest(unittest.TestCase):
    def test_decode_dict(self):
        su = ShortUUID()
        self.assertRaises(ValueError, su.encode, [])
        self.assertRaises(ValueError, su.encode, {})
        self.assertRaises(ValueError, su.decode, (2,))
        self.assertRaises(ValueError, su.encode, 42)
        self.assertRaises(ValueError, su.encode, 42.0)


class DecodingEdgeCasesTest(unittest.TestCase):
    def test_decode_dict(self):
        su = ShortUUID()
        self.assertRaises(ValueError, su.decode, [])
        self.assertRaises(ValueError, su.decode, {})
        self.assertRaises(ValueError, su.decode, (2,))
        self.assertRaises(ValueError, su.decode, 42)
        self.assertRaises(ValueError, su.decode, 42.0)

    def test_decode_invalid_characters(self):
        su = ShortUUID("abc")
        self.assertRaises(ValueError, su.decode, "xyz")

    def test_string_to_int_ignores_alphabet_when_index_given(self):
        # The docstring promises `alphabet` is ignored when `alphabet_index`
        # is passed. Build an index for hex (base 16) while passing a decimal
        # alphabet (len 10): the result must use base 16, not 10.
        hex_index = {char: idx for idx, char in enumerate("0123456789abcdef")}
        self.assertEqual(
            string_to_int("10", alphabet="0123456789", alphabet_index=hex_index),
            16,
        )
        # Correct usage (alphabet matches index) is unchanged.
        self.assertEqual(string_to_int("10", alphabet="0123456789abcdef"), 16)
        self.assertEqual(string_to_int("1f", alphabet="0123456789abcdef"), 31)


class CliTest(unittest.TestCase):
    @patch("shortuuid.cli.print")
    def test_shortuuid_command_produces_uuid(self, mock_print):
        # When we call the main cli function
        cli([])
        # Then a shortuuid is printed out
        mock_print.assert_called()
        terminal_output = mock_print.call_args[0][0]
        self.assertEqual(len(terminal_output), 22)

    @patch("shortuuid.cli.print")
    def test_encode_command(self, mock_print):
        cli(["encode", "3b1f8b40-222c-4a6e-b77e-779d5a94e21c"])

        terminal_output = mock_print.call_args[0][0]
        self.assertEqual(terminal_output, "CXc85b4rqinB7s5J52TRYb")

    @patch("shortuuid.cli.print")
    def test_decode_command(self, mock_print):
        cli(["decode", "CXc85b4rqinB7s5J52TRYb"])

        terminal_output = mock_print.call_args[0][0]
        self.assertEqual(terminal_output, "3b1f8b40-222c-4a6e-b77e-779d5a94e21c")

    def test_decode_invalid_input_exits_cleanly(self):
        # Like `encode` with a malformed UUID (argparse, exit 2), `decode`
        # with an invalid or too-long string should report a CLI error
        # instead of raising an uncaught ValueError traceback.
        for value in ("!!!", "z" * 30):
            with self.subTest(value=value):
                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as ctx:
                        cli(["decode", value])
                self.assertEqual(ctx.exception.code, 2)
                self.assertIn("error:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
