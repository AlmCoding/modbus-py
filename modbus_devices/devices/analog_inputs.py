from asyncio import sleep
from time import time, sleep

from .base import DeviceBase
from enum import Enum


class AnalogInputs(DeviceBase):
    class AdcId(Enum):
        ADC_A = 1
        ADC_B = 2
        ADC_AB = 3

    class RegisterAddress(Enum):
        SLAVE_ID = 0
        BAUDRATE = 1
        DR_ADC_A = 2  # Data rate setting for ADC_A
        DR_ADC_B = 3  # Data rate setting for ADC_B
        FSR_ADC_A = 4  # Full Scale Range setting for ADC_A
        FSR_ADC_B = 5  # Full Scale Range setting for ADC_B
        COMPARE_LIST_A = 6  # Compare setting for ADC_A
        COMPARE_LIST_B = 7  # Compare setting for ADC_B

        RES_COMPARE_A0 = 0x10
        RES_COMPARE_A1 = 0x11
        RES_COMPARE_A2 = 0x12
        RES_COMPARE_A3 = 0x13
        RES_COMPARE_B0 = 0x14
        RES_COMPARE_B1 = 0x15
        RES_COMPARE_B2 = 0x16
        RES_COMPARE_B3 = 0x17

        SHUNT_A0 = 0x18
        SHUNT_A1 = 0x19
        SHUNT_A2 = 0x1A
        SHUNT_A3 = 0x1B
        SHUNT_B0 = 0x1C
        SHUNT_B1 = 0x1D
        SHUNT_B2 = 0x1E
        SHUNT_B3 = 0x1F

        CAL_INPUT = 0x20  # Register for calibration input voltage
        CAL_COMPARE = 0x21  # Register for calibration compare setting
        CAL_CTRL = 0x22  # Register to start calibration process
        CAL_STATUS = 0x23  # Calibration staus reg (busy/success/failure)
    

    class DataRate(Enum):  # Values taken from ADS1115_WE lib
        DR_8_SPS = 0x0000
        DR_16_SPS = 0x0020
        DR_32_SPS = 0x0040
        DR_64_SPS = 0x0060
        DR_128_SPS = 0x0080
        DR_250_SPS = 0x00A0
        DR_475_SPS = 0x00C0
        DR_860_SPS = 0x00E0

    class FullScaleRange(Enum):  # Values taken from ADS1115_WE lib
        FSR_6144_MV = 0x0000
        FSR_4096_MV = 0x0200
        FSR_2048_MV = 0x0400
        FSR_1024_MV = 0x0600
        FSR_512_MV = 0x0800
        FSR_256_MV = 0x0A00

    class ChannelCompare(Enum):
        IN0_IN1 = 0b1000
        IN0_IN3 = 0b1001
        IN1_IN3 = 0b1010
        IN2_IN3 = 0b1011
        IN0_GND = 0b1100
        IN1_GND = 0b1101
        IN2_GND = 0b1110
        IN3_GND = 0b1111

    ADC_MAX_VALUE = 2**15  # 16-bit ADC, so max value is 2^15
    SHUNT_SCALE_FACTOR = 0.01  # Shunt values are in 0.01 Ohms

    CAL_CTRL_START_CALIBRATION = 0x0001
    CAL_CTRL_CLEAR_CALIBRATION = 0x0002
    CAL_CTRL_SAVE_CALIBRATION = 0x0004
    CAL_CTRL_LOAD_CALIBRATION = 0x0008
    CAL_CTRL_ADC_A = 0x1000
    CAL_CTRL_ADC_B = 0x2000

    CAL_STS_BUSY_ADC_A = 0x0001
    CAL_STS_BUSY_ADC_B = 0x0002

    def __init__(self, modbus_client, slave_id):
        super().__init__(modbus_client, slave_id)
        self.compare_list_a = 0
        self.compare_list_b = 0
        self.adc_a_fsr = None
        self.adc_b_fsr = None

    def set_data_rate(self, adc_a_rate: DataRate, adc_b_rate: DataRate):
        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.DR_ADC_A.value,
            [adc_a_rate.value, adc_b_rate.value],
        )

    def set_full_scale_range(
        self, adc_a_fsr: FullScaleRange, adc_b_fsr: FullScaleRange
    ):
        self.adc_a_fsr = adc_a_fsr
        self.adc_b_fsr = adc_b_fsr

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.FSR_ADC_A.value,
            [adc_a_fsr.value, adc_b_fsr.value],
        )

    def set_compare_list(
        self, adc_a_compare: list[ChannelCompare], adc_b_compare: list[ChannelCompare]
    ):
        assert len(adc_a_compare) <= 4, "Can only compare up to 4 channels for ADC_A"
        assert len(adc_b_compare) <= 4, "Can only compare up to 4 channels for ADC_B"

        def encode_compare(compare_list):
            value = 0
            for compare in compare_list:
                value |= compare.value
                value <<= 4  # Shift left for next compare
            value >>= 4  # Correct position after last compare
            return value

        self.compare_list_a = encode_compare(list(reversed(adc_a_compare)))
        self.compare_list_b = encode_compare(list(reversed(adc_b_compare)))

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.COMPARE_LIST_A.value,
            [self.compare_list_a, self.compare_list_b],
        )

    def read_all_channels(self):
        if self.compare_list_a == 0 and self.compare_list_b == 0:
            return []  # No channels to read

        start_addres = self.RegisterAddress.RES_COMPARE_A0.value
        end_address = self.RegisterAddress.RES_COMPARE_B3.value
        if self.compare_list_a == 0:
            start_addres = self.RegisterAddress.RES_COMPARE_B0.value
        if self.compare_list_b == 0:
            end_address = self.RegisterAddress.RES_COMPARE_A3.value

        channel_count = end_address - start_addres + 1
        assert (
            channel_count == 4 or channel_count == 8
        ), "Expected 4 or 8 channels based on compare lists"

        regs = self.client.read_registers(
            self.slave_id,
            start_addres,
            channel_count,
        )

        def convert_fsr(value):
            if value == AnalogInputs.FullScaleRange.FSR_6144_MV.value:
                return 6144
            elif value == AnalogInputs.FullScaleRange.FSR_4096_MV.value:
                return 4096
            elif value == AnalogInputs.FullScaleRange.FSR_2048_MV.value:
                return 2048
            elif value == AnalogInputs.FullScaleRange.FSR_1024_MV.value:
                return 1024
            elif value == AnalogInputs.FullScaleRange.FSR_512_MV.value:
                return 512
            elif value == AnalogInputs.FullScaleRange.FSR_256_MV.value:
                return 256
            else:
                raise ValueError(f"Unknown FSR value: {value}")

        if not self.adc_a_fsr:
            raise ValueError("ADC_A FSR not set, cannot convert raw values to mV")
        if not self.adc_b_fsr:
            raise ValueError("ADC_B FSR not set, cannot convert raw values to mV")

        fsr_a = convert_fsr(self.adc_a_fsr.value)
        fsr_b = convert_fsr(self.adc_b_fsr.value)

        def to_signed16(val):
            return val - 0x10000 if val >= 0x8000 else val

        for i in range(4):
            if start_addres == self.RegisterAddress.RES_COMPARE_A0.value:
                regs[i] = to_signed16(regs[i]) * fsr_a / self.ADC_MAX_VALUE
                if end_address == self.RegisterAddress.RES_COMPARE_B3.value:
                    regs[i + 4] = to_signed16(regs[i + 4]) * fsr_b / self.ADC_MAX_VALUE
            else:
                regs[i] = to_signed16(regs[i]) * fsr_b / self.ADC_MAX_VALUE

        return regs

    def wait_ready_for_calibration(self, adc_id: AdcId, timeout=1.0):
        start_time = time()
        while True:
            status = self.client.read_registers(
                self.slave_id, self.RegisterAddress.CAL_STATUS.value, 1
            )[0]
            if (
                (adc_id == self.AdcId.ADC_A and (status & self.CAL_STS_BUSY_ADC_A))
                or (adc_id == self.AdcId.ADC_B and (status & self.CAL_STS_BUSY_ADC_B))
                or (
                    adc_id == self.AdcId.ADC_AB
                    and (status & (self.CAL_STS_BUSY_ADC_A | self.CAL_STS_BUSY_ADC_B))
                )
            ):
                sleep(0.1)  # Wait a bit before checking again
            else:
                break

            if time() - start_time > timeout:
                raise TimeoutError(
                    "Calibration timed out waiting for busy status to clear."
                )

    def calibrate_channel(
        self, adc_id: AdcId, compare: ChannelCompare, voltage_mv: int
    ):
        # Wait for any ongoing calibration to finish
        self.wait_ready_for_calibration(adc_id)

        input_value = voltage_mv
        compare_value = compare.value
        control_value = self.CAL_CTRL_START_CALIBRATION

        if adc_id == self.AdcId.ADC_A or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_A
        if adc_id == self.AdcId.ADC_B or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_B

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.CAL_INPUT.value,
            [input_value, compare_value, control_value],
        )

    def save_calibration(self, adc_id: AdcId):
        control_value = self.CAL_CTRL_SAVE_CALIBRATION
        if adc_id == self.AdcId.ADC_A or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_A
        if adc_id == self.AdcId.ADC_B or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_B

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.CAL_CTRL.value,
            [control_value],
        )

    def clear_calibration(self, adc_id: AdcId):
        control_value = self.CAL_CTRL_CLEAR_CALIBRATION
        if adc_id == self.AdcId.ADC_A or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_A
        if adc_id == self.AdcId.ADC_B or adc_id == self.AdcId.ADC_AB:
            control_value |= self.CAL_CTRL_ADC_B

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.CAL_CTRL.value,
            [control_value],
        )

    def set_shunt_values(self, adc_a_shunts: list[float], adc_b_shunts: list[float]):
        assert len(adc_a_shunts) == 4, "ADC_A shunt values must be a list of 4 floats"
        assert len(adc_b_shunts) == 4, "ADC_B shunt values must be a list of 4 floats"

        adc_shunts = adc_a_shunts + adc_b_shunts
        adc_shunts = [int(s / self.SHUNT_SCALE_FACTOR) for s in adc_shunts]  # Convert to 0.01 Ohms

        self.client.write_registers(
            self.slave_id,
            self.RegisterAddress.SHUNT_A0.value,
            adc_shunts,
        )
    
    def get_shunt_values(self):
        regs = self.client.read_registers(
            self.slave_id,
            self.RegisterAddress.SHUNT_A0.value,
            8,
        )

        # Convert from 0.01 Ohms to float values
        regs = [r * self.SHUNT_SCALE_FACTOR for r in regs]
        return regs[:4], regs[4:]  # Return two lists: ADC_A shunts and ADC_B shunts
    
    def identify(self):
        return f"AnalogInputs ID {self.slave_id}"
