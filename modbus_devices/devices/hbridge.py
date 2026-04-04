from .base import DeviceBase
from enum import Enum


class HBridge(DeviceBase):
    class RegisterAddress(Enum):
        SLAVE_ID = 0
        BAUDRATE = 1
        LEFT_PWM = 2
        RIGHT_PWM = 3
        LEFT_FREQ = 4
        RIGHT_FREQ = 5
        ENABLE = 6  # Bit 0: left enable, Bit 1: right enable

    MAX_PWM_VALUE = 2**16 - 1

    def identify(self):
        return f"HBridge ID {self.slave_id}"

    def enable(self, left_enable: bool, right_enable: bool):
        value = (left_enable << 0) | (right_enable << 1)
        self.client.write_register(
            self.slave_id, self.RegisterAddress.ENABLE.value, value
        )
        return True

    def set_frequency(self, left_freq_hz: int, right_freq_hz: int):
        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_FREQ.value,
            [left_freq_hz, right_freq_hz],
        )
        return True

    def set_speed(self, speed: float):
        # scale speed -1..1 to 0..MAX_PWM_VALUE and direction
        assert -1.0 <= speed <= 1.0, "Speed must be between -1 and 1"
        if speed >= 0:
            self.set_pwm(abs(speed), 0)
        else:
            self.set_pwm(0, abs(speed))
        return True

    def set_pwm(self, left_pwm: float, right_pwm: float):
        assert 0 <= left_pwm <= 1.0, "Left PWM must be between 0 and 1"
        assert 0 <= right_pwm <= 1.0, "Right PWM must be between 0 and 1"
        left_value = int(left_pwm * self.MAX_PWM_VALUE)
        right_value = int(right_pwm * self.MAX_PWM_VALUE)
        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_PWM.value,
            [left_value, right_value],
        )
        return True

    def set_left_pwm(self, left_pwm: float):
        assert 0 <= left_pwm <= 1.0, "Left PWM must be between 0 and 1"
        left_value = int(left_pwm * self.MAX_PWM_VALUE)
        self.client.write_register(
            self.slave_id, self.RegisterAddress.LEFT_PWM.value, left_value
        )
        return True

    def set_right_pwm(self, right_pwm: float):
        assert 0 <= right_pwm <= 1.0, "Right PWM must be between 0 and 1"
        right_value = int(right_pwm * self.MAX_PWM_VALUE)
        self.client.write_register(
            self.slave_id, self.RegisterAddress.RIGHT_PWM.value, right_value
        )
        return True
