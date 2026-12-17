import os
import time
try:
    from urllib.parse import urlparse
except ImportError:  # Python 2 on older Raspberry Pi installations
    from urlparse import urlparse

UPDATE_TIME = 5 * 60
clock = getattr(time, 'monotonic', time.time)


class PIRPublisher(object):
    def __init__(self, topic):
        self.topic = topic
        self.connected = False
        self.last_state = None
        self.last_sent = None

    def on_connect(self, client, userdata, flags, rc, properties=None):
        self.connected = rc == 0
        # The next valid sample must reach a freshly connected broker.
        self.last_state = None
        self.last_sent = None

    def update(self, client, state, now):
        if not self.connected or state not in ('ON', 'OFF'):
            return
        if state == self.last_state and 0 <= now - self.last_sent < UPDATE_TIME:
            return

        # A retained ON could replay stale motion after a restart.
        rc, _ = client.publish(self.topic, state, qos=0, retain=False)
        if rc == 0:
            self.last_state = state
            self.last_sent = now
            print("[{}] published PIR state {}".format(
                time.strftime("%Y-%m-%d %H:%M:%S"), state))


def main():
    import paho.mqtt.client as mqtt
    from PIRMonitor import PIRState

    server = urlparse(os.environ.get('MQTT_SERVER', 'mqtt://localhost:1883'))
    client_id = os.environ.get('MQTT_CLIENT_ID')
    username = os.environ.get('MQTT_USERNAME')
    password = os.environ.get('MQTT_PASSWORD')
    publisher = PIRPublisher('state/{}/pir'.format(client_id))
    client = mqtt.Client(client_id=client_id)
    if username and password:
        client.username_pw_set(username, password=password)
    client.on_connect = publisher.on_connect
    client.connect(server.hostname, port=server.port or 1883, keepalive=60)

    sensor = PIRState(32)
    try:
        # Keep callbacks and publishing on the same thread. The systemd
        # service restarts the process on connection loss or sensor failure.
        while True:
            rc = client.loop(timeout=0.2)
            if rc != 0:
                raise RuntimeError("MQTT loop stopped (rc={})".format(rc))
            if not sensor.thread.is_alive():
                raise RuntimeError("PIR sampling stopped")
            publisher.update(client, sensor.get_str_pir(), clock())
    finally:
        client.disconnect()
        sensor.finish()


if __name__ == '__main__':
    main()
