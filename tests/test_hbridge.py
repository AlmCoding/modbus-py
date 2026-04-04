import pytest
from serial.tools import list_ports
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.hbridge import HBridge
from time import sleep

SLAVE_ID = 1
BAUD_RATE = 9600  # 115200 #9600


def find_serial_interface():
    for port in list_ports.comports():
        print(f"Found port: {port.device} - {port.description}")
        if "serial port" in (port.description or "").lower() and port.device:
            return port.device
    raise Exception("No valid Serial Port found!")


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
        new_baudrate = 115200  # 921600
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
