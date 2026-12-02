import sys
import os
import datetime
import pandas as pd
from matplotlib import pyplot as plt
import matplotlib.dates


def main(csv_path: str):
    

    csv_data = pd.read_csv(csv_path, header=0, parse_dates=[1], date_format="%Y-%m-%d %H:%M:%S")
    #print(csv_data.head())

    #start_time = datetime.datetime.now() - datetime.timedelta(days=2)
    start_time = csv_data.iloc[0]["Time"].to_pydatetime()
    end_time = csv_data.iloc[-1]["Time"].to_pydatetime()
    #print(start_time)
    #print(csv_data.iloc[-1]["Time"] )

    data_since = csv_data.loc[csv_data['Time'] >= start_time.strftime("%Y-%m-%d %H:%M")]

    fig, (axes_press, axes_temp) = plt.subplots(2, 1, sharex=True, figsize=(16,9),
            gridspec_kw={ 'hspace': 0.05, 'left': 0.07, 'right':0.95, 'top':0.95, 'bottom':0.09})


    axes_press.plot(data_since["Time"],data_since["Pressure hPa"], ".")
    axes_press.set_ylabel("Atmospheric Pressure / hPa")
    axes_press.grid(which='both', linestyle='--')

    axes_temp.plot(data_since["Time"],data_since["Temperature C"], ".", color='green')
    axes_temp.set_ylabel("Temperature / Deg. C")
    axes_temp.set_xlabel("Time")
    axes_temp.grid(which='both', linestyle='--')
    axes_temp.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d.%m.%y %H:%M"))

    png_filename = "sensordaten.png"
    png_path = os.path.join(os.path.dirname(csv_path), png_filename)
    #print(png_path)
    #fig.savefig(png_path)
    plt.show()


if __name__ == "__main__":
    csv_filename = sys.argv[1] if len(sys.argv) > 1 else ""
    if not csv_filename:
        print("No csv file specified.")
        sys.exit()

    csv_fullpath = os.path.abspath(csv_filename)

    main(csv_fullpath)
