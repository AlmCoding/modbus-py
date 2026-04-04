from abc import ABC, abstractmethod
from enum import Enum


class DeviceBase(ABC):
    """Generic abstract base class for Modbus devices."""

    class RegisterAddress(Enum):
        SLAVE_ID = 0
        BAUDRATE = 1

    def __init__(self, modbus_client, slave_id):
        self.client = modbus_client
        self.slave_id = slave_id

    def set_slave_id(self, new_id):
        """Change the device's slave ID."""
        self.client.write_register(
            self.slave_id, self.RegisterAddress.SLAVE_ID.value, new_id
        )
        self.slave_id = new_id

    def set_baud_rate(self, new_rate):
        """Change the device's baud rate."""
        self.client.write_register(
            self.slave_id, self.RegisterAddress.BAUDRATE.value, new_rate
        )

    @abstractmethod
    def identify(self):
        """Return a device-specific identification string."""
        pass
