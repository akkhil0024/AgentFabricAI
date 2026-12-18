import unittest
from services.execution_plane.orchestration.plan_validator import validate_plan

class PlanTests(unittest.TestCase):
    def check(self, steps):
        return validate_plan(steps, max_steps=2, allowed_agents={"a"})
    def test_valid(self):
        self.assertEqual(self.check([{"id":"b","agent":"a","depends_on":["a"]},
                                    {"id":"a","agent":"a"}]), ["a","b"])
    def test_invalid(self):
        for steps in ([], [{"id":"a","agent":"b"}],
                      [{"id":"a","agent":"a","depends_on":["b"]}],
                      [{"id":"a","agent":"a","depends_on":["b"]},{"id":"b","agent":"a","depends_on":["a"]}],
                      [{"id":"a","agent":"a"},{"id":"a","agent":"a"}]):
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                self.check(steps)
