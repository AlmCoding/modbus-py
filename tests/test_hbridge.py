import pytest
from serial.tools import list_ports
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.hbridge import HBridge

SLAVE_ID = 1
BAUDRATE = 115200


def find_serial_interface():
    for port in list_ports.comports():
        print(f"Found port: {port.device} - {port.description}")
        if "serial port" in (port.description or "").lower() and port.device:
            return port.device
    raise Exception("No valid Serial Port found!")


@pytest.fixture
def modbus_client():
    serial_port = find_serial_interface()
    client = ModbusClient("rtu", port=serial_port, baudrate=BAUDRATE)
    try:
        yield client
    finally:
        client.close()


class TestHBridge:
    def test_identify(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        assert hbridge.identify() == f"HBridge ID {SLAVE_ID}"

    def test_set_slave_id(self, modbus_client):
        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        hbridge.set_slave_id(SLAVE_ID + 1)
        assert hbridge.slave_id == SLAVE_ID + 1

        # Reset to original ID for other tests
        hbridge.set_slave_id(SLAVE_ID)
        assert hbridge.slave_id == SLAVE_ID

    def test_set_baudrate(self, modbus_client):
        new_baudrate = 921600

        hbridge = HBridge(modbus_client, slave_id=SLAVE_ID)
        hbridge.set_baudrate(new_baudrate)
        modbus_client.client.close()  # Close old client

        client = ModbusClient(
            "rtu", port=modbus_client.client.port, baudrate=new_baudrate
        )
        hbridge = HBridge(client, slave_id=SLAVE_ID)
        hbridge.set_baudrate(BAUDRATE)  # Reset to original baudrate
        client.close()
