from .base import DeviceBase


class AnalogInputs(DeviceBase):
    def read_channel(self, channel: int):
        regs = self.client.read_register(self.slave_id, 0x10 + channel)
        return regs[0] if regs else None

    def identify(self):
        return f"AnalogInputs ID {self.slave_id}"
