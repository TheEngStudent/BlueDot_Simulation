################################ Read Me #######################################
"""
This program creates the results after sim_charge has completed its simulations.
It does it for the scenario where Home Charging is false and for the scenario
where Home Charging is true. It needs to be done seperately as the results are
completely different.
    False   - A histogram is plotted for the total number of iterations it took
            for the simulation to reach steady state. The number of iteratioons
            is placed on the x-axis and the count is placed on the y-axis. The 
            total is also printed out. The positive steady state is given above
            the x-axis and the results where the steady state was zero are given
            below the x-axis
            - The second plot distinguishes the distances that resulted in a 
            positive steady and a steady state that was zero
"""


import os
import glob
import pandas as pd
import matplotlib.pyplot as plt
import re
import matplotlib.dates as mdates
import numpy as np
import seaborn as sns
from scipy.stats import gaussian_kde
from tqdm import tqdm

#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/22kW_Charging/Taxi_Rank/'
#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/22kW_Charging/Taxi_and_Infra/'
#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/22kW_Charging/Taxi_and_Infra_and_Informal/'
#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/Home_Only/7.2kW_Charging/'
source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/0.274_Sensitivity/'
cluster_file_path='D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv'
group_data_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/Original_Data/Group_Data'
 
num_vehicles = 671
save_common = 'Day_'
days = [str(num).zfill(2) for num in range(0, 32)]  # Days in the month

plt.rcParams['figure.dpi'] = 600

cluster_labels_df = pd.read_csv(cluster_file_path)
cluster_labels = dict(zip(cluster_labels_df.iloc[:, 0], cluster_labels_df.iloc[:, 4]))  # Assuming first column is cluster ID, second is label


group_colors = {
    'A': '#fc0f03',  # Red
    'B': '#03f8fc',  # Cyan
    'C': '#32cd32',  # Lime Green
    'D': '#ff8c00',  # Dark Orange
    'E': '#9370db'   # Medium Purple
}

#################################################################################################################
################################## Distance and Steady State Reached ############################################
#################################################################################################################

sce_folders = glob.glob(os.path.join(source_folder, 'SCE*'))

### For each SCE folder that has HC = False
for sce_folder in sce_folders:

    ### Steady state vehicle-days
    # Overall
    positive_steady_state = 0
    positive_steady_state_oscilation = 0
    zero_steady_state_battery = 0
    zero_steady_state_chargers = 0

    # GoMetro Data
    positive_steady_state_gm = 0
    positive_steady_state_oscilation_gm = 0
    zero_steady_state_battery_gm = 0
    zero_steady_state_chargers_gm = 0

    # MixTelematics Data
    positive_steady_state_mt = 0
    positive_steady_state_oscilation_mt = 0
    zero_steady_state_battery_mt = 0
    zero_steady_state_chargers_mt = 0

    # Intra City
    positive_steady_state_intra = 0
    positive_steady_state_oscilation_intra = 0
    zero_steady_state_battery_intra = 0
    zero_steady_state_chargers_intra = 0

    # Inter City
    positive_steady_state_inter = 0
    positive_steady_state_oscilation_inter = 0
    zero_steady_state_battery_inter = 0
    zero_steady_state_chargers_inter = 0

    ### Steady state distances
    postive_distances = []
    postive_distances_oscilation = []
    zero_distances_battery = []
    zero_distances_chargers = []

    # Data
    gm_distances = []
    mt_distances = []

    inter_distances = []
    intra_distances = []

    trip_data = []

    group_distances = {'A': [], 'B': [], 'C': [], 'D': [], 'E': []}

    ### Totals
    total_vehicle_days = 0

    total_gm_vehicle_days = 0
    total_mt_vehicle_days = 0

    total_intra_vehicle_days = 0
    total_inter_vehicle_days = 0

    total_intra_gm_vehicle_days = 0
    total_inter_gm_vehicle_days = 0
    total_intra_mt_vehicle_days = 0
    total_inter_mt_vehicle_days = 0

    group_counters = {
        'A': {'positive': 0, 'positive_osc': 0, 'zero_battery': 0, 'zero_chargers': 0, 
            'intra_positive': 0, 'intra_positive_osc': 0, 'intra_zero_battery': 0, 'intra_zero_chargers': 0,
            'inter_positive': 0, 'inter_positive_osc': 0, 'inter_zero_battery': 0, 'inter_zero_chargers': 0,
            'total': 0, 'total_intra': 0, 'total_inter': 0},
        'B': {'positive': 0, 'positive_osc': 0, 'zero_battery': 0, 'zero_chargers': 0,
            'intra_positive': 0, 'intra_positive_osc': 0, 'intra_zero_battery': 0, 'intra_zero_chargers': 0,
            'inter_positive': 0, 'inter_positive_osc': 0, 'inter_zero_battery': 0, 'inter_zero_chargers': 0,
            'total': 0, 'total_intra': 0, 'total_inter': 0},
        'C': {'positive': 0, 'positive_osc': 0, 'zero_battery': 0, 'zero_chargers': 0,
            'intra_positive': 0, 'intra_positive_osc': 0, 'intra_zero_battery': 0, 'intra_zero_chargers': 0,
            'inter_positive': 0, 'inter_positive_osc': 0, 'inter_zero_battery': 0, 'inter_zero_chargers': 0,
            'total': 0, 'total_intra': 0, 'total_inter': 0},
        'D': {'positive': 0, 'positive_osc': 0, 'zero_battery': 0, 'zero_chargers': 0,
            'intra_positive': 0, 'intra_positive_osc': 0, 'intra_zero_battery': 0, 'intra_zero_chargers': 0,
            'inter_positive': 0, 'inter_positive_osc': 0, 'inter_zero_battery': 0, 'inter_zero_chargers': 0,
            'total': 0, 'total_intra': 0, 'total_inter': 0},
        'E': {'positive': 0, 'positive_osc': 0, 'zero_battery': 0, 'zero_chargers': 0,
            'intra_positive': 0, 'intra_positive_osc': 0, 'intra_zero_battery': 0, 'intra_zero_chargers': 0,
            'inter_positive': 0, 'inter_positive_osc': 0, 'inter_zero_battery': 0, 'inter_zero_chargers': 0,
            'total': 0, 'total_intra': 0, 'total_inter': 0}
    }

    ### Charger usage tracking
    charger_usage_data = {}  # Dictionary to store charger usage per day per cluster
    charger_utilization_data = {} # Dictionary to store charger utilisation per day per cluster
    all_cluster_ids = set()  # Keep track of all cluster IDs found

    day_subfolders = glob.glob(os.path.join(sce_folder, 'Day*'))
    sce_folder_name = os.path.basename(sce_folder)

    print(sce_folder_name)

    min_non_zero_values = []
    final_non_zero_values = []

    ### For each day folder in the SCE folder
    for day_folder in tqdm(day_subfolders, desc=f"Processing days in {sce_folder_name}", leave=False):

        day_folder_name = os.path.basename(day_folder)
        iteration_subfolders = sorted(glob.glob(os.path.join(day_folder, 'Iteration*')), key=lambda x: int(x.split('_')[-1]))

        vehicle_steady_state = {'Vehicle_' + str(i): False for i in range(1, num_vehicles + 1)}
        vehicle_zero_steady_state = {'Vehicle_' + str(i): False for i in range(1, num_vehicles + 1)}
        vehicle_iteration_steady_state = {'Vehicle_' + str(i): False for i in range(1, num_vehicles + 1)}
        
        ### For each iteration in the day folder
        for iteration_folder in iteration_subfolders:

            iteration_folder_name = os.path.basename(iteration_folder)
            iteration_number = int(iteration_folder_name.split('_')[-1])
            
            soc_file_path = os.path.join(iteration_folder, 'soc.csv')
            dis_file_path = os.path.join(iteration_folder, 'distance.csv')
            area_file_path = os.path.join(iteration_folder, 'area_location.csv')

            soc_dataframe = pd.read_csv(soc_file_path)
            dis_dataframe = pd.read_csv(dis_file_path)
            area_dataframe = pd.read_csv(area_file_path)


            ### Determine if steady state is reached
            if iteration_number == 1:
                steady_state_soc = pd.DataFrame(100, index = [1], columns=soc_dataframe.columns)
            if iteration_number == 2:
                columns_with_zero = soc_dataframe.columns[(soc_dataframe.iloc[0] == 0) & (soc_dataframe.iloc[-1] == 0)].tolist()

                for col in columns_with_zero:
                    vehicle_zero_steady_state[col] = True

            last_row = soc_dataframe.iloc[-1].to_frame().T
            steady_state_soc = pd.concat([steady_state_soc, last_row], ignore_index=True)

            last_iteration_folder = iteration_folder

        ### Gather information regarding the SOC behaviour of the vehicles
        if last_iteration_folder:
            soc_file_path_2 = os.path.join(last_iteration_folder, 'soc.csv')
            soc_dataframe_2 = pd.read_csv(soc_file_path_2)

            for column in soc_dataframe_2.columns:
                non_zero_values = soc_dataframe[column][soc_dataframe[column] != 0]

                # Check if there are non-zero values in the column
                if not non_zero_values.empty:
                    # Find minimum non-zero value and add it to min_non_zero_values list
                    min_non_zero_value = non_zero_values.min()
                    min_non_zero_values.append(min_non_zero_value)

                    # Find final non-zero value and add it to final_non_zero_values list
                    final_non_zero_value = non_zero_values.iloc[-1]  # Get the last non-zero value
                    final_non_zero_values.append(final_non_zero_value)

            
            # Find all charger cluster files in the final iteration
            charger_files = glob.glob(os.path.join(last_iteration_folder, 'Charger_Cluster_*_Data.csv'))
            
            day_charger_usage = {}
            day_utilization = {}
            
            for charger_file in charger_files:
                # Extract cluster ID from filename
                match = re.search(r'Charger_Cluster_(\d+)_Data\.csv', os.path.basename(charger_file))
                if match:
                    cluster_id = int(match.group(1))
                    all_cluster_ids.add(cluster_id)
                    
                    # Read the charger data
                    charger_df = pd.read_csv(charger_file)
                    
                    # Find columns that start with 'Charger_'
                    charger_columns = [col for col in charger_df.columns if col.startswith('Charger_')]
                    
                    # For each row, count how many chargers are not empty (not 0 or 'Empty')
                    max_chargers_used = 0
                    for _, row in charger_df.iterrows():
                        chargers_used = 0
                        for col in charger_columns:
                            if pd.notna(row[col]) and row[col] != 0 and row[col] != 'Empty':
                                chargers_used += 1
                        max_chargers_used = max(max_chargers_used, chargers_used)
                    
                    day_charger_usage[cluster_id] = max_chargers_used

                    ### Charger utilisation
                    # Calculate occupied charger-minutes
                    total_minutes = len(charger_df)
                    occupied_charger_minutes = 0

                    for col in charger_columns:
                    # Count rows where charger has a vehicle
                        occupied_minutes = charger_df[col].apply(
                            lambda x: pd.notna(x) and x != '' and 'Vehicle_' in str(x)
                        ).sum()
                        occupied_charger_minutes += occupied_minutes
                    
                    # Calculate utilization percentage
                    if max_chargers_used > 0:
                        total_possible_charger_minutes = total_minutes * max_chargers_used
                        utilization_percentage = (occupied_charger_minutes / total_possible_charger_minutes) * 100
                    else:
                        utilization_percentage = 0
                    
                    day_utilization[cluster_id] = utilization_percentage
            
            # Store the day's charger usage
            charger_usage_data[day_folder_name] = day_charger_usage

            charger_utilization_data[day_folder_name] = day_utilization



        # Only evaluating on the last iteration because that is when everything reached steady state
        total_length = len(steady_state_soc)

        max_mask = iteration_number // 2

        # Load group data for this day
        day_number = day_folder_name.split('_')[1]  # Extract day number from folder name
        group_file_path = os.path.join(group_data_folder, f'Day_{day_number}_Group_Data.csv')
        group_data = {}

        if os.path.exists(group_file_path):
            group_df = pd.read_csv(group_file_path)
            if not group_df.empty:
                # Get the first row which contains the group assignments
                first_row = group_df.iloc[0]
                for vehicle_col in first_row.index:
                    if vehicle_col.startswith('Vehicle_'):
                        group_value = first_row[vehicle_col]
                        # Handle empty values as group E
                        if pd.isna(group_value) or group_value == '' or str(group_value).strip() == '':
                            group_data[vehicle_col] = 'E'
                        else:
                            group_data[vehicle_col] = str(group_value).strip()

        if max_mask != 0:

            # check for each size of the mask. The max mask size can only be half of the total number of rows
            for k in range(0, max_mask + 1):

                if k != 0:

                    begin_start_row = total_length - k
                    begin_end_row = total_length - 1

                    end_start_row = total_length - 2*k 
                    end_end_row = total_length - k - 1

                    # cycle through each vehicle and check
                    for vehicle_name in steady_state_soc.columns:

                        vehicle_number = int(vehicle_name.split("_")[1])
                        vehicle_group = group_data.get(vehicle_name, 'E')

                        if vehicle_steady_state[vehicle_name] == False:

                            first_values = np.array(steady_state_soc.loc[begin_start_row:begin_end_row, vehicle_name].to_list())

                            end_values = np.array(steady_state_soc.loc[end_start_row:end_end_row, vehicle_name].to_list())

                            differences = np.abs(first_values - end_values)

                            if np.all(differences <= 1):
                                vehicle_steady_state[vehicle_name] = True
                                distance_sum = dis_dataframe[vehicle_name].sum() / 1000

                                area_set = set(area_dataframe[vehicle_name].unique()) - {0}
                                is_intra = len(area_set) == 1
                                
                                #unique_values = area_dataframe[vehicle_name].unique()
                                #values_other_than_1_and_0 = any(value for value in unique_values if value not in [0, 1])


                                if all(val == 0 for val in first_values) and all(val == 0 for val in end_values):
                                    ### Add steady state success to output
                                    if vehicle_zero_steady_state[vehicle_name] == True:
                                        zero_distances_battery.append(distance_sum)
                                        zero_steady_state_battery = zero_steady_state_battery + 1
                                        zero_distances_chargers.append(distance_sum)
                                        zero_steady_state_chargers = zero_steady_state_chargers + 1

                                        # Group counters
                                        group_counters[vehicle_group]['zero_battery'] += 1
                                        group_counters[vehicle_group]['zero_chargers'] += 1


                                        # Inter/Intra City
                                        if len(area_set) == 1:
                                            zero_steady_state_battery_intra = zero_steady_state_battery_intra + 1
                                            zero_steady_state_chargers_intra = zero_steady_state_chargers_intra + 1

                                            group_counters[vehicle_group]['intra_zero_battery'] += 1
                                            group_counters[vehicle_group]['intra_zero_chargers'] += 1
                                        else:
                                            zero_steady_state_battery_inter = zero_steady_state_battery_inter + 1
                                            zero_steady_state_chargers_inter = zero_steady_state_chargers_inter + 1

                                            group_counters[vehicle_group]['inter_zero_battery'] += 1
                                            group_counters[vehicle_group]['inter_zero_chargers'] += 1


                                    else:
                                        zero_distances_chargers.append(distance_sum)
                                        zero_steady_state_chargers = zero_steady_state_chargers + 1

                                        group_counters[vehicle_group]['zero_chargers'] += 1

                                        # Inter/Intra City
                                        if len(area_set) == 1:
                                            zero_steady_state_chargers_intra = zero_steady_state_chargers_intra + 1
                                            group_counters[vehicle_group]['intra_zero_chargers'] += 1
                                        else:
                                            zero_steady_state_chargers_inter = zero_steady_state_chargers_inter + 1
                                            group_counters[vehicle_group]['inter_zero_chargers'] += 1


                                ### If positive steady state has been reached        
                                else:
                                    # See which number steady state was reached
                                    if k <= 1:
                                        postive_distances.append(distance_sum)
                                        positive_steady_state = positive_steady_state + 1

                                        group_counters[vehicle_group]['positive'] += 1

                                        # Inter/Intra City
                                        if len(area_set) == 1:
                                            positive_steady_state_intra = positive_steady_state_intra + 1
                                            group_counters[vehicle_group]['intra_positive'] += 1
                                        else:
                                            positive_steady_state_inter = positive_steady_state_inter + 1
                                            group_counters[vehicle_group]['inter_positive'] += 1

                                    else:
                                        postive_distances_oscilation.append(distance_sum)
                                        positive_steady_state_oscilation = positive_steady_state_oscilation + 1

                                        group_counters[vehicle_group]['positive_osc'] += 1

                                        # Inter/Intra City
                                        if len(area_set) == 1:
                                            positive_steady_state_oscilation_intra = positive_steady_state_oscilation_intra + 1
                                            group_counters[vehicle_group]['intra_positive_osc'] += 1
                                        else:
                                            positive_steady_state_oscilation_inter = positive_steady_state_oscilation_inter + 1
                                            group_counters[vehicle_group]['inter_positive_osc'] += 1

                                        

            vehicle_steady_state = {'Vehicle_' + str(i): False for i in range(1, num_vehicles + 1)}

        ### Get totals
        for vehicle_name in soc_dataframe.columns:
            vehicle_number = int(vehicle_name.split("_")[1])
            vehicle_group = group_data.get(vehicle_name, 'E')

            #unique_values = area_dataframe[vehicle_name].unique()
            #values_other_than_1_and_0 = any(value for value in unique_values if value not in [0, 1])

            area_set = set(area_dataframe[vehicle_name].unique()) - {0}

            distance_sum = dis_dataframe[vehicle_name].sum() / 1000

            group_counters[vehicle_group]['total'] += 1

            if 'group_distances' not in locals():
                group_distances = {'A': [], 'B': [], 'C': [], 'D': [], 'E': []}

            group_distances[vehicle_group].append(distance_sum)

            ### Add for data totals
            if vehicle_number < 18:
                total_gm_vehicle_days = total_gm_vehicle_days + 1
                gm_distances.append(distance_sum)
                group = "A"
            else:
                total_mt_vehicle_days = total_mt_vehicle_days + 1
                mt_distances.append(distance_sum)
                group = "B"

            ### Add for city data and combination
            if len(area_set) == 1:
                total_intra_vehicle_days = total_intra_vehicle_days + 1
                intra_distances.append(distance_sum)
                trip_type = "Intra"

                group_counters[vehicle_group]['total_intra'] += 1

                if vehicle_number < 18:
                    total_intra_gm_vehicle_days = total_intra_gm_vehicle_days + 1
                else:
                    total_intra_mt_vehicle_days = total_intra_mt_vehicle_days + 1

            else:
                total_inter_vehicle_days = total_inter_vehicle_days + 1
                inter_distances.append(distance_sum)
                trip_type = "Inter"

                group_counters[vehicle_group]['total_inter'] += 1

                if vehicle_number < 18:
                    total_inter_gm_vehicle_days = total_inter_gm_vehicle_days + 1
                else:
                    total_inter_mt_vehicle_days = total_inter_mt_vehicle_days + 1

            trip_data.append({
                "distance": distance_sum,
                "group": group,
                "trip_type": trip_type
            })

        total_vehicle_days = total_vehicle_days + len(soc_dataframe.columns)

    ### Process and save charger usage data
    if charger_usage_data:
        # Create DataFrame for charger usage
        sorted_cluster_ids = sorted(all_cluster_ids)
        
        # Create base structure
        charger_usage_df = pd.DataFrame()
        charger_usage_df['Cluster_ID'] = sorted_cluster_ids
        charger_usage_df['Cluster_Label'] = [cluster_labels.get(cluster_id, f'Cluster_{cluster_id}') for cluster_id in sorted_cluster_ids]
        
        # Add columns for each day
        sorted_days = sorted(charger_usage_data.keys())
        for day in sorted_days:
            day_usage = []
            for cluster_id in sorted_cluster_ids:
                usage = charger_usage_data[day].get(cluster_id, 0)
                day_usage.append(usage)
            charger_usage_df[day] = day_usage
        
        # Save charger usage CSV
        charger_csv_path = os.path.join(sce_folder, 'charger_usage_per_day.csv')
        charger_usage_df.to_csv(charger_csv_path, index=False)

        ### normalisation of chargers
        normalized_usage_df = pd.DataFrame()
        normalized_usage_df['Cluster_ID'] = sorted_cluster_ids
        normalized_usage_df['Cluster_Label'] = [cluster_labels.get(cluster_id, f'Cluster_{cluster_id}') for cluster_id in sorted_cluster_ids]
        
        # Add normalized columns for each day
        sorted_days = sorted(charger_usage_data.keys())
        for day in sorted_days:
            day_normalized = []
            for cluster_id in sorted_cluster_ids:
                usage = charger_usage_data[day].get(cluster_id, 0)
                # Find maximum usage for this cluster across all days
                max_usage_for_cluster = 0
                for d in sorted_days:
                    cluster_usage = charger_usage_data[d].get(cluster_id, 0)
                    max_usage_for_cluster = max(max_usage_for_cluster, cluster_usage)
                
                # Normalize (avoid division by zero)
                if max_usage_for_cluster > 0:
                    normalized_value = usage / max_usage_for_cluster
                else:
                    normalized_value = 0
                
                day_normalized.append(normalized_value)
            normalized_usage_df[day] = day_normalized
        
        # Save normalized charger usage CSV
        normalized_csv_path = os.path.join(sce_folder, 'charger_usage_normalized_per_day.csv')
        normalized_usage_df.to_csv(normalized_csv_path, index=False)
        
        # Calculate and print summary statistics
        print('\n') 
        print('---------------- Charger Usage Analysis --------------------')
        
        # Calculate max and average for each cluster
        day_columns = [col for col in charger_usage_df.columns if col.startswith('Day_')]
        
        for _, row in charger_usage_df.iterrows():
            cluster_id = row['Cluster_ID']
            cluster_label = row['Cluster_Label']
            daily_usage = row[day_columns].values
            
            max_usage = np.max(daily_usage)
            avg_usage = np.mean(daily_usage)
            
            print(f"Cluster {cluster_id} ({cluster_label}): Max = {max_usage}, Average = {avg_usage:.2f}")

    # Create and save charger utilization DataFrame (add this after the charger usage CSV save)
    if charger_utilization_data:
        # Create DataFrame for charger utilization
        utilization_df = pd.DataFrame()
        utilization_df['Cluster_ID'] = sorted_cluster_ids
        utilization_df['Cluster_Label'] = [cluster_labels.get(cluster_id, f'Cluster_{cluster_id}') for cluster_id in sorted_cluster_ids]
        
        # Add columns for each day
        sorted_days = sorted(charger_utilization_data.keys())
        for day in sorted_days:
            day_utilization = []
            for cluster_id in sorted_cluster_ids:
                utilization = charger_utilization_data[day].get(cluster_id, 0.0)
                day_utilization.append(utilization)
            utilization_df[day] = day_utilization
        
        # Save charger utilization CSV
        utilization_csv_path = os.path.join(sce_folder, 'charger_utilization_per_day.csv')
        utilization_df.to_csv(utilization_csv_path, index=False)

        print('\n') 
        print('---------------- Charger Utilization Analysis --------------------')

        # Calculate max and average for each cluster (utilization)
        if 'utilization_df' in locals():
            day_columns_util = [col for col in utilization_df.columns if col.startswith('Day_')]
            
            for _, row in utilization_df.iterrows():
                cluster_id = row['Cluster_ID']
                cluster_label = row['Cluster_Label']
                daily_utilization = row[day_columns_util].values
                
                max_utilization = np.max(daily_utilization)
                avg_utilization = np.mean(daily_utilization)
                
                print(f"Cluster {cluster_id} ({cluster_label}): Max Utilization = {max_utilization:.2f}%, Average Utilization = {avg_utilization:.2f}%")
            

    
    ################################### Vehicle-day success rate ###########################################
    print('\n') 
    print('---------------- Overall Totals --------------------')
    print(f"Total vehicle-days: {total_vehicle_days}")

    print(f"Total Positive Steady State: {positive_steady_state}")
    print(f"Total Zero Steady State - Initial: {zero_steady_state_battery}")
    print(f"Total Zero Steady State - Unsuccessful: {zero_steady_state_chargers}") 
    print('\n') 

    print('---------------- Data Specific Totals --------------------')

    print(f"Total Intra-city vehicle-days: {total_intra_vehicle_days}")
    print(f"Total Inter-city vehicle-days: {total_inter_vehicle_days}")
    print('\n') 


    print('---------------- Group-Specific Totals --------------------')
    for group in ['A', 'B', 'C', 'D', 'E']:
        print(f"Group {group}:")
        print(f"  Total vehicle-days: {group_counters[group]['total']}")

        print(f"  Viable: {group_counters[group]['positive']}")
        print(f"  Unviable (Initial): {group_counters[group]['zero_battery']}")
        print(f"  Unviable (Total): {group_counters[group]['zero_chargers']}")

        print(f"  Intra-city total: {group_counters[group]['total_intra']}")
        print(f"  Inter-city total: {group_counters[group]['total_inter']}")
        print('\n')

    print('---------------- Intra-city Totals --------------------')
    print(f"Total Intra vehicle-days: {total_intra_vehicle_days}")

    print(f"Total Intra Viable: {positive_steady_state_intra}")
    print(f"Total Intra Unviable - Initial: {zero_steady_state_battery_intra}")
    print(f"Total Intra Unviable - Total: {zero_steady_state_chargers_intra}") 
    print('\n')  

    print('---------------- Inter-city Totals --------------------')
    print(f"Total Inter vehicle-days: {total_inter_vehicle_days}")

    print(f"Total Inter Viable: {positive_steady_state_inter}")
    print(f"Total Inter Unviable - Initial: {zero_steady_state_battery_inter}")
    print(f"Total Inter Unviable - Total: {zero_steady_state_chargers_inter}") 
    print('\n')   

    print("Saving Graphs")

    #### Save trip_data
    trip_data_df = pd.DataFrame(trip_data)
    save_path = sce_folder + '/trip_data.csv'
    trip_data_df.to_csv(save_path, index=False)

    #################################### Distance distribution ##############################################
    # Calculate the range of the data for the non-empty sequences
    data_range_1 = max(postive_distances) - min(postive_distances) if postive_distances else 0
    data_range_2 = max(zero_distances_battery) - min(zero_distances_battery) if zero_distances_battery else 0
    data_range_3 = max(zero_distances_chargers) - min(zero_distances_chargers) if zero_distances_chargers else 0
    data_range_4 = max(postive_distances_oscilation) - min(postive_distances_oscilation) if postive_distances_oscilation else 0

    desired_bin_width = 5  # Adjust as needed

    # Calculate the number of bins based on the desired bin width
    num_bins_1 = max(1, int(np.ceil(data_range_1 / desired_bin_width)))
    num_bins_2 = max(1, int(np.ceil(data_range_2 / desired_bin_width)))
    num_bins_3 = max(1, int(np.ceil(data_range_3 / desired_bin_width)))
    num_bins_4 = max(1, int(np.ceil(data_range_4 / desired_bin_width)))


    ### Plot the distance distribution for zero and positive steady state
    plt.figure()
    # Create a histogram for the list above x-axis
    plt.hist(postive_distances, bins=num_bins_1, color='#FFA500', alpha=0.7, label='Viable')
    #plt.hist(postive_distances_oscilation, bins=num_bins_4, color='#FFE6B9', alpha=0.7, label='Positive Steady State - Oscilation')

    # Create a histogram for the list below x-axis
    #plt.hist(zero_distances_battery, bins=num_bins_2, color='#2D71E6', alpha=0.7, label='0% Steady State - Battery')
    plt.hist(zero_distances_chargers, bins=num_bins_3, color='#ADD8E6', alpha=0.7, label='Unviable')

    
    #plt.ylim(0, 18) 
    plt.ylim(0, 550)

    #plt.title("Distance Distribution for Steady State")
    plt.xlabel("Distance per Vehicle-day [km]", fontsize=16)
    plt.ylabel("Frequency", fontsize=16)
    plt.legend(fontsize=16)

    plt.tight_layout()

    save_path = sce_folder + '/Distance_Histogram.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()

    # Save distances to CSV
    # Save positive distances
    positive_df = pd.DataFrame({"Positive_Distances": postive_distances})
    positive_df.to_csv(os.path.join(sce_folder, "viable_distances.csv"), index=False)

    # Save zero distances
    zero_df = pd.DataFrame({"Zero_Distances": zero_distances_chargers})
    zero_df.to_csv(os.path.join(sce_folder, "unviable_distances.csv"), index=False)

    ##### For Group specific data
    # Calculate ranges and bins for all groups
    group_ranges = {}
    group_bins = {}
    desired_bin_width = 5

    for group in ['A', 'B', 'C', 'D', 'E']:
        if group_distances[group]:
            data_range = max(group_distances[group]) - min(group_distances[group])
            group_ranges[group] = data_range
            group_bins[group] = max(1, int(np.ceil(data_range / desired_bin_width)))
        else:
            group_ranges[group] = 0
            group_bins[group] = 1

    ### Plot the distance distribution for all groups
    plt.figure()

    # Create histograms for each group that has data
    for group in ['A', 'B', 'C', 'D', 'E']:
        if group_distances[group]:  # Only plot if group has data
            plt.hist(group_distances[group], 
                    bins=group_bins[group], 
                    color=group_colors[group], 
                    alpha=0.7, 
                    label=f'Group {group}')

    plt.ylim(0, 550)

    plt.xlabel("Distance per Vehicle-day [km]", fontsize=16)
    plt.ylabel("Frequency", fontsize=16)
    plt.legend(fontsize=16)
    plt.tight_layout()

    save_path = sce_folder + '/Distance_Histogram_Groups.png'
    plt.savefig(save_path)
    save_path = sce_folder + '/Distance_Histogram_Groups.svg'
    plt.savefig(save_path, format='svg')
    save_path = sce_folder + '/Distance_Histogram_Groups.pdf'
    plt.savefig(save_path, format='pdf')

    plt.close()


    ##### Data specific information
    # Calculate the range of the data for the non-empty sequences
    data_range_1 = max(gm_distances) - min(gm_distances) if gm_distances else 0
    data_range_2 = max(mt_distances) - min(mt_distances) if mt_distances else 0

    desired_bin_width = 5  # Adjust as needed

    # Calculate the number of bins based on the desired bin width
    num_bins_1 = max(1, int(np.ceil(data_range_1 / desired_bin_width)))
    num_bins_2 = max(1, int(np.ceil(data_range_2 / desired_bin_width)))


    ### Plot the distance distribution for zero and positive steady state
    plt.figure()
    # Create a histogram for the list above x-axis
    plt.hist(gm_distances, bins=num_bins_1, color='#fc0f03', alpha=0.7, label='Group A')
    plt.hist(mt_distances, bins=num_bins_2, color='#03f8fc', alpha=0.7, label='Group B')

    plt.ylim(0, 550)

    #plt.title("Distance Distribution for Steady State")
    plt.xlabel("Distance per Vehicle-day [km]", fontsize=16)
    plt.ylabel("Frequency", fontsize=16)
    plt.legend(fontsize=16)

    plt.tight_layout()

    save_path = sce_folder + '/Distance_Histogram_Data.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram_Data.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram_Data.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()


    ##### Data specific information
    # Calculate the range of the data for the non-empty sequences
    data_range_1 = max(intra_distances) - min(intra_distances) if intra_distances else 0
    data_range_2 = max(inter_distances) - min(inter_distances) if inter_distances else 0

    desired_bin_width = 5  # Adjust as needed

    # Calculate the number of bins based on the desired bin width
    num_bins_1 = max(1, int(np.ceil(data_range_1 / desired_bin_width)))
    num_bins_2 = max(1, int(np.ceil(data_range_2 / desired_bin_width)))


    ### Plot the distance distribution for zero and positive steady state
    plt.figure(figsize=(8, 6))
    # Create a histogram for the list above x-axis
    plt.hist(intra_distances, bins=num_bins_1, color='#02e31c', alpha=0.7, label='Intra-city')
    plt.hist(inter_distances, bins=num_bins_2, color='#627cfc', alpha=0.7, label='Inter-city')

    plt.ylim(0, 550)

    #plt.title("Distance Distribution for Steady State")
    plt.xlabel("Distance per Vehicle-day [km]", fontsize=24)
    plt.ylabel("Frequency", fontsize=24)
    plt.legend(fontsize=24)

    plt.tight_layout()

    save_path = sce_folder + '/Distance_Histogram_City.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram_City.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Histogram_City.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()

    ### Plot distance bars

    match = re.search(r'CH(\d+)', sce_folder_name)
    extracted_part = match.group(1)

    last_word = sce_folder_name.split("_")[-1]

    plt.figure()

    # Create a histogram for the list above x-axis
    plt.figure(figsize=(8, 2))

    # Create a histogram for the list below x-axis
    #plt.vlines(x=zero_distances_battery, ymin=0, ymax=1, colors='#2D71E6', label='Unsuccessful Initial')
    plt.vlines(x=zero_distances_chargers, ymin=0, ymax=1, colors='#ADD8E6', label='Unviable')
    plt.vlines(x=postive_distances, ymin=0, ymax=1, colors='#FFA500', label='Viable')

    #if  zero_distances_battery:
    #    plt.fill_betweenx(y=[0, 1], x1=min(zero_distances_battery), x2=max(zero_distances_battery), color='#2D71E6', alpha=0.3)
    #if  zero_distances_chargers:
    #    plt.fill_betweenx(y=[0, 1], x1=min(zero_distances_chargers), x2=max(zero_distances_chargers), color='#ADD8E6', alpha=0.3)
    #if  postive_distances:
    #    plt.fill_betweenx(y=[0, 1], x1=min(postive_distances), x2=max(postive_distances), color='#FFA500', alpha=0.3)

    plt.yticks([])

    plt.ylabel(f"CH{extracted_part} {last_word}", fontsize=54, color='white')

    plt.xlabel("Distance per Vehicle-day [km]", fontsize=20)

    #plt.legend(fontsize=16, loc='upper center', bbox_to_anchor=(0.5, 1.5), ncol = 2)

    plt.tight_layout()
    
    
    save_path = sce_folder + '/Distance_Bar.png'
    plt.savefig(save_path, bbox_inches='tight', pad_inches=0.1)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Bar.svg'
    plt.savefig(save_path, format = 'svg', bbox_inches='tight', pad_inches=0.1)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/Distance_Bar.pdf'
    plt.savefig(save_path, format = 'pdf', bbox_inches='tight', pad_inches=0.1)

    plt.close()


    ##################################### SOC distribution ########################################

    combined_data = np.vstack([min_non_zero_values, final_non_zero_values])
    kde = gaussian_kde(combined_data, bw_method=2)

    x_range = np.linspace(0, 100, 1000)
    y_range = np.linspace(0, 100, 1000)

    x_grid, y_grid = np.meshgrid(x_range, y_range)
    points = np.vstack([x_grid.ravel(), y_grid.ravel()])

    probabilities = kde(points)

    # Reshape the probabilities to match the grid shape
    probabilities_grid = probabilities.reshape(x_grid.shape)

    # Plot the heatmap
    plt.imshow(probabilities_grid, cmap='YlGnBu', origin='lower', extent=[0, 100, 0, 100])
    plt.colorbar()

    plt.scatter(min_non_zero_values, final_non_zero_values, color='black', label='Vehicle-days', s=5)

    # Add labels and title
    plt.xlabel('Minimum SOC')
    plt.ylabel('Final SOC')
    plt.title('Available Battery Energy')
    plt.tight_layout()

    save_path = sce_folder + '/SOC_Distribution.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/SOC_Distribution.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = sce_folder + '/SOC_Distribution.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()

    ##################################### Charger Usage vs Utilization ########################################

    if 'normalized_usage_df' in locals() and 'utilization_df' in locals():
        # Collect normalized usage and utilization data points
        normalized_usage_points = []
        utilization_points = []
        
        # Get day columns
        day_columns = [col for col in normalized_usage_df.columns if col.startswith('Day_')]
        
        for day_col in day_columns:
            for idx, row in normalized_usage_df.iterrows():
                normalized_usage = row[day_col]
                utilization_fraction = utilization_df.iloc[idx][day_col] / 100  # Convert percentage to fraction
                
                # Only include points where charger usage is not zero
                if normalized_usage > 0:
                    normalized_usage_points.append(normalized_usage)
                    utilization_points.append(utilization_fraction)
        
        if normalized_usage_points and utilization_points:
            # Create KDE for heatmap
            combined_data = np.vstack([normalized_usage_points, utilization_points])
            kde = gaussian_kde(combined_data, bw_method=0.2)

            x_range = np.linspace(0, 1, 1000)
            y_range = np.linspace(0, 1, 1000)

            x_grid, y_grid = np.meshgrid(x_range, y_range)
            points = np.vstack([x_grid.ravel(), y_grid.ravel()])

            probabilities = kde(points)

            # Reshape the probabilities to match the grid shape
            probabilities_grid = probabilities.reshape(x_grid.shape)

            # Plot the heatmap
            plt.figure()
            plt.imshow(probabilities_grid, cmap='YlGnBu', origin='lower', extent=[0, 1, 0, 1])
            plt.colorbar()

            plt.scatter(normalized_usage_points, utilization_points, color='black', label='Cluster-days', s=5)

            # Add labels and title
            plt.xlabel('Normalized Charger Usage')
            plt.ylabel('Charger Utilization')
            plt.title('Charger Usage vs Utilization')
            plt.tight_layout()

            save_path = sce_folder + '/Charger_Usage_Utilization.png'
            plt.savefig(save_path)
            # Save the plot to a specific location as a svg
            save_path = sce_folder + '/Charger_Usage_Utilization.svg'
            plt.savefig(save_path, format = 'svg')
            # Save the plot to a specific location as a svg
            save_path = sce_folder + '/Charger_Usage_Utilization.pdf'
            plt.savefig(save_path, format = 'pdf')

            plt.close()

