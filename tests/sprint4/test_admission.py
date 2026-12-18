import os
import unittest
from services.execution_plane.admission_control.service import ACQUIRE, RELEASE, keys

class AdmissionTests(unittest.TestCase):
    def test_key_scoping(self):
        self.assertNotEqual(keys("a")[0], keys("b")[0])
        self.assertEqual(keys("a")[1], keys("b")[1])

@unittest.skipUnless(os.getenv("SPRINT4_REDIS_URL"), "Disposable Redis required")
class LiveAdmissionTests(unittest.TestCase):
    def test_overload(self):
        from redis import Redis
        from uuid import uuid4
        a,b = str(uuid4()),str(uuid4())
        with Redis.from_url(os.environ["SPRINT4_REDIS_URL"]) as r:
            ids = [str(uuid4()) for _ in range(3)]
            try:
                self.assertEqual(r.eval(ACQUIRE,2,*keys(a),ids[0],1,100,30),1)
                self.assertEqual(r.eval(ACQUIRE,2,*keys(a),ids[1],1,100,30),0)
                self.assertEqual(r.eval(ACQUIRE,2,*keys(b),ids[2],1,100,30),1)
            finally:
                r.eval(RELEASE,2,*keys(a),ids[0])
                r.eval(RELEASE,2,*keys(b),ids[2])
