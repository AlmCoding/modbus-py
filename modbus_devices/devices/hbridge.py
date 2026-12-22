import math
import time
from typing import Optional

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
        LEFT_CURRENT = 7
        RIGHT_CURRENT = 8
        LEFT_CURRENT_GAIN = 9
        RIGHT_CURRENT_GAIN = 10

    MAX_PWM_VALUE = 2**16 - 1
    CURRENT_GAIN_SCALE = MAX_PWM_VALUE // 2 + 1

    def __init__(self, modbus_client, slave_id):
        super().__init__(modbus_client, slave_id)
        self._last_commanded_speed: Optional[float] = 0.0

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

    def set_speed(self, speed: float, ramp_rate: Optional[float] = None):
        """Set speed immediately, or ramp at ``ramp_rate`` speed units per second.

        The ramp starts from the last speed commanded through this method,
        initially assumed to be zero. Direct PWM writes invalidate that value.
        """
        # scale speed -1..1 to 0..MAX_PWM_VALUE and direction
        assert -1.0 <= speed <= 1.0, "Speed must be between -1 and 1"

        if ramp_rate is None:
            if speed >= 0:
                self.set_pwm(abs(speed), 0)
            else:
                self.set_pwm(0, abs(speed))
            self._last_commanded_speed = speed
            return True

        if not math.isfinite(ramp_rate) or ramp_rate <= 0:
            raise ValueError("Ramp rate must be a finite value greater than zero")
        if self._last_commanded_speed is None:
            raise RuntimeError(
                "Cannot ramp after direct PWM writes; call set_speed without a ramp first"
            )

        current_speed = self._last_commanded_speed
        last_update = time.monotonic()
        while current_speed != speed:
            time.sleep(0.02)
            now = time.monotonic()
            max_change = ramp_rate * (now - last_update)
            if max_change <= 0:
                continue

            remaining = speed - current_speed
            change = min(max_change, abs(remaining))
            current_speed += change if remaining > 0 else -change
            if change >= abs(remaining):
                current_speed = speed

            self.set_speed(current_speed)
            last_update = time.monotonic()

        return True

    def set_pwm(self, left_pwm: float, right_pwm: float):
        assert 0 <= left_pwm <= 1.0, "Left PWM must be between 0 and 1"
        assert 0 <= right_pwm <= 1.0, "Right PWM must be between 0 and 1"
        left_value = int(left_pwm * self.MAX_PWM_VALUE)
        right_value = int(right_pwm * self.MAX_PWM_VALUE)
        self._last_commanded_speed = None
        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_PWM.value,
            [left_value, right_value],
        )
        return True

    def set_left_pwm(self, left_pwm: float):
        assert 0 <= left_pwm <= 1.0, "Left PWM must be between 0 and 1"
        left_value = int(left_pwm * self.MAX_PWM_VALUE)
        self._last_commanded_speed = None
        self.client.write_register(
            self.slave_id, self.RegisterAddress.LEFT_PWM.value, left_value
        )
        return True

    def set_right_pwm(self, right_pwm: float):
        assert 0 <= right_pwm <= 1.0, "Right PWM must be between 0 and 1"
        right_value = int(right_pwm * self.MAX_PWM_VALUE)
        self._last_commanded_speed = None
        self.client.write_register(
            self.slave_id, self.RegisterAddress.RIGHT_PWM.value, right_value
        )
        return True

    def set_current_gains(self, left_gain: float, right_gain: float):
        assert 0.0 <= left_gain <= self.MAX_PWM_VALUE / self.CURRENT_GAIN_SCALE
        assert 0.0 <= right_gain <= self.MAX_PWM_VALUE / self.CURRENT_GAIN_SCALE
        left_gain_value = int(left_gain * self.CURRENT_GAIN_SCALE + 0.5)
        right_gain_value = int(right_gain * self.CURRENT_GAIN_SCALE + 0.5)
        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_CURRENT_GAIN.value,
            [left_gain_value, right_gain_value],
        )
        return True

    def get_current_gains(self):
        gain_values = self.client.read_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_CURRENT_GAIN.value,
            2,
        )
        left_gain = gain_values[0] / self.CURRENT_GAIN_SCALE
        right_gain = gain_values[1] / self.CURRENT_GAIN_SCALE
        return left_gain, right_gain

    def get_currents(self):
        currents_ma = self.client.read_registers(
            self.slave_id,
            self.RegisterAddress.LEFT_CURRENT.value,
            2,
        )

        left_current_a = currents_ma[0] / 1000.0
        right_current_a = currents_ma[1] / 1000.0
        return left_current_a, right_current_a
