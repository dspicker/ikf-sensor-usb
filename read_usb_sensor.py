import time
import sys
import os.path
import re
import serial
import serial.tools.list_ports
import serial.tools.list_ports_common

CSV_HEADER = "Epoch,Time,Temperature C,Pressure hPa,Humidity %"


def prepare_csv(csv_fullpath: str):
    """Try to open the csv file. Does nothing if it's already there.
    Creates the file and inserts the header, otherwise.

    Args:
        csv_fullpath (str): absolute path to the csv file
    """
    try:
        csv_file = open(csv_fullpath, "x", newline='', encoding='utf-8')
    except FileExistsError:
        return
    except PermissionError as exc:
        print(exc)
    else:
        with csv_file:
            csv_file.write(f"{CSV_HEADER}\n")


def main():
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
    ser = serial.Serial(my_comport.device, 9600)
    
    print("### Testing connection...")
    test_str = "$ T1: "
    if test_str not in ser.readline().decode().strip():
        time.sleep(0.5)
        if test_str not in ser.readline().decode().strip():
            print("Error, wrong USB device or sensor not sending data.")
            sys.exit()


    csv_filename = "sensordaten.csv"
    csv_fullpath = os.path.join(os.path.abspath(os.getcwd()), csv_filename)
    prepare_csv(csv_fullpath)

    out_file = open(csv_fullpath, "a", encoding="utf-8")

    print("### Start reading sensor data. Stop with < Ctrl-C > ")
    print(f"### Writing to file: {csv_fullpath}")
    print(CSV_HEADER)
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
                    print(CSV_HEADER)
                continue

            time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            epoch = time.mktime(time.localtime())

            x = x.decode().strip()
            #print(x)
            regex_res = re.search(r"\$ T1:\s+(\S*) P1:\s+(\S*) RH1:\s+(\S*) T2:", x)
            temp_str = ""
            press_str = ""
            humi_str = ""
            if regex_res:
                temp_str = regex_res.group(1)
                temp_str = f"{float(temp_str):05.2f}"
                press_str = regex_res.group(2)
                press_str = f"{float(press_str):07.2f}"
                humi_str = regex_res.group(3)
                humi_str = f"{float(humi_str):06.2f}"
                out_file.write(f"{epoch},{time_str},{temp_str},{press_str},{humi_str}\n")
            print(f"{epoch}, {time_str}, {temp_str} C, {press_str} mbar, {humi_str} %")

    except KeyboardInterrupt:
        out_file.close()
        ser.close()
        print("\n### Keyboard Interrupt. Exit.")
        sys.exit()


if __name__ == "__main__":
    abspath = os.path.abspath(__file__)
    dname = os.path.dirname(abspath)
    os.chdir(dname)

    main()
