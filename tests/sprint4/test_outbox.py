import unittest
from services.execution_plane.outbox.identity import event_id
from services.execution_plane.outbox.publisher import InMemoryPublisher

class OutboxTests(unittest.TestCase):
    def test_stable_event(self):
        self.assertEqual(event_id("t","op","done"),event_id("t","op","done"))
        self.assertNotEqual(event_id("t","op","done"),event_id("u","op","done"))
        p = InMemoryPublisher()
        p.publish({"event_id":"x"})
        self.assertEqual(p.events,[{"event_id":"x"}])
