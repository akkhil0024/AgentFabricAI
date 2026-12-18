import os
import unittest
from services.execution_plane.budget.service import Budget, estimated_cost

class BudgetTests(unittest.TestCase):
    def test_cost(self):
        self.assertEqual(estimated_cost(20,10,(2,5)),90)
        with self.assertRaises(ValueError): estimated_cost(20,10,(-1,2))

@unittest.skipUnless(os.getenv("SPRINT4_REDIS_URL"), "Disposable Redis required")
class LiveBudgetTest(unittest.TestCase):
    def test_concurrent(self):
        from redis import Redis
        from concurrent.futures import ThreadPoolExecutor
        from uuid import uuid4
        with Redis.from_url(os.environ["SPRINT4_REDIS_URL"]) as redis:
            budget = Budget(redis,str(uuid4()))
            try:
                with ThreadPoolExecutor(max_workers=20) as pool:
                    result = list(pool.map(lambda _:budget.reserve(10,10,100,100),range(20)))
                self.assertEqual(sum(x is not None for x in result),10)
                self.assertEqual(int(redis.hget(budget.key,"tokens")),100)
            finally: redis.delete(budget.key)
