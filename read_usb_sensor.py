import datetime
import logging
import os
import re
import sys
import time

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

    filesink1 = CsvSink(CSV_DATA_PATH, "env_1")
    filesink2 = CsvSink(CSV_DATA_PATH, "env_2")
    LOG.info(f"CSV output directory: {CSV_DATA_PATH}")
    dbsink = InfluxSink("HADES-Cave")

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
            LOG.debug(f"=========  recieved new serial message at {timestamp.isoformat(' ')}  =========")

            x = x.decode().strip()
            LOG.debug(x)
            regex_res = re.search(r"\$ T1:\s+(\S*) P1:\s+(\S*) RH1:\s+(\S*) T2:\s+(\S*) P2:\s+(\S*) RH2:\s+(\S*)", x)
            values = [0.0] * 6
            if regex_res:
                for i in range(6):
                    try:
                        val = float(regex_res.group(i+1))
                        values[i] = val
                    except ValueError:
                        LOG.debug(f"Error at value i={i}", exc_info=True)
                filesink1.write_row(timestamp, values[0], values[1], values[2])
                filesink2.write_row(timestamp, values[3], values[4], values[5])
                dbsink.write_row(timestamp, values[0], values[1], values[2], "sensor 1")
                dbsink.write_row(timestamp, values[3], values[4], values[5], "sensor 2")
                LOG.debug(
                    f"| Sensor1: {values[0]:05.2f} C, {values[1]:07.2f} mbar, {values[2]:06.2f} % | Sensor2: {values[3]:05.2f} C, {values[4]:07.2f} mbar, {values[5]:06.2f} % "
                )
            else:
                LOG.error("Regex could not find env data in serial input.")

    except KeyboardInterrupt:
        filesink1.close()
        filesink2.close()
        dbsink.close()
        ser.close()
        LOG.info("Keyboard Interrupt. Exit.")
        sys.exit()


if __name__ == "__main__":
    #LOG.setLevel("DEBUG")
    main()
