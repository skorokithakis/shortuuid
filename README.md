Description
===========

`shortuuid` is a simple python library that generates concise, unambiguous, URL-safe
UUIDs.

Often, one needs to use non-sequential IDs in places where users will see them, but the
IDs must be as concise and easy to use as possible.  `shortuuid` solves this problem by
generating uuids using Python's built-in `uuid` module and then translating them to
base57 using lowercase and uppercase letters and digits, and removing similar-looking
characters such as l, 1, I, O and 0.


Installation
------------

To install `shortuuid` you need:

-   Python 3.10+

If you have the dependencies, you have multiple options of installation:

-   With pip (preferred), do `pip install shortuuid`.
-   To install from source, clone https://github.com/skorokithakis/shortuuid and run
    `pip install .` inside it.


Usage
-----

To use `shortuuid`, just import it in your project like so:

```python
>>> import shortuuid
```

You can then generate a short UUID:

```python
>>> shortuuid.uuid()
'vytxeTZskVKR7C7WgdSP3d'
```

If you prefer a version 5 UUID, you can pass a name to the call. Names starting with
`http://` or `https://` use the `uuid.NAMESPACE_URL` namespace; anything else uses
`uuid.NAMESPACE_DNS`. The result is deterministic, so the same name always gives the
same ID:

```python
>>> shortuuid.uuid(name="example.com")
'exu3DTbj2ncsn9tLdLWspw'

>>> shortuuid.uuid(name="http://example.com")
'T35fvrnVz6SMSdh9y5hs8c'
```

You can also generate a cryptographically secure random string (using the `secrets`
module internally) with:

```python
>>> shortuuid.random(length=22)
'RaF56o2r58hTKT7AYS9doj'
```

Unlike `uuid()`, `random()` is not derived from a UUID, so its output cannot be
`decode()`d back into one.

To see the alphabet that is being used to generate new UUIDs:

```python
>>> shortuuid.get_alphabet()
'23456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
```

If you want to use your own alphabet to generate UUIDs, use `set_alphabet()`:

```python
>>> shortuuid.set_alphabet("aaaaabcdefgh1230123")
>>> shortuuid.uuid()
'0agee20aa1hehebcagddhedddc0d2chhab3b'
```

The default alphabet matches the regex `[2-9A-HJ-NP-Za-km-z]{22}`.

`shortuuid` will automatically sort and remove duplicates from your alphabet to ensure
consistency:

```python
>>> shortuuid.get_alphabet()
'0123abcdefgh'
```

You can prevent the alphabet from being sorted by passing the `dont_sort_alphabet`
keyword argument to `set_alphabet()`. This option ensures compatibility with different
implementations of ShortUUID:

```python
>>> shortuuid.set_alphabet("aaaaabcdefgh1230123", dont_sort_alphabet=True)
>>> shortuuid.get_alphabet()
'abcdefgh1230'
```

If the default 22 digits are too long for you, you can get shorter IDs by just
truncating the string to the desired length. The IDs won't be universally unique any
longer, but the probability of a collision will still be very low.

To serialize existing UUIDs, use `encode()` and `decode()`:

```python
>>> import uuid
>>> u = uuid.uuid4()
>>> u
UUID('6ca4f0f8-2508-4bac-b8f1-5d1e3da2247a')

>>> s = shortuuid.encode(u)
>>> s
'MLpZDiEXM4VsUryR9oE8uc'

>>> shortuuid.decode(s) == u
True

>>> short = s[:7]
>>> short
'MLpZDiE'

>>> h = shortuuid.decode(short)
>>> h
UUID('00000000-0000-0000-0000-009a5b27f8b9')

>>> shortuuid.decode(shortuuid.encode(h)) == h
True
```

`encode()` pads its output to the length needed to fit any UUID in the current
alphabet (22 characters for the default alphabet), so every encoded ID has the same
length. You can ask for a different padding with `pad_length`, or query the length with
`encoded_length()`:

```python
>>> shortuuid.encode(uuid.UUID(int=5), pad_length=10)
'2222222227'

>>> shortuuid.ShortUUID().encoded_length()
22
```

`encode()` raises `ValueError` if it is given anything other than a `uuid.UUID`, and
`decode()` raises `ValueError` if the string contains a character that is not in the
current alphabet or is too long to fit in a UUID.


Class-based usage
-----------------

If you need to have various alphabets per-thread, you can use the `ShortUUID` class,
like so (the module-level functions are just methods of a shared default instance):

```python
>>> su = shortuuid.ShortUUID(alphabet="01345678")
>>> su.uuid()
'4836401843343715611351454717030518764870658'

>>> su.get_alphabet()
'01345678'

>>> su.set_alphabet("21345687654123456")
>>> su.get_alphabet()
'12345678'
```


Command-line usage
------------------

`shortuuid` provides a simple way to generate a short UUID in a terminal:

```bash
$ shortuuid
fZpeF6gcskHbSpTgpQCkcJ
```

It can also convert between UUIDs and short UUIDs (pass `--legacy` to `decode` for
strings made with versions before 1.0.0, see the compatibility note below):

```bash
$ shortuuid encode 6ca4f0f8-2508-4bac-b8f1-5d1e3da2247a
MLpZDiEXM4VsUryR9oE8uc

$ shortuuid decode MLpZDiEXM4VsUryR9oE8uc
6ca4f0f8-2508-4bac-b8f1-5d1e3da2247a
```


Django field
------------

`shortuuid` includes a Django field that generates random short UUIDs by default, for
your convenience:

```python
from shortuuid.django_fields import ShortUUIDField

class MyModel(models.Model):
    # A primary key ID of length 16 and a short alphabet.
    id = ShortUUIDField(
        length=16,
        max_length=40,
        prefix="id_",
        alphabet="abcdefg1234",
        dont_sort_alphabet=False,
        primary_key=True,
    )

    # A short UUID of length 22 and the default alphabet.
    api_key = ShortUUIDField()
```

The field is the same as the `CharField`, with a `length` argument (the length of the
ID, default 22), an `alphabet` argument, an optional `prefix` that is prepended to every
generated ID, and the `default` argument removed. If you don't pass `max_length`, it is
set to `length` plus the length of `prefix`. Everything else is exactly the same, e.g.
`index`, `help_text`, etc.

The values are made with `random()`, not `uuid()`, so they are plain random strings
rather than encoded UUIDs.


Compatibility note
------------------

Versions of ShortUUID prior to 1.0.0 generated UUIDs with their MSB last, i.e. reversed.
This was later fixed, but if you have some UUIDs stored as a string with the old method,
you need to pass `legacy=True` to `decode()` when converting your strings back to UUIDs.

That option will go away in the future, so you will want to convert your UUIDs to
strings using the new method. This can be done like so:

```python
>>> new_uuid_str = shortuuid.encode(shortuuid.decode(old_uuid_str, legacy=True))
```

License
-------

`shortuuid` is distributed under the BSD license.
