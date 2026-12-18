import unittest
from services.execution_plane.resilience.circuit import model_candidates, Circuit

class CircuitTests(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(model_candidates("a", {"a":["a","b","b"],"b":["c"]}), ["a","b"])
    def test_open(self):
        class Redis:
            def exists(self,k): return 1
        self.assertFalse(Circuit(Redis(),"m").available())
