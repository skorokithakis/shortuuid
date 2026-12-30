import unittest
from unittest.mock import patch

import django
from django.conf import settings
from django.db import models
from django.db.migrations.writer import MigrationWriter
from django.test.utils import isolate_apps

from shortuuid.django_fields import ShortUUIDField


def setUpModule():
    if not settings.configured:
        settings.configure(INSTALLED_APPS=[])
        django.setup()


class ShortUUIDFieldTest(unittest.TestCase):
    def test_clone_preserves_unsorted_alphabet(self):
        field = ShortUUIDField(
            alphabet="cba", dont_sort_alphabet=True, length=4, prefix="id_"
        )
        clone = field.clone()

        with patch("shortuuid.main.secrets.choice", side_effect=lambda chars: chars[0]):
            self.assertEqual(field.get_default(), "id_cccc")
            self.assertEqual(clone.get_default(), "id_cccc")

    def test_migration_preserves_unsorted_alphabet(self):
        field = ShortUUIDField(alphabet="cba", dont_sort_alphabet=True)
        serialized, imports = MigrationWriter.serialize(field)
        namespace = {}
        exec("\n".join(imports), namespace)
        restored = eval(serialized, namespace)

        self.assertTrue(restored.dont_sort_alphabet)
        self.assertEqual(restored.alphabet, "cba")

    def test_default_sorting_is_omitted_from_migrations(self):
        for options in ({}, {"dont_sort_alphabet": False}):
            with self.subTest(options=options):
                field = ShortUUIDField(alphabet="cba", **options)
                self.assertNotIn("dont_sort_alphabet", field.deconstruct()[3])
                self.assertFalse(field.clone().dont_sort_alphabet)

    def _check_errors(self, **options):
        field = ShortUUIDField(**options)
        with isolate_apps("shortuuid"):
            model = type(
                "ShortUUIDFieldModel",
                (models.Model,),
                {
                    "__module__": __name__,
                    "field": field,
                    "Meta": type("Meta", (), {"app_label": "shortuuid"}),
                },
            )
            return model._meta.get_field("field").check()

    def test_invalid_max_length_type_reports_django_error(self):
        errors = self._check_errors(length=22, max_length="40")
        self.assertEqual([error.id for error in errors], ["fields.E121"])

    def test_invalid_field_options_report_system_check_errors(self):
        cases = (
            ({"length": 0}, "shortuuid.E001"),
            ({"length": -3}, "shortuuid.E001"),
            ({"length": 22, "prefix": "id_", "max_length": 10}, "shortuuid.E002"),
            ({"length": 4, "prefix": "id_", "max_length": 6}, "shortuuid.E002"),
        )
        for options, error_id in cases:
            with self.subTest(options=options):
                errors = self._check_errors(**options)
                self.assertIn(error_id, [error.id for error in errors])

    def test_max_length_larger_than_generated_value_is_allowed(self):
        field = ShortUUIDField(length=16, max_length=40)
        self.assertEqual(field.max_length, 40)
        self.assertEqual(len(field.get_default()), 16)
        self.assertEqual(self._check_errors(length=16, max_length=40), [])
