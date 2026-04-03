from pymodbus.client import ModbusTcpClient, ModbusSerialClient


class ModbusClient:
    def __init__(self, connection_type, **kwargs):
        if connection_type == "tcp":
            self.client = ModbusTcpClient(kwargs["host"], port=kwargs.get("port", 502))
        elif connection_type == "rtu":
            self.client = ModbusSerialClient(
                port=kwargs["port"],
                baudrate=kwargs.get("baudrate", 9600),
            )
        else:
            raise ValueError("Unknown connection type")
        self.client.connect()

    def read_registers(self, unit, address, count=1):
        rr = self.client.read_holding_registers(
            address=address,
            count=count,
            device_id=unit,
        )
        if rr.isError():
            raise Exception(f"Read error at unit {unit}, address {address}")
        return rr.registers

    def write_register(self, unit, address, value):
        wr = self.client.write_register(
            address=address,
            value=value,
            device_id=unit,
        )
        if wr.isError():
            raise Exception(f"Write error at unit {unit}, address {address}")

    def write_registers(self, unit, address, values):
        wr = self.client.write_registers(
            address=address,
            values=values,
            device_id=unit,
        )
        if wr.isError():
            raise Exception(f"Write error at unit {unit}, address {address}")

    def close(self):
        self.client.close()
