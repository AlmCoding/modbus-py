import pytest
from modbus_devices.devices import hbridge
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.hbridge import HBridge
from modbus_devices.helper import find_serial_interface
from time import sleep

SLAVE_ID = 2
BAUD_RATE = 115200


@pytest.fixture
def modbus_client():
    serial_port = find_serial_interface()
    client = ModbusClient("rtu", port=serial_port, baudrate=BAUD_RATE)
    try:
        yield client
    finally:
        client.close()


class TestHBridge:
    def test_identify(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.identify() == f"HBridge ID {SLAVE_ID}"

    def test_get_currents_converts_milliamps_to_amps(self):
        class FakeModbusClient:
            def read_registers(self, unit, address, count):
                assert unit == SLAVE_ID
                assert address == HBridge.RegisterAddress.LEFT_CURRENT.value
                assert count == 2
                return [1250, 100]

        hbridge = HBridge(FakeModbusClient(), slave_id=SLAVE_ID)

        assert hbridge.get_currents() == (1.25, 0.1)

    def test_write_and_read_current_gains(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        original_gains = hbridge.get_current_gains()
        gains_to_test = [(1.0, 1.0), (0.5, 1.5), (1.2345, 0.9876)]

        try:
            for left_gain, right_gain in gains_to_test:
                assert hbridge.set_current_gains(left_gain, right_gain)
                assert hbridge.get_current_gains() == pytest.approx(
                    (left_gain, right_gain),
                    abs=0.5 / HBridge.CURRENT_GAIN_SCALE,
                )
        finally:
            hbridge.set_current_gains(*original_gains)

    def test_set_slave_id(self, modbus_client):
        new_slave_id = 42
        assert new_slave_id is not SLAVE_ID

        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        hbridge.set_slave_id(new_slave_id)
        assert hbridge.slave_id == new_slave_id

        # Reset to original ID for other tests
        hbridge.set_slave_id(SLAVE_ID)
        assert hbridge.slave_id == SLAVE_ID

    def test_set_baud_rate(self, modbus_client):
        new_baudrate = 921600
        assert new_baudrate != BAUD_RATE

        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        hbridge.set_baud_rate(new_baudrate // 100)
        sleep(0.1)  # Wait for device to apply new baud rate

        # Reset to original baud rate for other tests
        modbus_client.client.socket.baudrate = new_baudrate
        hbridge.set_baud_rate(BAUD_RATE // 100)  # Reset to original baud rate

    def test_enable(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.enable(True, True)
        assert hbridge.enable(False, True)
        assert hbridge.enable(True, False)
        assert hbridge.enable(False, False)

    def test_set_frequency(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.set_frequency(500, 500)
        assert hbridge.set_frequency(1000, 1000)
        assert hbridge.set_frequency(4000, 4000)
        assert hbridge.set_frequency(8000, 8000)
        assert hbridge.set_frequency(12000, 12000)
        assert hbridge.set_frequency(16000, 16000)
        assert hbridge.set_frequency(20000, 20000)
        assert hbridge.set_frequency(24000, 24000)

    def test_set_left_pwm(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.set_left_pwm(0.42)  # 42% duty cycle
        sleep(0.1)
        assert hbridge.set_left_pwm(0.0)  # Stop

    def test_set_right_pwm(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.set_right_pwm(0.42)  # 42% duty cycle
        sleep(0.1)
        assert hbridge.set_right_pwm(0.0)  # Stop

    def test_set_pwm(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.set_pwm(0.42, 0.69)  # 42%/69% duty cycle
        sleep(0.1)
        assert hbridge.set_pwm(1.0, 0.0)  # Full forward on left, stop on right
        sleep(0.1)
        assert hbridge.set_pwm(0.0, 1.0)  # Stop on left, full forward on right
        sleep(0.1)
        assert hbridge.set_pwm(0.0, 0.0)  # Stop

    def test_set_speed(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.set_speed(0.42)  # Forward at 42% speed
        sleep(0.1)
        assert hbridge.set_speed(-0.69)  # Reverse at 69% speed
        sleep(0.1)
        assert hbridge.set_speed(0.0)  # Stop

    def test_set_speed_ramps_at_rate(self, monkeypatch):
        class FakeClock:
            now = 0.0

            def monotonic(self):
                return self.now

            def sleep(self, duration):
                self.now += duration

        class FakeModbusClient:
            def __init__(self):
                self.writes = []

            def write_registers(self, unit, address, values):
                self.writes.append(values)

        clock = FakeClock()
        client = FakeModbusClient()
        monkeypatch.setattr(hbridge.time, "monotonic", clock.monotonic)
        monkeypatch.setattr(hbridge.time, "sleep", clock.sleep)
        device = HBridge(client, slave_id=SLAVE_ID)

        assert device.set_speed(0.2)
        client.writes.clear()
        assert device.set_speed(0.24, ramp_rate=0.5)

        assert len(client.writes) > 1
        assert client.writes[-1] == [
            int(0.24 * HBridge.MAX_PWM_VALUE),
            0,
        ]
        assert clock.now == pytest.approx(0.08)

        client.writes.clear()
        assert device.set_speed(-0.02, ramp_rate=0.5)
        assert [0, 0] in client.writes
        assert client.writes[-1] == [
            0,
            int(0.02 * HBridge.MAX_PWM_VALUE),
        ]

        device.set_pwm(0.3, 0)
        with pytest.raises(RuntimeError, match="direct PWM writes"):
            device.set_speed(0.5, ramp_rate=0.5)

    def test_set_speed_rejects_nonpositive_ramp_rate(self):
        device = HBridge(object(), slave_id=SLAVE_ID)

        with pytest.raises(ValueError, match="greater than zero"):
            device.set_speed(0.5, ramp_rate=0)

    def test_set_speed_hwl(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.enable(True, True)

        pause_time = 0.04  # delay in seconds
        step = 0.02  # speed step size
        max_pwm = 0.69  # maximum PWM value

        # Ramp up 0 → 1
        up = [round(s, 2) for s in [i * step for i in range(1, int(max_pwm / step) + 1)]]
        # Ramp down 1 → 0
        down = [
            round(s, 2)
            for s in [i * step for i in reversed(range(1, int(max_pwm / step) + 1))]
        ]
        # Ramp down 0 → -1
        neg_down = [
            round(-s, 2) for s in [i * step for i in range(1, int(max_pwm / step) + 1)]
        ]
        # Ramp up -1 → 0
        neg_up = [
            round(-s, 2)
            for s in [i * step for i in reversed(range(1, int(max_pwm / step) + 1))]
        ]

        # Combine all
        speeds = up + down + [0] + neg_down + neg_up + [0]

        # Apply speeds
        for s in speeds:
            assert hbridge.set_speed(s)
            print(f"Speed: {s}")
            sleep(pause_time)
