import unittest
from fastapi import HTTPException
from services.execution_plane.resilience.limits import check_steps, check_duration

class LimitsTests(unittest.TestCase):
    def test_step_and_time(self):
        check_steps(1,2)
        check_duration(2,3)
        with self.assertRaises(HTTPException): check_steps(2,2)
        with self.assertRaises(HTTPException): check_duration(3,3)
