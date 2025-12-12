################################### READ ME #######################################
"""
This program used to copy over the re-simulated vehicle stop data, but has now been
repurposed to instead perform the same algorithm that ev-fleet-sim does. This used to 
save the files to the same directory as the folder_name.py

The program now calculates if the vehicle is stopped based on two parameters:
    -   is the vehicles velocity lower than 10 km/h - this can be considered as 
        stopping due to gps inaccuracy
    -   is the vehicle within a 20m radius of this stop location in the next instance

"""
import os
import pandas as pd
from haversine import haversine
import sys
import time


source_folder = "D:\Masters\Simulations\Simulation_5\Inputs"


# Display progress bar for simulation
def progress_bar(current, total, start_time):
    bar_length = 40
    filled_length = int(bar_length * current / total)
    percentage = current / total * 100
    elapsed_time = int((time.time() - start_time))  # Calculate elapsed time in minutes
    bar = '=' * filled_length + '-' * (bar_length - filled_length)
    sys.stdout.write(f'\r[{bar}] {percentage:.2f}% Elapsed Time: {elapsed_time} seconds')
    sys.stdout.flush()



# Iterate through the subfolders in the source folder
for root, dirs, files in os.walk(source_folder):
    for folder in dirs:
        # Construct the full path to the current subfolder
        subfolder_path = os.path.join(root, folder)

        # Iterate through the files within the current subfolder
        for file_name in os.listdir(subfolder_path):

            # Check if the file name matches the desired name
            if file_name == "fcd.out.csv":
                # Construct the full path to the current file
                file_path = os.path.join(subfolder_path, file_name)

                vehicle = pd.read_csv(file_path)
                vehicle_lat = vehicle['vehicle_x']
                vehicle_long = vehicle['vehicle_y']
                vehicle_speed = vehicle['vehicle_speed']

                vehicle_stopped = False

                save_stop = [False for _ in range(len(vehicle_lat))]

                start_time = time.time()

                print(f'{subfolder_path}')

                for i in range(0, len(vehicle_lat)):


                    # Vehicle has stopped for the first time
                    if vehicle_speed[i] < 1 and vehicle_stopped == False:
                        stop_location = (vehicle_lat[i], vehicle_long[i])
                        vehicle_stopped = True
                        save_stop[i] = vehicle_stopped

                    # Vehicle is stopped, but need to see if it is continued to stop
                    if vehicle_stopped == True:
                        current_location = (vehicle_lat[i], vehicle_long[i])
                        distance_drifted = haversine(current_location, stop_location, unit = 'm')
                        if vehicle_speed[i] >= 10 or distance_drifted >= 25:
                            vehicle_stopped = False
                            save_stop[i] = vehicle_stopped
                        else:
                            save_stop[i] = vehicle_stopped

                    if i % 100 == 0:  # Update the progress and elapsed time every 100 iterations
                        progress_bar(i, len(vehicle_lat), start_time)

                print('\n')    
            
                
                file_path = os.path.join(subfolder_path, 'stop_time.csv')

                save_stop = pd.DataFrame(save_stop, columns=['Stop'])

                save_stop.to_csv(file_path, index=False)


