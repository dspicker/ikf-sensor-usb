"""Gude EPC 1202: Temperatur und rel. Luftfeuchte alle 5 s per SNMP auslesen.
Benötigt pysnmp >= 7:  pip install pysnmp
Aufruf:  python3 epc_sensor.py          (Messschleife)
         python3 epc_sensor.py --walk   (Sensortabelle anzeigen, um OIDs zu finden)
"""
import asyncio
import sys
import time
from datetime import datetime

from pysnmp.hlapi.v3arch.asyncio import (
    SnmpEngine, CommunityData, UdpTransportTarget, ContextData,
    ObjectType, ObjectIdentity, get_cmd, walk_cmd,
)

from influx_db_sink import InfluxSink

HOST = "10.203.1.39"
COMMUNITY = "public"
INTERVAL = 5.0  # Sekunden

SENSOR_TABLE = "1.3.6.1.4.1.28507.43.1.6.1"   # epc1202SensorTable
SENSOR_INDEX = 1                               # externer Sensor (Zeile in der Tabelle)

# Spaltennummern aus dem snmpwalk/--walk eintragen:
COL_TEMP = 2
COL_HUMIDITY = 3 
SCALE = 10.0      # Gude liefert 0,1-Einheiten (235 -> 23,5)

OID_TEMP = f"{SENSOR_TABLE}.1.{COL_TEMP}.{SENSOR_INDEX}"
OID_HUM = f"{SENSOR_TABLE}.1.{COL_HUMIDITY}.{SENSOR_INDEX}"


async def make_target():
    return await UdpTransportTarget.create((HOST, 161), timeout=2, retries=1)


async def walk_table():
    engine = SnmpEngine()
    target = await make_target()
    async for err_ind, err_stat, _, var_binds in walk_cmd(
        engine, CommunityData(COMMUNITY, mpModel=1), target, ContextData(),
        ObjectType(ObjectIdentity(SENSOR_TABLE)), lexicographicMode=False,
    ):
        if err_ind or err_stat:
            print("Fehler:", err_ind or err_stat.prettyPrint())
            break
        for vb in var_binds:
            print(vb.prettyPrint())
    engine.close_dispatcher()


async def read_once(engine, target):
    err_ind, err_stat, _, var_binds = await get_cmd(
        engine, CommunityData(COMMUNITY, mpModel=1), target, ContextData(),
        ObjectType(ObjectIdentity(OID_TEMP)),
        ObjectType(ObjectIdentity(OID_HUM)),
    )
    if err_ind:
        raise RuntimeError(str(err_ind))
    if err_stat:
        raise RuntimeError(err_stat.prettyPrint())
    temp, hum = (int(vb[1]) / SCALE for vb in var_binds)
    return temp, hum


async def main():
    dbsink = InfluxSink("HADES-Cave")
    engine = SnmpEngine()
    target = await make_target()
    next_t = time.monotonic()
    while True:
        try:
            temp, hum = await read_once(engine, target)
            tz_info = datetime.now().astimezone().tzinfo
            timestamp = datetime.now(tz=tz_info)
            print(f"{datetime.now().isoformat(timespec='seconds')}  "
                  f"T = {temp:.1f} °C   rF = {hum:.1f} %")
            dbsink.write_row(timestamp, temp, 0.0, hum, "pdu_sensor")
        except Exception as e:
            print(f"{datetime.now().isoformat(timespec='seconds')}  Fehler: {e}")
        next_t += INTERVAL                      # driftfreier 5-s-Takt
        await asyncio.sleep(max(0, next_t - time.monotonic()))


if __name__ == "__main__":
    try:
        asyncio.run(walk_table() if "--walk" in sys.argv else main())
    except KeyboardInterrupt:
        pass