from serial.tools import list_ports


def find_serial_interface():
    valid_keys = ["serial port", "usb-serial"]

    for port in list_ports.comports():
        print(f"Found port: {port.device} - {port.description}")
        if (
            any(key in (port.description or "").lower() for key in valid_keys)
            and port.device
        ):
            return port.device
    raise Exception("No valid Serial Port found!")
