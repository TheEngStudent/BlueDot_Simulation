################################################## READ ME ##################################################
"""
    This programme some columns to the data to be used by sim_charge.py

    Currently, the data exists as the table structure below. However, this is not enough for sim_charge.py to
    run and so further columns would need to be added about when charging is availble and which area it is in.

    Time_of_Day | Energy_Consumption    | Latitude  | Longitude | Stop      | 20_Min_Stop   |  Distance     
    ------------------------------------------------------------------------------------------------------
    (string)    | (float)               | (float)   | (float)   | (boolean) | (boolean)     |   (float)
    [YYYY/MM/DD | [Wh/s]                | [degres]  | [degrees] |           |               |   [meters]
      HH:MM:SS]

    For this dataset, the following locations were used for charging locations:
        Stellenbosch Taxi Rank
        Somerset West Taxi Rank and surrounding areas
        Bellville Taxi Rank

    Time_of_Day | Energy_Consumption    | Latitude  | Longitude | Stop      | 20_Min_Stop   |  Distance     |   Area    |   Hub_Locations...    |   Available_Charging...   |   Home_Charging
    --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    (string)    | (float)               | (float)   | (float)   | (boolean) | (boolean)     |   (float)     |   (int)   |   (boolean)           |   (boolean)               |   (boolean)
    [YYYY/MM/DD | [Wh/s]                | [degres]  | [degrees] |           |               |   [meters]    |           |                       |                           |
      HH:MM:SS]

    The only nescessary columns for sim_charge.py
    is:
        Time_of_Day
        Energy_Consumption
        Available_Charging
        Home_Charging
    The other columns are merely there for ease of use and visualisations to ensure that the code is running smoothly.
    

    The HC_Location and Home_Charging is created in the second iteration of going through everything. This portion of code
    also re-samples the day to start from 04:00:00 to 03:59:59 of the next day. It is able to get the stop location for home
    charging by finding the most occuring location between 20:00:00 and 03:59:59. This is set as the stop oint for the vehicle
    and if the vehicle is within a 25m radius of this point, then it is available to charge at home.

    TO_NOTE -- This is setup for data that is for a month, would need to change for data that is more than a month. Also,
    this code is specific to the GoMetro and MixTelematics datasets and would need to be changed accordingly. Go through all
    the code first if used for other datasets

"""
import pandas as pd
import numpy as np
import os
import re
import ast
from shapely.geometry import Point, Polygon
from shapely.vectorized import contains
from haversine import haversine_vector
from tqdm import tqdm

# -------------------------
# Load cluster and area data
# -------------------------

source_folder = 'D:/Masters/Simulations/Simulation_5/Usable_Data/'
cluster_data = pd.read_csv('D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv')

area_boundaries = {
    "Stellenbosch": {"coords": [(-33.894752, 18.807879), (-33.894752, 18.90418), (-33.990013, 18.90418), (-33.990013, 18.807879)], "area_id": 1},
    "Northern Suburbs": {"coords": [(-33.806716, 18.763686), (-33.806716, 18.525246), (-33.976339, 18.525246), (-33.976339, 18.763686)], "area_id": 2},
    "Cape Flats": {"coords": [(-33.976339, 18.779894), (-33.976339, 18.525246), (-34.098171, 18.525246), (-34.098171, 18.779894)], "area_id": 3},
    "Somerset West": {"coords": [(-34.041012, 18.941041), (-34.041012, 18.779894), (-34.186874, 18.779894), (-34.186874, 18.941041)], "area_id": 4},
    "Paarl": {"coords": [(-33.606926, 18.893078), (-33.606926, 19.069456), (-33.794423, 19.069456), (-33.794423, 18.893078)], "area_id": 5},
    "Worcester": {"coords": [(-33.542808, 19.292688), (-33.542808, 19.642493), (-33.738081, 19.642493), (-33.738081, 19.292688)], "area_id": 6},
    "Cape Town": {"coords": [(-33.976339, 18.260032), (-33.976339, 18.525246), (-33.776698, 18.525246), (-33.776698, 18.260032)], "area_id": 7},
    "Southern Suburbs": {"coords": [(-34.279188, 18.260032), (-34.279188, 18.525246), (-33.976339, 18.525246), (-33.976339, 18.260032)], "area_id": 8}
}

# -------------------------
# Pre-process polygons
# -------------------------

def parse_vertices(vertices_str):
    try:
        return ast.literal_eval(vertices_str)
    except:
        return []

parsed_clusters = {}
for _, row in cluster_data.iterrows():
    cluster_id = row['cluster_id']
    vertices = parse_vertices(row['vertices'])
    if vertices:
        poly = Polygon([(lon, lat) for lat, lon in vertices])
        parsed_clusters[cluster_id] = poly

def assign_area_id(lat, lon):
    for area_info in area_boundaries.values():
        coords = area_info["coords"]
        lats, lons = zip(*coords)
        if min(lats) <= lat <= max(lats) and min(lons) <= lon <= max(lons):
            return area_info['area_id']
    return 0

# -------------------------
# Cluster points mapping
# -------------------------

cluster_points = dict(zip(cluster_data['cluster_id'], cluster_data['points_in_cluster']))
unique_cluster_ids = cluster_data['cluster_id'].unique()

# -------------------------
# Processing loop
# -------------------------

intra_city_vehicle_days = 0
inter_city_vehicle_days = 0
total_files = len([file for root, dirs, files in os.walk(source_folder) for file in files if file == 'vehicle_day_min.csv'])

for root, dirs, files in tqdm(os.walk(source_folder), total=total_files, desc='Processing Files'):
    for file in files:
        if file != 'vehicle_day_min.csv':
            continue

        match = re.search(r'Vehicle_(\d+)_\d+', os.path.basename(root))
        i_value = int(match.group(1)) if match else -1

        file_path = os.path.join(root, file)
        vehicle_day = pd.read_csv(file_path)
        vehicle_day['Time_of_Day'] = pd.to_datetime(vehicle_day['Time_of_Day'])

        # 1. Home charging location
        mask = (vehicle_day['Time_of_Day'].dt.hour >= 20) | (vehicle_day['Time_of_Day'].dt.hour <= 3)
        home_charging_location = vehicle_day[mask]
        most_common = home_charging_location.groupby(['Latitude', 'Longitude']).size().idxmax()

        # 2. Area assignment (vectorized)
        vehicle_day['Area_Location'] = np.vectorize(assign_area_id)(vehicle_day['Latitude'], vehicle_day['Longitude'])

        # 3. Area movement detection
        area_set = set(vehicle_day['Area_Location'].unique()) - {0}
        if len(area_set) == 1:
            inter_city_vehicle_days += 1
        else:
            intra_city_vehicle_days += 1

        # 4. Hub location detection (vectorized shapely)
        lats = vehicle_day['Latitude'].values
        lons = vehicle_day['Longitude'].values

        hub_location_columns = {
            f'Hub_Location_{cid}': contains(poly, lons, lats)
            for cid, poly in parsed_clusters.items()
        }
        vehicle_day = pd.concat([vehicle_day, pd.DataFrame(hub_location_columns)], axis=1)

        # 5. Resolve overlapping clusters
        hub_cols = [col for col in vehicle_day.columns if col.startswith('Hub_Location_')]
        for idx, row in vehicle_day.iterrows():
            clusters_true = [(int(col.split('_')[-1]), cluster_points.get(int(col.split('_')[-1]), 0))
                             for col in hub_cols if row[col]]
            if len(clusters_true) > 1:
                best = max(clusters_true, key=lambda x: x[1])[0]
                for col in hub_cols:
                    vehicle_day.at[idx, col] = (int(col.split('_')[-1]) == best)

        # 6. Available charging
        available_charging_df = pd.DataFrame({
            f'Available_Charging_{cid}': vehicle_day[f'Hub_Location_{cid}'] & vehicle_day['20_Min_Stop']
            for cid in unique_cluster_ids
        })
        vehicle_day = pd.concat([vehicle_day, available_charging_df], axis=1)


        # 7. Home charging
        distances = haversine_vector(
            [(most_common[0], most_common[1])] * len(vehicle_day),
            list(zip(vehicle_day['Latitude'], vehicle_day['Longitude'])),
            unit='m'
        )
        
        home_df = pd.DataFrame({
            'HC_Location': distances <= 150,
            'Home_Charging': (distances <= 150) & vehicle_day['20_Min_Stop']
        })
        vehicle_day = pd.concat([vehicle_day, home_df], axis=1)


        # 8. Save file
        vehicle_day.to_csv(os.path.join(root, 'vehicle_day_final.csv'), index=False)

# -------------------------
# Summary
# -------------------------

print('Processing complete.')
print(f'Intra-city vehicle-days: {intra_city_vehicle_days}')
print(f'Inter-city vehicle-days: {inter_city_vehicle_days}')
print(f'\nClusters processed: {len(unique_cluster_ids)}')
print(f'Cluster IDs: {sorted(unique_cluster_ids)}')
