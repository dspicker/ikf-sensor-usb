import datetime
import logging
import os
import re
import sys
import time
from zoneinfo import ZoneInfo

import serial
import serial.tools.list_ports
import serial.tools.list_ports_common
from dotenv import load_dotenv

from csv_file_sink import CsvSink
from influx_db_sink import InfluxSink

# -------- Logging --------
LOG = logging.getLogger("usb_sensor")
LOG.setLevel("INFO")
logging.captureWarnings(True)
log_formatter = logging.Formatter("%(asctime)s [ %(levelname)8s ] %(message)s ")
log_terminal_handler = logging.StreamHandler(sys.stdout)
log_terminal_handler.setFormatter(log_formatter)
log_terminal_handler.setLevel(1)
LOG.addHandler(log_terminal_handler)


def init_serial_connection():
    comports = serial.tools.list_ports.comports()

    my_comport = serial.tools.list_ports_common.ListPortInfo("")
    LOG.debug("| Found the following com ports: ")
    for port in comports:
        LOG.debug(f"|     {port}")
        if port.vid:
            my_comport = port

    LOG.info(f'Using device "{my_comport.description}" at {my_comport.device}')
    ser = serial.Serial(my_comport.device, 9600)

    LOG.info("Testing connection...")
    test_str = "$ T1: "
    if test_str not in ser.readline().decode().strip():
        time.sleep(0.5)
        if test_str not in ser.readline().decode().strip():
            LOG.error("Error, wrong USB device or sensor not sending data.")
            raise serial.SerialException("Initialising USB connection failed.")
    LOG.info("... success!")
    return ser


def main():
    load_dotenv()
    CSV_DATA_PATH = os.environ.get("CSV_DATA_PATH", "data")

    ser = init_serial_connection()

    filesink = CsvSink(CSV_DATA_PATH)
    LOG.info(f"CSV output directory: {CSV_DATA_PATH}")
    dbsink = InfluxSink()

    LOG.info("Now reading sensor data. Stop with < Ctrl-C > ")
    LOG.debug("Timestamp, Temperature, Pressure, Humidity")

    try:
        while True:
            try:
                x = ser.readline()
            except serial.SerialException as exc:
                LOG.error("# USB connection error:")
                LOG.error(exc)
                LOG.error("# Trying again in 10 sec.")
                ser.close()
                time.sleep(10.0)
                try:
                    ser.open()
                except serial.SerialException:
                    pass
                else:
                    LOG.info("# Success! Continue reading sensor data ")
                continue

            # Get the local timezone:
            tz_info = datetime.datetime.now().astimezone().tzinfo
            timestamp = datetime.datetime.now(tz=tz_info)

            x = x.decode().strip()
            regex_res = re.search(r"\$ T1:\s+(\S*) P1:\s+(\S*) RH1:\s+(\S*) T2:", x)
            temp_val = 0.0
            press_val = 0.0
            humi_val = 0.0
            if regex_res:
                temp_val = float(regex_res.group(1))
                press_val = float(regex_res.group(2))
                humi_val = float(regex_res.group(3))
                filesink.write_row(timestamp, temp_val, press_val, humi_val)
                dbsink.write_row(timestamp, temp_val, press_val, humi_val)
                LOG.debug(
                    f"{timestamp.isoformat(' ')}, {temp_val:05.2f} C, {press_val:07.2f} mbar, {humi_val:06.2f} %"
                )
            else:
                LOG.error("Regex could not find env data in serial input.")

    except KeyboardInterrupt:
        filesink.close()
        dbsink.close()
        ser.close()
        LOG.info("Keyboard Interrupt. Exit.")
        sys.exit()


if __name__ == "__main__":
    # LOG.setLevel("DEBUG")
    main()
