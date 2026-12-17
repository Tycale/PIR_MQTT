# PIR MQTT with RaspberryPi

PIR motion sensor is of kind hc-sr501.
PIRMonitor.py can be launched standalone to test your PIR sensor.

PIRMQTT.py is the main file to launch.

## MQTT state

Set `MQTT_CLIENT_ID` to a unique sensor name. The service publishes the current
`ON` or `OFF` value to `state/<MQTT_CLIENT_ID>/pir` after a successful connection,
on each state change, and every five minutes while the state stays the same.
Each message is a state sample. Trigger motion actions on transitions to `ON`.

Messages use QoS 0 with retention disabled so subscribers cannot replay an old
motion event. A subscriber that restarts on its own should receive the next
sample within five minutes while the sensor and broker are available. Keep
`Restart=always` in the systemd unit to reconnect after broker outages.

Run `python -m unittest test_pir_mqtt` to test the publisher without GPIO
hardware or a running MQTT broker.

## SystemD integration

Copy the pir.service.sample to pir.service and modify the parameters.

Copy the service to the systemd folder and activate it, e.g.:
```
cp pir.service /etc/systemd/system/
systemctl enable pir
systemctl start pir
systemctl status pir
```

