import time
from modbus_devices.devices import hbridge
from modbus_devices.modbus_client import ModbusClient
from modbus_devices.devices.hbridge import HBridge
from modbus_devices.helper import find_serial_interface

SLAVE_ID = 2
BAUD_RATE = 115200


def pwm_demo_example():
    client = ModbusClient("rtu", port=find_serial_interface(), baudrate=BAUD_RATE)
    hbridge = HBridge(client, slave_id=SLAVE_ID)

    # Set PWM frequency and enable both outputs
    pwm_freq_hz = 19000
    hbridge.set_frequency(left_freq_hz=pwm_freq_hz, right_freq_hz=pwm_freq_hz)
    hbridge.enable(left_enable=True, right_enable=True)

    hbridge.set_right_pwm(0)  # Right actuator on
    for i in range(4):
        hbridge.set_left_pwm(0.1)  # Left actuator on
        time.sleep(3)
        hbridge.set_left_pwm(1.0)  # Left actuator on
        time.sleep(2)

    hbridge.set_pwm(left_pwm=0.0, right_pwm=0.0)  # Both actuators off

    # Disable both outputs (tri-state)
    hbridge.enable(left_enable=False, right_enable=False)


def speed_demo_example():
    client = ModbusClient("rtu", port=find_serial_interface(), baudrate=BAUD_RATE)
    hbridge = HBridge(client, slave_id=SLAVE_ID)

    # Set PWM frequency and enable both outputs
    hbridge.set_frequency(left_freq_hz=8000, right_freq_hz=8000)
    hbridge.enable(left_enable=True, right_enable=True)

    # Motor speed demo
    hbridge.set_speed(1.0, ramp_rate=1.0)  # Forward
    time.sleep(1)
    hbridge.set_speed(-1.0, ramp_rate=1.0)  # Reverse
    time.sleep(1)
    hbridge.set_speed(0, ramp_rate=1.0)  # Stop

    # Valve/actuator demo
    hbridge.set_left_pwm(1.0)  # Left actuator on
    hbridge.set_right_pwm(1.0)  # Right actuator on
    time.sleep(1)
    hbridge.set_pwm(left_pwm=0.0, right_pwm=0.0)  # Both actuators off

    # Disable both outputs (tri-state)
    hbridge.enable(left_enable=False, right_enable=False)


def configure_hbridge_example():
    client = ModbusClient("rtu", port=find_serial_interface(), baudrate=BAUD_RATE)
    hbridge = HBridge(client, slave_id=SLAVE_ID)

    # Change Slave ID and baud rate
    hbridge.set_slave_id(3)
    hbridge.set_baud_rate(1000000)  # 1 Mbps


def read_currents_example():
    duration = 1  # seconds

    client = ModbusClient("rtu", port=find_serial_interface(), baudrate=BAUD_RATE)
    hbridge = HBridge(client, slave_id=SLAVE_ID)

    # Set PWM frequency and enable both outputs
    hbridge.set_frequency(left_freq_hz=8000, right_freq_hz=8000)
    hbridge.enable(left_enable=True, right_enable=True)

    # Motor speed demo
    hbridge.set_speed(0.1)  # Forward
    start_time = time.monotonic()

    while (time.monotonic() - start_time) < duration:
        motorA = max(hbridge.get_currents())  # Read currents in A
        print(f"Motor current (A): {motorA}")
        time.sleep(0.05)

    hbridge.set_speed(0.0)  # Stop


def current_calibration_example():
    ACTUAL_CURRENT = 4.2  # Actual current in Amps for calibration
    pwm_value = 0.4  # PWM value for calibration (50% duty cycle)

    client = ModbusClient("rtu", port=find_serial_interface(), baudrate=BAUD_RATE)
    hbridge = HBridge(client, slave_id=SLAVE_ID)

    # Calibrate current sensors
    hbridge.set_current_gains(1.0, 1.0)  # Reset gains to 1.0 for calibration
    hbridge.enable(left_enable=True, right_enable=True)

    # Measure left current with known load
    hbridge.set_pwm(left_pwm=pwm_value, right_pwm=0.0)
    time.sleep(1.0)
    current_left, _ = hbridge.get_currents()
    print(f"Measured current (A): Left={current_left}")
    left_calib_factor = ACTUAL_CURRENT / current_left

    hbridge.set_pwm(left_pwm=0.0, right_pwm=0.0)
    time.sleep(1.0)

    # Measure right current with known load
    hbridge.set_pwm(left_pwm=0.0, right_pwm=pwm_value)
    time.sleep(1.0)
    _, current_right = hbridge.get_currents()
    print(f"Measured current (A): Right={current_right}")
    right_calib_factor = ACTUAL_CURRENT / current_right

    hbridge.set_pwm(left_pwm=0.0, right_pwm=0.0)
    hbridge.enable(left_enable=False, right_enable=False)

    # Write calibration factors to device
    hbridge.set_current_gains(left_calib_factor, right_calib_factor)
    print(f"Calib factors set: Left={left_calib_factor}, Right={right_calib_factor}")


if __name__ == "__main__":
    read_currents_example()
    # current_calibration_example()
