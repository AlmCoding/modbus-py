from modbus_devices.devices import analog_inputs
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.analog_inputs import AnalogInputs
from modbus_devices.helper import find_serial_interface
from time import sleep

SLAVE_ID = 1
BAUD_RATE = 115200


def get_modbus_client():
    serial_port = find_serial_interface()
    client = ModbusClient("rtu", port=serial_port, baudrate=BAUD_RATE)
    return client


if __name__ == "__main__":
    analog_inputs = AnalogInputs(get_modbus_client(), slave_id=SLAVE_ID)
    shunts_a, shunts_b = analog_inputs.get_shunt_values()

    print(f"Shunt values for ADC A: {shunts_a}")
    print(f"Shunt values for ADC B: {shunts_b}")

    analog_inputs.set_data_rate(
        adc_a_rate=AnalogInputs.DataRate.DR_250_SPS,
        adc_b_rate=AnalogInputs.DataRate.DR_250_SPS,
    )
    analog_inputs.set_full_scale_range(
        adc_a_fsr=AnalogInputs.FullScaleRange.FSR_6144_MV,
        adc_b_fsr=AnalogInputs.FullScaleRange.FSR_6144_MV,
    )
    compare = [
        AnalogInputs.ChannelCompare.IN0_GND,
        AnalogInputs.ChannelCompare.IN1_GND,
        AnalogInputs.ChannelCompare.IN2_GND,
        AnalogInputs.ChannelCompare.IN3_GND,
    ]

    analog_inputs.set_compare_list(adc_a_compare=compare, adc_b_compare=[])
    readings = analog_inputs.read_all_channels()
    print(f"Readings from all channels: {readings}")

    i = readings[0] / shunts_a[0]
    print(f"Current for channel 0: {i} mA")
