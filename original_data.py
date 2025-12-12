import os
import pandas as pd

source_folder = 'D:/Masters/Simulations/Simulation_5/Usable_Data/'
destination_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/'
cluster_csv_path = 'D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv'

file_common = 'Vehicle_'
file_name_min = 'vehicle_day_final.csv'
save_common = 'Day_'
file_suffix = '.csv'

### Subfolders to save files in
original_folder = 'Original_Data/'
energy_consumption_folder = 'Original_EC/'
charging_comsumption_folder = 'Charging_EC/'
soc_folder = 'Daily_SOC/'
charging_flag_folder = 'Charging_Flag/'
grid_power_folder = 'Grid_Power/'
home_charging_folder = 'Home_Charging/'
distance_folder = 'Distance/'
area_location_folder = 'Area_Location/'
speed_folder = 'Speed/'
group_folder = 'Group_Data/'

file_name_ec = 'Energy_Consumption'
file_name_cf = 'Charging_Variable'
file_name_soc = 'SOC'
file_name_hc = 'Home_Charging'
file_name_dis = 'Distance'
file_name_area = 'Area_Location'
file_name_speed = 'Speed'
file_name_group = 'Group_Data'

save_name_ec = 'energy_consumption.csv'
save_name_soc = 'soc.csv'
save_name_cf = 'charging_variable.csv'
save_name_gp = 'grid_power.csv'
save_name_V_b = 'battery_voltage.csv'
save_name_I_b = 'battery_current.csv'
save_name_dis = 'distance.csv'
save_name_area = 'area_location.csv'

days = [str(num).zfill(2) for num in range(1, 32)]  # Days in the month
length_days = len(days)

group_csv_path = 'D:/Masters/Simulations/Simulation_5/Usable_Data/home_stop_locations_with_demographic.csv'

#######################################################################################################################
# Count the number of folders
def count_folders(directory):
    folder_count = 0
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.is_dir():
                folder_count += 1
    return folder_count

# Create folder if it does not exist
def create_folder(directory):
    # Create folder if not exist
    if not os.path.exists(directory):
        os.makedirs(directory)

# Load cluster data and create dynamic folder structure
def load_cluster_data(csv_path):
    try:
        cluster_df = pd.read_csv(csv_path)
        clusters = {}
        
        for _, row in cluster_df.iterrows():
            cluster_id = str(row['cluster_id'])
            label = row['label']
            
            # Create folder name and file name components
            folder_name = f'Available_Charging_Cluster_{cluster_id}/'
            file_name = f'Available_Charging_Cluster_{cluster_id}'
            save_name = f'available_charging_cluster_{cluster_id}.csv'
            charger_save_name = f'charger_association_cluster_{cluster_id}.csv'
            
            clusters[cluster_id] = {
                'label': label,
                'folder_name': folder_name,
                'file_name': file_name,
                'save_name': save_name,
                'charger_save_name': charger_save_name,
                'column_name': f'Available_Charging_{cluster_id}'  # Changed from Available_Charging_Cluster_{cluster_id}
            }
        
        return clusters
    except Exception as e:
        print(f"Error loading cluster data: {e}")
        return {}

# Load group location data
def load_group_data(csv_path):
    try:
        group_df = pd.read_csv(csv_path)
        return group_df
    except Exception as e:
        print(f"Error loading group data: {e}")
        return pd.DataFrame()
    
# Function to determine group based on latitude/longitude
def determine_group(lat, lon, group_df):
    """
    Determine group based on exact latitude/longitude match
    """
    if group_df.empty:
        return 'Unknown'
    
    # Find exact match
    match = group_df[(group_df['latitude'] == lat) & (group_df['longitude'] == lon)]
    
    if not match.empty:
        return match.iloc[0]['group_label']
    else:
        return 'Unknown'
    
# Function to determine group for time period 20:00-03:59
def get_group_for_vehicle(df, group_df):
    """
    Check last 400 lines of vehicle data against all group locations
    If any match is found, return that group_label for entire vehicle
    """
    if 'Latitude' not in df.columns or 'Longitude' not in df.columns:
        print("Warning: latitude/longitude columns not found in vehicle data")
        return 'Unknown'
    
    if group_df.empty:
        return 'Unknown'
    
    # Get last 400 lines of vehicle data
    last_400_lines = df.tail(400)
    
    # Check each row in last 400 lines against all group locations
    for _, vehicle_row in last_400_lines.iterrows():
        if pd.notna(vehicle_row['Latitude']) and pd.notna(vehicle_row['Longitude']):
            # Check this vehicle location against all group locations
            for _, group_row in group_df.iterrows():
                if (vehicle_row['Latitude'] == group_row['latitude'] and 
                    vehicle_row['Longitude'] == group_row['longitude']):
                    return group_row['group_label']
    
    # No match found
    return 'Unknown'

########################################################################################################################
################### Create nescessary original files that the simulation runs off of ###################################
########################################################################################################################

# Load cluster information
clusters = load_cluster_data(cluster_csv_path)
if not clusters:
    print("No cluster data found. Exiting...")
    exit()

# Load group location data
group_df = load_group_data(group_csv_path)
if group_df.empty:
    print("Warning: No group location data found.")

num_folders = count_folders(source_folder)

for k in range(0, length_days):  # Cycle through for each day

    data_list_ec = []  # create empty list to combine data at the end
    data_list_hc = []
    data_list_dis = []
    data_list_area = []
    data_list_speed = []
    data_list_group = [] 
    
    # Create dynamic data lists for each cluster
    cluster_data_lists = {}
    for cluster_id in clusters.keys():
        cluster_data_lists[cluster_id] = []

    name_list = []  # create empty list for valid vehicles

    for i in range(1, num_folders + 1):  # Check in each vehicle if there is a valid driving day

        # Create file path to read
        sub_path = source_folder + file_common + str(i) + '/'  # //Vehicle_i/

        sub_sub_path = sub_path + file_common + str(i) + '_' + days[k] + '/'  # //Vehicle_i_k/

        if os.path.exists(sub_sub_path):
            # Create path to read file
            full_path = sub_sub_path + file_name_min

            # File path exists, read the file
            df = pd.read_csv(full_path)
            
            data_list_ec.append(df['Energy_Consumption'])
            data_list_hc.append(df['Home_Charging'])
            data_list_dis.append(df['Distance'])
            data_list_area.append(df['Area_Location'])
            data_list_speed.append(df['Speed'])

            # Determine group for this vehicle based on location during 20:00-03:59
            vehicle_group = get_group_for_vehicle(df, group_df)
            # Create a series with the group label for all time periods
            group_series = pd.Series([vehicle_group] * len(df), name=f'Vehicle_{i}_Group')
            data_list_group.append(group_series)
            
            # Add data for each cluster
            for cluster_id in clusters.keys():
                column_name = clusters[cluster_id]['column_name']
                if column_name in df.columns:
                    cluster_data_lists[cluster_id].append(df[column_name])
                else:
                    print(f"Warning: Column '{column_name}' not found in file {full_path}")
                    # Create a dummy column with zeros if the column doesn't exist
                    cluster_data_lists[cluster_id].append(pd.Series([0] * len(df), name=column_name))
            
            name_list.append(str(i))
        else:
            # File path does not exist, skip
            print(f"File path '{sub_sub_path}' does not exist. Skipping...")

    if data_list_ec:
        ### For Energy_Consumption data
        combined_data_ec = pd.concat(data_list_ec, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_ec.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_ec + file_suffix
        save_folder = destination_folder + original_folder + energy_consumption_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_ec.to_csv(save_path, index=False)

        ### For Dynamic Available_Charging data based on clusters
        for cluster_id, cluster_info in clusters.items():
            if cluster_data_lists[cluster_id]:  # Check if there's data for this cluster
                combined_data_cluster = pd.concat(cluster_data_lists[cluster_id], axis=1)
                combined_data_cluster.columns = vehicle_columns
                # Save the combined DataFrame to a CSV file
                save_name = save_common + days[k] + '_' + cluster_info['file_name'] + file_suffix
                save_folder = destination_folder + original_folder + cluster_info['folder_name']
                save_path = save_folder + save_name
                create_folder(save_folder)
                combined_data_cluster.to_csv(save_path, index=False)

        ### For Home_Charging data
        combined_data_hc = pd.concat(data_list_hc, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_hc.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_hc + file_suffix
        save_folder = destination_folder + original_folder + home_charging_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_hc.to_csv(save_path, index=False)

        ### For Distance data
        combined_data_dis = pd.concat(data_list_dis, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_dis.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_dis + file_suffix
        save_folder = destination_folder + original_folder + distance_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_dis.to_csv(save_path, index=False)

        ### For starting off SOC data
        combined_data_soc = combined_data_ec.copy()
        combined_data_soc[:] = 100
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_soc + file_suffix
        save_folder = destination_folder + original_folder + soc_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_soc.to_csv(save_path, index=False)

        ### For starting off Charging_Variable data
        combined_data_cf = combined_data_ec.copy()
        combined_data_cf[:] = 0
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_cf + file_suffix
        save_folder = destination_folder + original_folder + charging_flag_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_cf.to_csv(save_path, index=False)

        ### For Area_Location data
        combined_data_area = pd.concat(data_list_area, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_area.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_area + file_suffix
        save_folder = destination_folder + original_folder + area_location_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_area.to_csv(save_path, index=False)

        ### For Speed data
        combined_data_speed = pd.concat(data_list_speed, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_speed.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_speed + file_suffix
        save_folder = destination_folder + original_folder + speed_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_speed.to_csv(save_path, index=False)

        ### For Group data
        combined_data_group = pd.concat(data_list_group, axis=1)
        vehicle_columns = [file_common + name for name in name_list]
        combined_data_group.columns = vehicle_columns
        # Save the combined DataFrame to a CSV file
        save_name = save_common + days[k] + '_' + file_name_group + file_suffix
        save_folder = destination_folder + original_folder + group_folder
        save_path = save_folder + save_name
        create_folder(save_folder)
        combined_data_group.to_csv(save_path, index=False)
        
    else:
        # Skip over when the list is empty
        print("Day does not exist. Skipping...")

print("Processing complete!")