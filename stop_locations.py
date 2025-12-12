################################################## READ ME ##################################################
"""
    This programme finds the stop locations and creates a dataframe with the first column being the location 
    in gps co-ordinates of the stop and the second being the time interval that it was stopped for. This is 
    then plotted on a map to visualise where the taxis stopped and for how long. Furthermore, this is split 
    for the GoMetro data and the MixTelematics data, as well as being split even further for home location 
    and general waiting location.

    What the stop locations are grouped according to. This is merely for the map and csv files would need to 
    be saved if that is what is required.
    - All stop locations
    - GM stop locations
    - MT stop locations
    - Home stop locations
    - Waiting stop locations
    - Home + MT stop locations
    - Home + GM stop locations
    - Waiting + MT stop locations
    - Waiting + GM stop locations

    These stop locations are then filtered through k-means clustering to reduce the number of points.

    /// OLD CODE ///
    This programme finds the stop locations of the taxis given 20, 10 and 5 minute stop intervals. It then
    plots the data on a map to visualise the stop locations to determine charging locations in
    available_charging.py. This information is also used to determine the trip information of the taxis for
    the scheduling problem

"""


import os
import pandas as pd
from tqdm import tqdm
import folium
from folium.plugins import HeatMap
from branca.colormap import StepColormap
from folium import plugins
from haversine import haversine
import re
#from sklearn.cluster import KMeans
from branca.colormap import LinearColormap

source_folder = 'D:/Masters/Simulations/Simulation_5/Usable_Data/'

### Functions
def is_point_in_stop(point, location):
    lat, lon = point
    latitudes = [coord[0] for coord in location]
    longitudes = [coord[1] for coord in location]
    min_lat, max_lat = min(latitudes), max(latitudes)
    min_lon, max_lon = min(longitudes), max(longitudes)
    
    if min_lat <= lat <= max_lat and min_lon <= lon <= max_lon:
        return True
    else:
        return False
    

def is_point_at_home(row, most_common):
    target_latitude = most_common[0]
    target_longitude = most_common[1]
    point_latitude = row['Latitude']
    point_longitude = row['Longitude']
    distance = haversine((target_latitude, target_longitude), (point_latitude, point_longitude), unit = 'm')
    return distance <= 150  

def calculate_center_coordinates(coordinates):
    num_coordinates = len(coordinates)

    if num_coordinates == 0:
        raise ValueError("The list of coordinates is empty.")

    sum_latitude = sum(lat for lat, lon in coordinates)
    sum_longitude = sum(lon for lat, lon in coordinates)

    center_latitude = sum_latitude / num_coordinates
    center_longitude = sum_longitude / num_coordinates

    return center_latitude, center_longitude

def map_letter_to_color(letter):
    color_mapping = {
        'S': 'blue',
        'E': 'green',
        'H': 'red',
        # Add more letters and corresponding colors as needed
    }
    return color_mapping.get(letter.upper(), 'blue')


total_files = 12005+671+1

final_stop = pd.DataFrame(columns=['Latitude', 'Longitude', 'Time', 'Home'])


final_stop_home = pd.DataFrame(columns=['Latitude', 'Longitude', 'Time', 'Home'])
final_stop_not_home = pd.DataFrame(columns=['Latitude', 'Longitude', 'Time', 'Home'])


final_stop_20 = pd.DataFrame(columns=['Latitude', 'Longitude'])
all_home_locations = pd.DataFrame(columns=['Latitude', 'Longitude'])

morning_stop_20_all = pd.DataFrame(columns=['Latitude', 'Longitude'])
afternoon_stop_20_all = pd.DataFrame(columns=['Latitude', 'Longitude'])



for root, dirs, files in tqdm(os.walk(source_folder), total=total_files, desc='Processing Files'):

    
    for file in files:

        if file == 'vehicle_day_min.csv':


            file_path = os.path.join(root, file)

            # Read the CSV file using pandas and append it to the csv_data list
            vehicle_day = pd.read_csv(file_path)

            vehicle_day['lat_lon'] = vehicle_day['Latitude'].astype(str) + ',' + vehicle_day['Longitude'].astype(str)
            


            # Identify blocks of True values in 'boolean_column'
            blocks_of_stopped = (vehicle_day['Stopped'] != vehicle_day['Stopped'].shift(1)).cumsum()

            block_lengths = vehicle_day.groupby(blocks_of_stopped)['Latitude'].count().reset_index()
            block_lengths.columns = ['Block', 'Length']

            true_blocks = vehicle_day[vehicle_day['Stopped']].groupby(blocks_of_stopped[vehicle_day['Stopped']])['lat_lon'].agg(lambda x: x.mode().iloc[0])

            true_blocks = true_blocks.to_frame(name='lat_lon')
            true_blocks['Block'] = true_blocks.index

            # Merge true_blocks with block_lengths based on the 'Block' column
            true_blocks = pd.merge(true_blocks, block_lengths, on='Block', how='left')

            # Reset the index of true_blocks
            true_blocks.reset_index(drop=True, inplace=True)

            true_blocks.drop('Block', axis=1, inplace=True)

            # Split the 'lat_lon' column into 'Latitude' and 'Longitude'
            true_blocks[['Latitude', 'Longitude']] = true_blocks['lat_lon'].str.split(',', expand=True)
            true_blocks.drop('lat_lon', axis=1, inplace=True)

            # Change the name of the 'Length' column to 'Time'
            true_blocks.rename(columns={'Length': 'Time'}, inplace=True)


            true_blocks['Latitude'] = true_blocks['Latitude'].astype(float)
            true_blocks['Longitude'] = true_blocks['Longitude'].astype(float)

            ### Find the home location
            vehicle_day['Time_of_Day'] = pd.to_datetime(vehicle_day['Time_of_Day'])

            home_charging_location = vehicle_day[(vehicle_day['Time_of_Day'].dt.hour >= 20) |
                                     (vehicle_day['Time_of_Day'].dt.hour <= 3)]
            
            most_common_combination = home_charging_location.groupby(['Latitude', 'Longitude']).size().idxmax()

            true_blocks['Home'] = true_blocks[['Latitude', 'Longitude']].apply(lambda x: is_point_at_home(x, most_common_combination), axis=1)

            """
            true_blocks

            Time        |   Latitude    |   Longitude   |   Home
            ----------------------------------------------------------
            duration    |   (float)     |   (float)     |   (boolean)
            (float)
            """


            ### Create the 20-min stop locations over the whole day
            blocks_20 = (vehicle_day['20_Min_Stop'] != vehicle_day['20_Min_Stop'].shift(1)).cumsum()
            true_blocks_20 = vehicle_day[vehicle_day['20_Min_Stop']].groupby(blocks_20[vehicle_day['20_Min_Stop']])['lat_lon'].agg(lambda x: x.mode().iloc[0]).reset_index(drop=True)
            new_true_blocks_20 = true_blocks_20.str.split(',', expand=True)
            new_true_blocks_20.columns = ['Latitude', 'Longitude']

            new_true_blocks_20['Latitude'] = new_true_blocks_20['Latitude'].astype(float)
            new_true_blocks_20['Longitude'] = new_true_blocks_20['Longitude'].astype(float)

            #final_stop_20 = final_stop_20.append(new_true_blocks_20, ignore_index=True)
            final_stop_20 = pd.concat([final_stop_20, new_true_blocks_20], ignore_index=True)



            ### split the waiting time according to when the vehicle is generally driving and when the vehicle is not operational
            # taxi is operational during the hours 03h00 and 12h00, so these stops are picking up passengers
            taxi_morning_split_operation = vehicle_day[(vehicle_day['Time_of_Day'].dt.hour >= 4) & (vehicle_day['Time_of_Day'].dt.hour < 12)]
            
            # taxi is operational during the hours 12h00 and 20h00, so these stops are picking up passengers
            taxi_afternoon_split_operation = vehicle_day[(vehicle_day['Time_of_Day'].dt.hour >= 12) & (vehicle_day['Time_of_Day'].dt.hour < 20)]

            morning_20 = (taxi_morning_split_operation['20_Min_Stop'] != taxi_morning_split_operation['20_Min_Stop'].shift(1)).cumsum()
            afternoon_20 = (taxi_afternoon_split_operation['20_Min_Stop'] != taxi_afternoon_split_operation['20_Min_Stop'].shift(1)).cumsum()

            true_blocks_20_morning = taxi_morning_split_operation[taxi_morning_split_operation['20_Min_Stop']].groupby(morning_20[taxi_morning_split_operation['20_Min_Stop']])['lat_lon'].agg(lambda x: x.mode().iloc[0]).reset_index(drop=True)
            true_blocks_20_afternoon = taxi_afternoon_split_operation[taxi_afternoon_split_operation['20_Min_Stop']].groupby(afternoon_20[taxi_afternoon_split_operation['20_Min_Stop']])['lat_lon'].agg(lambda x: x.mode().iloc[0]).reset_index(drop=True)
            
            if not true_blocks_20_morning.empty:
                new_true_blocks_20_morning = true_blocks_20_morning.str.split(',', expand=True)
                new_true_blocks_20_morning.columns = ['Latitude', 'Longitude']
                new_true_blocks_20_morning['Latitude'] = new_true_blocks_20_morning['Latitude'].astype(float)
                new_true_blocks_20_morning['Longitude'] = new_true_blocks_20_morning['Longitude'].astype(float)
                #morning_stop_20_all = morning_stop_20_all.append(new_true_blocks_20_morning, ignore_index=True)
                morning_stop_20_all = pd.concat([morning_stop_20_all, new_true_blocks_20_morning], ignore_index=True)


            
            if not true_blocks_20_afternoon.empty:
                new_true_blocks_20_afternoon = true_blocks_20_afternoon.str.split(',', expand=True)
                new_true_blocks_20_afternoon.columns = ['Latitude', 'Longitude']
                new_true_blocks_20_afternoon['Latitude'] = new_true_blocks_20_afternoon['Latitude'].astype(float)
                new_true_blocks_20_afternoon['Longitude'] = new_true_blocks_20_afternoon['Longitude'].astype(float)
                #afternoon_stop_20_all = afternoon_stop_20_all.append(new_true_blocks_20_afternoon, ignore_index=True)
                afternoon_stop_20_all = pd.concat([afternoon_stop_20_all, new_true_blocks_20_afternoon], ignore_index=True)



            ### Append home location cordinates
            #all_home_locations = all_home_locations.append({'Latitude': most_common_combination[0], 'Longitude': most_common_combination[1]}, ignore_index=True)
            all_home_locations = pd.concat([all_home_locations, pd.DataFrame([{
                'Latitude': most_common_combination[0],
                'Longitude': most_common_combination[1]
            }])], ignore_index=True)



            ### Append for a larger dataset
            #final_stop = final_stop.append(true_blocks, ignore_index=True)
            final_stop = pd.concat([final_stop, true_blocks], ignore_index=True)


            for index, row in true_blocks.iterrows():
                if row['Home']:
                    #final_stop_home = final_stop_home.append(row, ignore_index=True)
                    final_stop_home = pd.concat([final_stop_home, pd.DataFrame([row])], ignore_index=True)
                else:
                    #final_stop_not_home = final_stop_not_home.append(row, ignore_index=True)
                    final_stop_not_home = pd.concat([final_stop_not_home, pd.DataFrame([row])], ignore_index=True)



print("Processing completed.")
print("Saving Data")

final_stop.to_csv(os.path.join(source_folder, 'all_stop_locations.csv'), index=False)


### Plot points on map to visualise
# All stop points
latitudes = final_stop['Latitude']
longitudes = final_stop['Longitude']
time_legend = final_stop['Time']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes, time_legend))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, 'all_stop_locations.html'))

# 20 min stop points
latitudes = final_stop_20['Latitude']
longitudes = final_stop_20['Longitude']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes, time_legend))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, '20min_stop_locations.html'))


# Home stop points
latitudes = final_stop_home['Latitude']
longitudes = final_stop_home['Longitude']
time_legend = final_stop_home['Time']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes, time_legend))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, 'home_stop_locations.html'))

# Not home stop points
latitudes = final_stop_not_home['Latitude']
longitudes = final_stop_not_home['Longitude']
time_legend = final_stop_not_home['Time']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes, time_legend))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, 'waiting_stop_locations.html'))


### Morning and afternoon splits
# Morning and 20 minute stop locations
latitudes = morning_stop_20_all['Latitude']
longitudes = morning_stop_20_all['Longitude']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, 'morning_20_stop_all.html'))

# Afternoon and 20 minute stop locations
latitudes = afternoon_stop_20_all['Latitude']
longitudes = afternoon_stop_20_all['Longitude']

map_object = folium.Map(location=[latitudes.mean(), longitudes.mean()], zoom_start=10, min_zoom=2, max_zoom=20)
heat_data = list(zip(latitudes, longitudes))
HeatMap(heat_data, min_opacity=0.5, max_opacity=0.8, min_intensity=0, max_intensity=1).add_to(map_object)
color_map = LinearColormap(['blue', 'green', 'yellow', 'red'], vmin=0, vmax=1)
color_map.add_to(map_object)
map_object.save(os.path.join(source_folder, 'afternoon_20_stop_all.html'))


### Save stop locations for 20-min and home
final_stop_20.to_csv(os.path.join(source_folder, 'stop_locations_20.csv'), index=False)
all_home_locations.to_csv(os.path.join(source_folder, 'home_stop_locations.csv'), index=False)
