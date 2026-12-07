import logging
import os
from datetime import datetime

import influxdb_client
from dotenv import load_dotenv
from influxdb_client.client.write_api import SYNCHRONOUS

# import sys
# from pathlib import Path

load_dotenv()

URL = os.environ.get("INFLUX_URL", "http://localhost:8086")
TOKEN = os.environ["INFLUX_TOKEN"]
ORG = os.environ["INFLUX_ORG"]
BUCKET = os.environ.get("INFLUX_BUCKET", "environment")
# BUFFER_PATH = os.environ["CSV_DATA_PATH"]
# CHUNK  = 5000

# -------- Logging --------
LOG = logging.getLogger("usb_sensor")
# LOG.setLevel("INFO")
# logging.captureWarnings(True)
# log_formatter = logging.Formatter("%(asctime)s [ %(levelname)8s ] %(message)s ")
# log_terminal_handler = logging.StreamHandler(sys.stdout)
# log_terminal_handler.setFormatter(log_formatter)
# log_terminal_handler.setLevel(1)
# LOG.addHandler(log_terminal_handler)


class InfluxSink:
    def __init__(self, location_tag: str = "somewhere"):
        # self._buffer = Path(BUFFER_PATH) / "usb_influx_sink_buffer.csv"
        # self._buffer.mkdir(parents=True, exist_ok=True)
        self.client = influxdb_client.InfluxDBClient(
            url=URL, token=TOKEN, org=ORG, timeout=5000
        )
        self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
        self.location = location_tag
        LOG.info("InfluxDB data sink initialised")

    def _send(self, lines):
        self.write_api.write(
            bucket=BUCKET,
            record=lines,
            write_precision=influxdb_client.WritePrecision.US,
        )

    def write_row(
        self, timestamp: datetime, temp: float, pressure: float, humidity: float, tag_dev:str = "pht sensor"
    ):
        """Write one row of datapoints to the database

        Args:
            timestamp (datetime): Acquisistion time of data with microseconds precision
            temp (float): Temperature value in degree Celsius
            pressure (float): Atmospheric pressure in mbar / hPa
            humidity (float): Relative humidity in %
        """
        point = (
            influxdb_client.Point("usb_env_sensor")
            .tag("location", self.location)
            .tag("device", tag_dev)
            .field("temperature_c", temp)
            .field("pressure_mbar", pressure)
            .field("humidity_rel", humidity)
            .time(timestamp)
        )

        self._send(point)

    def close(self):
        self.write_api.close()
