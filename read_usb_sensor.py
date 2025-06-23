import time
import sys
import re
import serial
import serial.tools.list_ports
import serial.tools.list_ports_common

comports = serial.tools.list_ports.comports()

my_comport = serial.tools.list_ports_common.ListPortInfo("")
print("### Found the following com ports ")
for port in comports:
    print(f"    {port}")
    if port.vid :
        my_comport = port
        #print(f"VID {port.vid} PID {port.pid} serial {port.serial_number} \
#loc {port.location} manufacturer {port.manufacturer} product {port.product} interface {port.interface}")
        #print(f"hwid {port.hwid}")

print(f'\n### Using device "{my_comport.description}" at {my_comport.device} \n')
print("### Testing connection...")
ser = serial.Serial(my_comport.device, 9600)
line1 = ser.readline().decode().strip()
time.sleep(0.5)
line1 = ser.readline().decode().strip()
#print(line1)
if "$ T1: " not in line1:
    print("Error, wrong USB device or sensor not sending data.")
    sys.exit()

filename = "sensordaten.csv"
csv_header = "Time               , Temp , Pressure"
out_file = open(filename, "a", encoding="utf-8")

print("### Start reading sensor data. Stop with < Ctrl-C > ")
print(f"### Writing to file: {filename}")
print(csv_header)
try:
    while True:
        try:
            x = ser.readline()
        except serial.SerialException as exc:
            print("# USB connection error:")
            print(exc)
            print("# Trying again in 10 sec.\n")
            ser.close()
            time.sleep(10.0)
            try:
                ser.open()
            except serial.SerialException:
                pass
            else:
                print("# Success! Continue reading sensor data ")
                print(csv_header)
            continue

        time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        x = x.decode().strip()
        regex_res = re.search(r"\$ T1: (\S*) P1: (\S*) RH1:", x)
        temp_str = ""
        press_str = ""
        if regex_res:
            temp_str = regex_res.group(1)
            press_str = regex_res.group(2)
            out_file.write(f"{time_str}, {temp_str}, {press_str}\n")
        print(f"{time_str}, {temp_str}, {press_str}")

except KeyboardInterrupt:
    out_file.close()
    ser.close()
    print("\n### Keyboard Interrupt. Exit.")
    sys.exit()




