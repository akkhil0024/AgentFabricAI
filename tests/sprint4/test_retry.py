import unittest
from services.execution_plane.resilience.retry import transient_status, activity_retryable

class RetryTests(unittest.TestCase):
    def test_classification(self):
        for status in (408,429,500,502,503,504):
            self.assertTrue(transient_status(status))
        for status in (400,401,403,404,422,None):
            self.assertFalse(transient_status(status))
        self.assertTrue(activity_retryable(502,"Transient model provider failure"))
        self.assertFalse(activity_retryable(503,"OPA unavailable"))
        self.assertFalse(activity_retryable(403,"denied"))
