"""Standalone regression for the real cachedproperty descriptor source.

Uses only the standard library: it loads the production class via AST so
these tests also run when aiorpcx / native storage extensions are not built.
"""
import ast
from pathlib import Path
import unittest

UTIL = Path(__file__).resolve().parents[2] / "electrumx" / "lib" / "util.py"


def load_cachedproperty():
    module = ast.parse(UTIL.read_text(encoding="utf-8"), filename=str(UTIL))
    definition = next(node for node in module.body
                      if isinstance(node, ast.ClassDef)
                      and node.name == "cachedproperty")
    scope = {}
    exec(compile(ast.Module(body=[definition], type_ignores=[]),
                 str(UTIL), "exec"), scope)
    return scope["cachedproperty"]


class FalsyCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cachedproperty = load_cachedproperty()

    def test_false_bool_instances_cache_independently(self):
        cachedproperty = self.cachedproperty

        class Target:
            calls = 0

            def __init__(self, name):
                self.name = name

            def __bool__(self):
                return False

            @cachedproperty
            def identifier(self):
                type(self).calls += 1
                return self.name

        one = Target("one")
        two = Target("two")
        self.assertEqual(one.identifier, "one")
        self.assertEqual(two.identifier, "two")
        self.assertEqual(one.identifier, "one")
        self.assertEqual(two.identifier, "two")
        self.assertEqual(Target.calls, 2)
        self.assertIn("identifier", one.__dict__)
        self.assertIn("identifier", two.__dict__)

    def test_zero_length_instances_do_not_poison_class(self):
        cachedproperty = self.cachedproperty

        class Empty:
            def __len__(self):
                return 0

            @cachedproperty
            def value(self):
                return id(self)

        left = Empty()
        right = Empty()
        self.assertEqual(left.value, id(left))
        self.assertEqual(right.value, id(right))
        self.assertNotEqual(left.value, right.value)

    def test_existing_class_access_semantics_unchanged(self):
        cachedproperty = self.cachedproperty

        class Target:
            count = 0

            @cachedproperty
            def cls_prop(cls):
                cls.count += 1
                return cls.count

        self.assertEqual(Target.cls_prop, 1)
        self.assertEqual(Target.cls_prop, 1)
        self.assertEqual(Target.count, 1)

    def test_truthy_instance_semantics_unchanged(self):
        cachedproperty = self.cachedproperty

        class Target:
            def __init__(self):
                self.calls = 0

            @cachedproperty
            def value(self):
                self.calls += 1
                return self.calls

        obj = Target()
        self.assertEqual((obj.value, obj.value, obj.calls), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
