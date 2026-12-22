import pytest
from modbus_devices.devices import analog_inputs
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.analog_inputs import AnalogInputs
from modbus_devices.helper import find_serial_interface
from time import sleep

SLAVE_ID = 1
BAUD_RATE = 115200


@pytest.fixture
def modbus_client():
    serial_port = find_serial_interface()
    client = ModbusClient("rtu", port=serial_port, baudrate=BAUD_RATE)
    try:
        yield client
    finally:
        client.close()


class TestAnalogInputs:
    def test_identify(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        assert analog_inputs.identify() == f"AnalogInputs ID {SLAVE_ID}"

    def test_set_slave_id(self, modbus_client):
        new_slave_id = 42
        assert new_slave_id is not SLAVE_ID

        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        analog_inputs.set_slave_id(new_slave_id)
        assert analog_inputs.slave_id == new_slave_id

        # Reset to original ID for other tests
        analog_inputs.set_slave_id(SLAVE_ID)
        assert analog_inputs.slave_id == SLAVE_ID

    def test_set_baud_rate(self, modbus_client):
        new_baudrate = 921600
        assert new_baudrate != BAUD_RATE

        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        analog_inputs.set_baud_rate(new_baudrate // 100)
        sleep(0.1)  # Wait for device to apply new baud rate

        # Reset to original baud rate for other tests
        modbus_client.client.socket.baudrate = new_baudrate
        analog_inputs.set_baud_rate(BAUD_RATE // 100)  # Reset to original baud rate

    def test_set_data_rate(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        dr = AnalogInputs.DataRate.DR_128_SPS
        analog_inputs.set_data_rate(adc_a_rate=dr, adc_b_rate=dr)

    def test_set_full_scale_range(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        fsr = AnalogInputs.FullScaleRange.FSR_6144_MV
        analog_inputs.set_full_scale_range(adc_a_fsr=fsr, adc_b_fsr=fsr)

    def test_set_compare_list(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        compare = [
            AnalogInputs.ChannelCompare.IN0_GND,
            AnalogInputs.ChannelCompare.IN1_GND,
        ]
        analog_inputs.set_compare_list(adc_a_compare=compare, adc_b_compare=[])

    def test_read_all_channels(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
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

        analog_inputs.set_compare_list(adc_a_compare=compare, adc_b_compare=compare)
        sleep(1.0)  # Wait for device to start measurements
        for i in range(6):
            sleep(0.1)  # Wait between reads
            readings = analog_inputs.read_all_channels()
            for j, reading in enumerate(readings):
                print(f"Reading {i}|{j}: {reading:.2f} mV")

    def test_calibrate_channels(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        compare_list = [
            AnalogInputs.ChannelCompare.IN0_GND,
            AnalogInputs.ChannelCompare.IN1_GND,
            AnalogInputs.ChannelCompare.IN2_GND,
            AnalogInputs.ChannelCompare.IN3_GND,
        ]
        for compare in compare_list:
            adc_id = AnalogInputs.AdcId.ADC_B
            voltage_mv = 4121
            analog_inputs.calibrate_channel(
                adc_id=adc_id, compare=compare, voltage_mv=voltage_mv
            )

    def test_save_calibration(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        adc_id = AnalogInputs.AdcId.ADC_AB
        analog_inputs.save_calibration(adc_id=adc_id)

    def test_clear_calibration(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)
        adc_id = AnalogInputs.AdcId.ADC_AB
        analog_inputs.clear_calibration(adc_id=adc_id)

    def test_set_shunt_values(self, modbus_client):
        analog_inputs = AnalogInputs(modbus_client, slave_id=SLAVE_ID)

        # Backup current shunt values to restore later
        backup_a_shunts, backup_b_shunts = analog_inputs.get_shunt_values()

        adc_a_shunts = [384.5, 220.0, 220.0, 220.0]  # Example shunt values in Ohms
        adc_b_shunts = [220.0, 220.0, 220.0, 220.0]  # Example shunt values in Ohms
        analog_inputs.set_shunt_values(adc_a_shunts=adc_a_shunts, adc_b_shunts=adc_b_shunts)

        # Verify that the shunt values were set correctly
        read_a_shunts, read_b_shunts = analog_inputs.get_shunt_values()
        assert read_a_shunts == adc_a_shunts
        assert read_b_shunts == adc_b_shunts

        # Restore original shunt values
        analog_inputs.set_shunt_values(adc_a_shunts=backup_a_shunts, adc_b_shunts=backup_b_shunts)
