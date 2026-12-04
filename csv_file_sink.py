import os
import threading
from datetime import datetime
from pathlib import Path


class CsvSink:
    def __init__(self, directory, prefix="env_data"):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.fieldnames = ["Timestamp", "Temperature_C", "Pressure_hPa", "Humidity_%"]
        self.prefix = prefix

        self._lock = threading.Lock()
        self._file = None
        self._current_day = None

    # --- intern ---------------------------------------------------------
    def _path_for(self, today):
        suffix = today.strftime("%Y-%m-%d")
        return self.directory / f"{self.prefix}_{suffix}.csv"

    def _open(self, today):
        path = self._path_for(today)
        is_new = not path.exists() or path.stat().st_size == 0
        self._file = open(path, "a", newline="", encoding="utf-8", buffering=1)
        if is_new:
            header = ",".join(self.fieldnames)
            self._file.write(header + "\n")
        self._current_day = today.date()

    def _flush(self):
        if self._file:
            self._file.flush()
            os.fsync(self._file.fileno())

    # --- öffentliche API --------------------------------------------------
    def write_row(
        self, timestamp: datetime, temp: float, pressure: float, humidity: float
    ):
        """Write one row of datapoints to the csv file

        Args:
            timestamp (datetime): Acquisistion time of data with microseconds precision
            temp (float): Temperature value in degree Celsius
            pressure (float): Atmospheric pressure in mbar / hPa
            humidity (float): Relative humidity in %
        """
        with self._lock:
            if self._file is None or (timestamp.date() != self._current_day):
                self.close_unlocked()
                self._open(timestamp)
            # write row:
            time_str = timestamp.isoformat(" ", "microseconds")
            temp_str = f"{temp:05.2f}"
            press_str = f"{pressure:07.2f}"
            humi_str = f"{humidity:06.2f}"
            if self._file:
                self._file.write(f"{time_str},{temp_str},{press_str},{humi_str}\n")
            self._flush()

    def close_unlocked(self):
        if self._file:
            self._flush()
            self._file.close()
            self._file = None

    def close(self):
        with self._lock:
            self.close_unlocked()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


if __name__ == "__main__":
    import random
    import time

    csv_sink = CsvSink("data")

    for _ in range(5):
        csv_sink.write_row(
            datetime.now(),
            random.uniform(15.0, 25.0),
            random.uniform(995.0, 1020.0),
            random.uniform(20.0, 70.0),
        )
        time.sleep(5)

    csv_sink.close()
