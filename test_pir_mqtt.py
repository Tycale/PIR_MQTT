import unittest

from PIRMQTT import PIRPublisher


class FakeClient(object):
    def __init__(self):
        self.messages = []
        self.rc = 0

    def publish(self, topic, payload, qos, retain):
        self.messages.append((topic, payload, qos, retain))
        return self.rc, len(self.messages)


class PIRPublisherTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.publisher = PIRPublisher('state/test/pir')

    def connect(self, rc=0):
        self.publisher.on_connect(self.client, None, {}, rc)

    def sample(self, state, now):
        self.publisher.update(self.client, state, now)

    def test_waits_for_connection_and_valid_sample(self):
        self.sample('ON', 0)
        self.connect(rc=5)
        self.sample('OFF', 1)
        self.connect()
        self.sample('Unknown', 2)
        self.sample(None, 3)
        self.assertEqual(self.client.messages, [])
        self.sample('OFF', 4)
        self.assertEqual(self.client.messages, [('state/test/pir', 'OFF', 0, False)])

    def test_changes_are_immediate_and_reset_the_five_minute_timer(self):
        self.connect()
        self.sample('OFF', 0)
        self.sample('OFF', 299)
        self.sample('OFF', 300)
        self.sample('ON', 301)
        self.sample('ON', 600)
        self.sample('ON', 601)
        self.sample('OFF', 602)
        self.assertEqual([msg[1] for msg in self.client.messages],
                         ['OFF', 'OFF', 'ON', 'ON', 'OFF'])
        self.assertFalse(any(msg[3] for msg in self.client.messages))

    def test_reconnect_resends_current_state_even_if_unchanged(self):
        self.connect()
        self.sample('OFF', 10)
        self.connect()
        self.sample('OFF', 12)
        self.sample('OFF', 13)
        self.assertEqual(len(self.client.messages), 2)

    def test_failed_publish_does_not_consume_the_refresh(self):
        self.connect()
        self.sample('OFF', 0)
        self.client.rc = 4
        self.sample('OFF', 300)
        self.client.rc = 0
        self.sample('OFF', 301)
        self.sample('OFF', 302)
        self.assertEqual(len(self.client.messages), 3)


if __name__ == '__main__':
    unittest.main()
