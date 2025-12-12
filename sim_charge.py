################################################## READ ME ##################################################
"""
    This programme simulates the vehicle driving and charging with limited number of chargers and different battery
    sizes and charging rates. Furthermore, charging takes place at the specified location, in this case the
    Stellenbosch Taxi Rank. The option is also there to include home charging into the simulation. The results are
    then categorised as Percentage_Day_Completion (how many vehicles completed there trip in that day) and 
    Vehicle_Completion (of the trips the vehicle needs to take, how many has it succesfully completed)

    When the program rearranges the data, it reads it from the individual folders of the vehicle per day,
    and combines the vehicles active on a specific day to the structure as follows:

    Day_k

    Vehicle_1   |   Vehicle_2   |   Vehicle_5   |   --------    |   Vehicle_n
    ----------------------------------------------------------------------------
    [ec/soc/    |   [ec/soc/    |   [ec/soc/    |   --------    |   [ec/soc/  
    cf/ac/dis]  |   cf/ac/dis]  |   cf/ac/dis]  |   --------    |   cf/ac/dis]

    Where:
        ec == energy consumed
        soc == state of charge
        cf == charging flag
        ac == available charging

    Each of these for variables have their own save files which the simulation then reads from. The simulation
    takes one row at a time and does the logic based on the values within the rows. It is important to note that
    the data is given as secondly data. Furthermore, other important values required for the vehicle are also
    created as dataframes for that day.

    The charging is classified as CP/CV (Constant Power followed by Constant Voltage). As a result, the battery 
    voltages and currents for each vehicle are thus also modelled and saved as graphs and files. 

    TO_NOTE this programme has been written with a month of data only, and so should be changed if more data is
    given.
     
"""

########## This only works because data is for a month, would need to be updated for multiple months ###########
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime
import os
import pandas as pd
import sys
import time
import math
import numpy as np
import re
import seaborn as sns
import concurrent.futures
import threading
import queue
from tqdm import tqdm
import multiprocessing
import colorsys


### Change directory for each new simulation
source_folder = 'D:/Masters/Simulations/Simulation_5/Usable_Data/'
destination_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/'
cluster_file_path='D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv'

file_common = 'Vehicle_'
file_name_min = 'vehicle_day_final.csv'
save_common = 'Day_'
file_suffix = '.csv'

### Subfolders to save files in
original_folder = 'Original_Data/'
# energy_consumption_folder = 'Original_EC/'
energy_consumption_folder = '0.274_EC/'
charging_comsumption_folder = 'Charging_EC/'
soc_folder = 'Daily_SOC/'
charging_flag_folder = 'Charging_Flag/'
available_charging_folder_SL = 'Available_Charging_SL/'
available_charging_folder_SW = 'Available_Charging_SW/'
available_charging_folder_BL = 'Available_Charging_BL/'
grid_power_folder = 'Grid_Power/'
home_charging_folder = 'Home_Charging/'
distance_folder = 'Distance/'
area_location_folder = 'Area_Location/'
speed_folder = 'Speed/'

file_name_ac_sl = 'Available_Charging_SL'
file_name_ac_sw = 'Available_Charging_SW'
file_name_ac_bl = 'Available_Charging_BL'
file_name_ec = 'Energy_Consumption'
file_name_cf = 'Charging_Variable'
file_name_soc = 'SOC'
file_name_hc = 'Home_Charging'
file_name_dis = 'Distance'
file_name_area = 'Area_Location'
file_name_speed = 'Speed'

save_name_ac_sl = 'available_charging_sl.csv'
save_name_ac_sw = 'available_charging_sw.csv'
save_name_ac_bl = 'available_charging_bl.csv'
save_name_ec = 'energy_consumption.csv'
save_name_soc = 'soc.csv'
save_name_cf = 'charging_variable.csv'
save_name_gp = 'grid_power.csv'
save_name_charger_sl = 'charger_association_sl.csv'
save_name_charger_sw = 'charger_association_sw.csv'
save_name_charger_bl = 'charger_association_bl.csv'
save_name_V_b = 'battery_voltage.csv'
save_name_I_b = 'battery_current.csv'
save_name_dis = 'distance.csv'
save_name_area = 'area_location.csv'

### Constants for simulation
# Battery Model Parameters
battery_parameters = {
    'V_nom': 3.7, # [V]
    'V_max': 4.15, # [V]
    'R_cell': 0.148, # [Ohm]
    'Q_nom': 2.2, # [Ah]
    'E_nom': 8.14, # [Wh]
    'M_p': 78, # Number of batteries in parallel // 78 original
    'M_s': 110, # Number of batteries in series
    'a_v': 0.06792, # [V/Wh]
    'b_v': 3.592 # [V] 
}

battery_capacity = battery_parameters['E_nom']*battery_parameters['M_p']*battery_parameters['M_s'] # Wh
R_eq = (battery_parameters['M_s'] * battery_parameters['R_cell']) / battery_parameters['M_p'] # Ohm

# Grid Model Parameters
grid_parameters = {
    'taxi_rank': True,
    'train_station': False,
    'shopping_mall': False,
    'shopping_center': False,
    'gas_station': False,
    'school': False,
    'hospital': False,
    'parking_lot': False,
    'informal': False,
    'hub_power': 50, # [kW]
    'efficiency': 0.88,
    'soc_upper_limit': 100, #TODO change to 80 for smart charging
    'soc_lower_limit': 0,
    'home_charge': False, # Set for each sim you wish to desire
    'home_power': 7.2 # [kW]
}


days = [str(num).zfill(2) for num in range(1, 31)]  # Days in the month //end is 31
num_vehicles = 671 # Total number of vehicles used in the sim
length_days = len(days)

# TODO: update this for secondly data
integer_list = list(range(0, 1440))
total_items = len(integer_list)




### Create colour coordination for different data
color_data = {}
label_data = {}
for i in range(1, num_vehicles + 1):
    if i < 18:
        color_data['Vehicle_' + str(i)] = '#fc0f03' # Use colors 1 to 18 for numbers less than or equal to 18
        label_data['Vehicle_' + str(i)] = 'Group A'
    else:
        color_data['Vehicle_' + str(i)] = '#03f8fc'
        label_data['Vehicle_' + str(i)] = 'Group B'

unique_labels = {'Group A': '#fc0f03', 'Group B': '#03f8fc'}

unique_labels_2 = {'Intra-city': '#02e31c', 
                   'Inter-city': '#0227e3'}



plt.rcParams['figure.dpi'] = 600
 


# Thread-safe printing using a lock
print_lock = threading.Lock()


### Functions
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

def load_cluster_data(cluster_file_path, grid_parameters):
    """Load and filter cluster data based on grid parameters"""
    cluster_data = pd.read_csv(cluster_file_path)
    
    # Filter clusters based on grid_parameters
    enabled_clusters = []
    for _, row in cluster_data.iterrows():
        if grid_parameters.get(row['label'], False):
            enabled_clusters.append({
                'cluster_id': row['cluster_id'],
                'label': row['label'],
                'chargers': row['chargers']
            })
    
    return enabled_clusters

def generate_colors(n):
    """
    Generate `n` visually distinct colors using HSV color space.
    Returns a list of hex color strings.
    """
    colors = []
    for i in range(n):
        hue = i / n
        saturation = 0.7 + 0.3 * (i % 3) / 2  # Slight variation in saturation
        value = 0.8 + 0.2 * ((i // 10) % 2)  # Slight variation in brightness
        rgb = colorsys.hsv_to_rgb(hue, saturation, value)
        hex_color = '#{:02x}{:02x}{:02x}'.format(
            int(rgb[0]*255), int(rgb[1]*255), int(rgb[2]*255))
        colors.append(hex_color)
    return colors


colour_list = generate_colors(num_vehicles)
color_palette = {'Vehicle_' + str(i): colour_list[i - 1] for i in range(1, num_vehicles + 1)}
another_colour = colour_list[42]

# Main algorithm for calculating
def simulate_charge(og_ec, og_ac_clusters, og_soc, og_cf, og_hc, grid_power, charger_clusters, 
                   priority_vehicles_clusters, battery_capacity, pbar, V_t, V_b, I_b, V_oc, V_oc_eq, 
                   CP_flag, battery_parameters, grid_parameters, vehicle_valid_drive, start_vehicle_soc, 
                   enabled_clusters):
    #print(start_vehicle_soc)
    # Initialise starting SOC
    for vehicle_column_name in og_soc.columns:
        #og_soc.iloc[0][vehicle_column_name] = start_vehicle_soc[vehicle_column_name]
        og_soc.loc[0, vehicle_column_name] = start_vehicle_soc[vehicle_column_name]
    
    #print(og_soc)

    # Iterate over each row of og_ec
    for index in range(1, len(og_ec)):

        # Index is for each row in the 1440 minutes

        ### NEW
        # Create charging masks for each cluster
        charging_masks = {}
        for cluster_id in og_ac_clusters.keys():
            charging_masks[cluster_id] = og_ac_clusters[cluster_id].loc[index] & (og_soc.loc[index - 1] < 100)
        
        #print(charging_masks)
        # charging_masks give the cluster_id and then a single row with the corresponding vehicle_id and it's value of if it should be charging

        # Is home charging available
        if grid_parameters['home_charge'] == True:
            charging_mask_hc = og_hc.loc[index] & (og_soc.loc[index - 1] < 100)
            og_cf.loc[index, charging_mask_hc] = -1
        

        
        ### NEW
        ### Charger distribution algorithm for each cluster
        #print(og_ac_clusters)

        for cluster_id in og_ac_clusters.keys():
            #print(cluster_id)
            true_columns = og_ac_clusters[cluster_id].columns[charging_masks[cluster_id]]
            row_headings = []

            row = og_ac_clusters[cluster_id].loc[index]
            #print(row)
            
            matrix = [[value1 == value2 for value2 in charger_clusters[cluster_id].loc[index - 1]] for value1 in true_columns]
            
            for vehicle_name, row in zip(true_columns, matrix):
                row_headings.append(vehicle_name)
            
            missing_vehicles = set(priority_vehicles_clusters[cluster_id]).difference(row_headings)
            
            # Remove vehicle if it has lost its position to charge
            for vehicle in missing_vehicles:
                if vehicle in priority_vehicles_clusters[cluster_id]:
                    priority_vehicles_clusters[cluster_id].remove(vehicle)
            
            # Iterate over rows and row headings
            for vehicle_name, row in zip(true_columns, matrix):
                if any(row): # If vehicle has been assigned, keep vehicle in charger
                    column_index = row.index(True)
                    column_heading = charger_clusters[cluster_id].columns[column_index]
                    charger_clusters[cluster_id].loc[index, column_heading] = vehicle_name
                else: # If vehicle has not been assigned charger, add to list of vehicles needing to be charged
                    # only add if vehicle is driving and hasn't gone flat
                    if og_cf.loc[index - 1, vehicle_name] != 999:
                        if vehicle_name not in priority_vehicles_clusters[cluster_id]:
                            priority_vehicles_clusters[cluster_id].append(vehicle_name)

            # Reorganise priority_vehicles to have the lowest SOC at the top (commented out for FIFO) TODO
            # priority_vehicles_clusters[cluster_id] = sorted(priority_vehicles_clusters[cluster_id], key = lambda x: og_soc.loc[index - 1, x])

            # Assign vehicles to chargers
            for k in range(len(priority_vehicles_clusters[cluster_id])):
                if any(charger_clusters[cluster_id].loc[index] == ''): # If available charger, add vehicle to it
                    next_col = charger_clusters[cluster_id].loc[index].eq('').idxmax()
                    charger_clusters[cluster_id].loc[index, next_col] = priority_vehicles_clusters[cluster_id][0]
                    priority_vehicles_clusters[cluster_id].pop(0)
                else:
                    # Check if there is a vehicle with an SOC higher than upper limit that is on charge
                    highest_soc_remove = sorted(charger_clusters[cluster_id].loc[index], 
                                              key = lambda x: og_soc.loc[index - 1, x], reverse = True)

                    for w in range(len(highest_soc_remove)):
                        if og_soc.loc[index - 1, priority_vehicles_clusters[cluster_id][0]] < grid_parameters['soc_upper_limit']:
                            column_name = highest_soc_remove[w]
                            if og_soc.loc[index - 1, column_name] >= grid_parameters['soc_upper_limit']:
                                column_to_replace = charger_clusters[cluster_id].loc[index] == column_name
                                charger_clusters[cluster_id].loc[index, column_to_replace.idxmax()] = priority_vehicles_clusters[cluster_id][0]
                                priority_vehicles_clusters[cluster_id].pop(0)
                                if column_name not in priority_vehicles_clusters[cluster_id]:
                                    priority_vehicles_clusters[cluster_id].append(column_name)
                                
                        else:    
                            break
        ### NEW                
        ### Update og_cf based on charger distribution
        for cluster_id in charger_clusters.keys():
            for charger_col in charger_clusters[cluster_id].columns:
                assigned_vehicle = charger_clusters[cluster_id].loc[index, charger_col]
                if assigned_vehicle:
                    og_cf.loc[index, assigned_vehicle] = cluster_id

                                
        ### Calculate battery characteristics
        for col_name in og_soc.columns:

            # Check if vehicle has gone below 0% for the day
            if og_soc.loc[index - 1, col_name] <= grid_parameters['soc_lower_limit']:
                vehicle_valid_drive[col_name] = False
                og_cf.loc[index, col_name] = 999

            # Calculate open circuit voltage
            V_oc.loc[index, col_name] = battery_parameters['a_v']*( (og_soc.loc[index - 1, col_name]/100)*battery_parameters['E_nom'] ) + battery_parameters['b_v']
            # Calculate battery pack open circuit voltage
            V_oc_eq.loc[index, col_name] = battery_parameters['M_s']*V_oc.loc[index, col_name]

            ### Check to see if the vehicle is on charge
            # Update the necessary power and battery characteristics
            #if og_cf.loc[index, col_name] == 1 or og_cf.loc[index, col_name] == 2 or og_cf.loc[index, col_name] == 3:
            
            ### NEW
            if og_cf.loc[index, col_name] in og_ac_clusters.keys():  # Vehicle is charging at a cluster
                # Vehicle is charging at constant power (CP)
                if CP_flag[col_name] == 1:

                    ### NEW
                    grid_power.loc[index, col_name] = grid_parameters['hub_power']*1000
                    
                    #if og_cf.loc[index, col_name] == 1:
                    #    grid_power.loc[index, col_name] = grid_parameters['P_max_SL']*1000
                    #elif og_cf.loc[index, col_name] == 2:
                    #    grid_power.loc[index, col_name] = grid_parameters['P_max_SW']*1000
                    #else:
                    #    grid_power.loc[index, col_name] = grid_parameters['P_max_BL']*1000

                    V_b.loc[index, col_name] = V_oc_eq.loc[index, col_name]/2 + math.sqrt( grid_parameters['efficiency']*grid_power.loc[index, col_name]*R_eq 
                                                    + 0.25*(V_oc_eq.loc[index, col_name] ** 2) )
                    
                    V_t.loc[index, col_name] = V_b.loc[index, col_name]/battery_parameters['M_s']

                    if V_t.loc[index, col_name] > battery_parameters['V_max']:
                        # Vehcile is no longer in constant power charging, but now constant voltage charging
                        CP_flag[col_name] = 0    

                # Vehicle is charging at constant voltage (CV)
                if CP_flag[col_name] == 0:

                    V_t.loc[index, col_name] = battery_parameters['V_max']
                    V_b.loc[index, col_name] = V_t.loc[index, col_name]*battery_parameters['M_s']

                    I_b.loc[index, col_name] = ( battery_parameters['M_s']*battery_parameters['V_max'] - V_oc_eq.loc[index, col_name] ) / R_eq

                    grid_power.loc[index, col_name] = ( battery_parameters['M_s']*battery_parameters['V_max']*I_b.loc[index, col_name] ) / grid_parameters['efficiency']

                # Update SOC for charging
                og_soc.loc[index, col_name] = og_soc.loc[index - 1, col_name] + (((grid_power.loc[index, col_name])/60)/battery_capacity)*100 # TODO chage back to 3600 for secondly data

                if og_soc.loc[index, col_name] > 100:
                    og_soc.loc[index, col_name] = 100
            
            # If vehicle is not on charge, simply update the battery characteristics
            elif og_cf.loc[index, col_name] == 0:

                grid_power.loc[index, col_name] = 0

                # Update SOC for driving
                og_soc.loc[index, col_name] = og_soc.loc[index - 1, col_name] - ((og_ec.loc[index, col_name]*1000)/battery_capacity)*100 #TODO, had to multiply by 1000 because EC was calculated wrong
                

                if CP_flag[col_name] == 0:
                    CP_flag[col_name] = 1
            
            # If vehicle is charging at home
            elif og_cf.loc[index, col_name] == -1: 
                # Vehicle is charging at constant power (CP)
                if CP_flag[col_name] == 1:
                    grid_power.loc[index, col_name] = grid_parameters['home_power']*1000

                    V_b.loc[index, col_name] = V_oc_eq.loc[index, col_name]/2 + math.sqrt( grid_parameters['efficiency']*grid_power.loc[index, col_name]*R_eq 
                                                    + 0.25*(V_oc_eq.loc[index, col_name] ** 2) )
                    
                    V_t.loc[index, col_name] = V_b.loc[index, col_name]/battery_parameters['M_s']

                    if V_t.loc[index, col_name] > battery_parameters['V_max']:
                        # Vehcile is no longer in constant power charging, but now constant voltage charging
                        CP_flag[col_name] = 0    

                # Vehicle is charging at constant voltage (CV)
                if CP_flag[col_name] == 0:

                    V_t.loc[index, col_name] = battery_parameters['V_max']
                    V_b.loc[index, col_name] = V_t.loc[index, col_name]*battery_parameters['M_s']

                    I_b.loc[index, col_name] = ( battery_parameters['M_s']*battery_parameters['V_max'] - V_oc_eq.loc[index, col_name] ) / R_eq

                    grid_power.loc[index, col_name] = ( battery_parameters['M_s']*battery_parameters['V_max']*I_b.loc[index, col_name] ) / grid_parameters['efficiency']

                # Update SOC for charging
                og_soc.loc[index, col_name] = og_soc.loc[index - 1, col_name] + (((grid_power.loc[index, col_name])/60)/battery_capacity)*100 # TODO chage back to 3600 for secondly data

                if og_soc.loc[index, col_name] > 100:
                    og_soc.loc[index, col_name] = 100
            # Vehicle is not charging and flat, og_cf == 999
            else:
                og_soc.loc[index, col_name] = 0
                grid_power.loc[index, col_name] = 0

        # TODO: update this to 100 for secondly data
        if index % 10 == 0:
                pbar.update(10)    


# Saving graphs functions
def save_individual_graphs(og_soc, V_b, save_folder, day, timedelta_index):

    for column in og_soc.columns:
 
        # Create a new figure and axis for each column
        fig, ax1 = plt.subplots(figsize = (12, 9))

        # Plot the first graph (V_b) on the first axis        
        ax1.set_xlabel('Time of Day')
        ax1.set_ylabel('Battery Pack Voltage [V]', color = another_colour)
        ax1.set_ylim(0, 500)  # Set the desired y-axis limits for V_b
        ax1.tick_params(axis = 'y', colors = another_colour)
        ax1.set_xticks(ax1.get_xticks())
        ax1.set_xticklabels(ax1.get_xticks(), rotation = 45)

        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
        ax1.xaxis.set_major_locator(mdates.AutoDateLocator())

        ax1.plot(timedelta_index, V_b[column], color = another_colour)

        ax2 = ax1.twinx()

        # Plot the second graph (og_soc) on the second axis
        
        ax2.set_ylabel('SOC [%]', color = color_palette[column])
        ax2.set_ylim(-20, 105)  # Set the desired y-axis limits for og_soc
        ax2.tick_params(axis = 'y', colors = color_palette[column])
        ax2.set_xticks(ax2.get_xticks())
        ax2.set_xticklabels(ax2.get_xticks(), rotation = 45)

        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
        ax2.xaxis.set_major_locator(mdates.AutoDateLocator())

        ax2.plot(timedelta_index, og_soc[column], color = color_palette[column])

        ax1.set_title(column)

                        
        # Save the plot to a specific location as a png
        save_path = save_folder + column + '_' + day + '.png'
        plt.savefig(save_path)
        # Save the plot to a specific location as a svg
        save_path = save_folder + column + '_' + day + '.svg'
        plt.savefig(save_path, format = 'svg')
        # Save the plot to a specific location as a PDF
        save_path = save_folder + column + '_' + day + '.pdf'
        plt.savefig(save_path, format='pdf')

                        
        # Close the figure to free up memory
        plt.close(fig)  


def save_complete_graphs(og_soc, grid_power, day, save_folder, timedelta_index, num_vehicles_day, og_area):

    ### Plot and save all vehicles graph
    plt.figure()
    for column in og_soc.columns:
        plt.plot(timedelta_index, og_soc[column], color = color_palette[column], label = column)
    plt.xlabel('Time of Day')
    plt.ylabel('SOC [%]')
    plt.title('Day_' + day + ' SOC')
    plt.ylim(-20, 140)
    plt.tight_layout()
    plt.xticks(rotation=45)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())

    #plt.legend(loc = 'upper center', ncol = 4)
    plt.subplots_adjust(bottom = 0.2)

    # Adding the solid black line at y = 0
    plt.axhline(y=0, color='black', linewidth=plt.gca().spines['bottom'].get_linewidth())

    save_path = save_folder + 'Day_' + day + '_SOC.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()


    ### Plot and save all vehicles graph according to data
    plt.figure()
    for column in og_soc.columns:
        plt.plot(timedelta_index, og_soc[column], color = color_data[column])
    plt.xlabel('Time of Day')
    plt.ylabel('SOC [%]')
    plt.title('Day_' + day + ' SOC Data')
    plt.ylim(-20, 140)
    plt.tight_layout()
    plt.xticks(rotation=45)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())

    plt.legend(handles=[plt.Line2D([0], [0], color=color, label=label) for label, color in unique_labels.items()], loc='upper center', ncol=2)
    plt.subplots_adjust(bottom = 0.2)

    # Adding the solid black line at y = 0
    plt.axhline(y=0, color='black', linewidth=plt.gca().spines['bottom'].get_linewidth())


    save_path = save_folder + 'Day_' + day + '_SOC_Data.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC_Data.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC_Data.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()

    ### Plot and save all vehicles graph according to area travelled
    plt.figure()
    for column in og_soc.columns:
        unique_values = og_area[column].unique()
        values_other_than_1_and_0 = any(value for value in unique_values if value not in [0, 1])
        if values_other_than_1_and_0:
            color = '#0227e3'
        else:
            color = '#02e31c'
         
        plt.plot(timedelta_index, og_soc[column], color = color)
    plt.xlabel('Time of Day')
    plt.ylabel('SOC [%]')
    plt.title('Day_' + day + ' SOC Inter vs Intra')
    plt.ylim(-20, 140)
    plt.tight_layout()
    plt.xticks(rotation=45)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())

    plt.legend(handles=[plt.Line2D([0], [0], color=color, label=label) for label, color in unique_labels_2.items()], loc='upper center', ncol=4)
    plt.subplots_adjust(bottom = 0.2)

    # Adding the solid black line at y = 0
    plt.axhline(y=0, color='black', linewidth=plt.gca().spines['bottom'].get_linewidth())


    save_path = save_folder + 'Day_' + day + '_SOC_City.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC_City.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Day_' + day + '_SOC_City.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()



    ### Plot grid power usage
    grid_sums = grid_power.sum(axis = 1)
    grid_sums = grid_sums/1000

    plt.figure()
    plt.plot(timedelta_index, grid_sums)
    plt.xlabel('Time of Day')
    plt.ylabel('Power [kW]')
    plt.title('Grid Power for Day_' + day)
    plt.ylim(0, 3500)
    plt.xticks(rotation=45)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())

    plt.subplots_adjust(bottom = 0.2)

    save_path = save_folder + 'Grid_Power_Day_' + day + '.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Grid_Power_Day_' + day + '.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Grid_Power_Day_' + day + '.pdf'
    plt.savefig(save_path, format = 'pdf')

    plt.close()

    ### Plot grid power usage per taxi of that day
    grid_sums = grid_sums/num_vehicles_day

    plt.figure()
    plt.plot(timedelta_index, grid_sums)
    plt.xlabel('Time of Day')
    plt.ylabel('Power [kW]')
    plt.title('Grid Power per Vehicle for Day_' + day)
    plt.ylim(0, 20)
    plt.xticks(rotation=45)

    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())

    plt.subplots_adjust(bottom = 0.2)

    save_path = save_folder + 'Grid_Power_Vehicle_Day_' + day + '.png'
    plt.savefig(save_path)
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Grid_Power_Vehicle_Day_' + day + '.svg'
    plt.savefig(save_path, format = 'svg')
    # Save the plot to a specific location as a svg
    save_path = save_folder + 'Grid_Power_Vehicle_Day_' + day + '.pdf'
    plt.savefig(save_path, format = 'pdf')
    plt.close()

# Functions for finding and deleting days with bad data
def extract_day_from_filename(filename):
    # Implement the regular expression pattern to match the day value.
    # For example, if the filename format is "Day_01_xxxxxxxxxx", you can extract the day as follows:
    pattern = r'Day_(\d+)_'
    match = re.search(pattern, filename)
    if match:
        return int(match.group(1))
    return None





#######################################################################################################################
############################################ Main simulating code #####################################################
#######################################################################################################################

### Initialise scenario
enabled_clusters = load_cluster_data(cluster_file_path, grid_parameters)

scenario_folder = 'SCE_' + str(grid_parameters['hub_power']) + 'kW_CH' + str(len(enabled_clusters)) + '_B' + str(round(battery_capacity/1000)) + '_HC_' + str(grid_parameters['home_charge']) + '/'
print(f'Scenario {scenario_folder}')
save_folder = destination_folder + scenario_folder
create_folder(save_folder)


### Introduce multithreading to handle 

def simulate_day(m, cluster_file_path): 

    # Load cluster data
    enabled_clusters = load_cluster_data(cluster_file_path, grid_parameters)
    
    if not enabled_clusters:
        print(f'Day {days[m]} - No charging locations enabled')
        return m
    
    # Create file paths to read nescessary data
    read_name_ec = save_common + days[m] + '_' + file_name_ec + file_suffix # Day_i_Data.csv
    #read_name_ac_sl = save_common + days[m] + '_' + file_name_ac_sl + file_suffix
    #read_name_ac_sw = save_common + days[m] + '_' + file_name_ac_sw + file_suffix
    #read_name_ac_bl = save_common + days[m] + '_' + file_name_ac_bl + file_suffix
    read_name_soc = save_common + days[m] + '_' + file_name_soc + file_suffix
    read_name_cf = save_common + days[m] + '_' + file_name_cf + file_suffix
    read_name_hc = save_common + days[m] + '_' + file_name_hc + file_suffix
    read_name_dis = save_common + days[m] + '_' + file_name_dis + file_suffix
    read_name_area = save_common + days[m] + '_' + file_name_area + file_suffix

    read_path_ec = destination_folder + original_folder + energy_consumption_folder + read_name_ec
    #read_path_ac_sl = destination_folder + original_folder + available_charging_folder_SL + read_name_ac_sl
    #read_path_ac_sw = destination_folder + original_folder + available_charging_folder_SW + read_name_ac_sw
    #read_path_ac_bl = destination_folder + original_folder + available_charging_folder_BL + read_name_ac_bl
    read_path_soc = destination_folder + original_folder + soc_folder + read_name_soc
    read_path_cf = destination_folder + original_folder + charging_flag_folder + read_name_cf
    read_path_hc = destination_folder + original_folder + home_charging_folder + read_name_hc
    read_path_dis = destination_folder + original_folder + distance_folder + read_name_dis
    read_path_area = destination_folder + original_folder + area_location_folder + read_name_area

    # TODO check the saving path names created by original_data.py
    # Create paths for cluster charging data
    cluster_read_paths = {}
    for cluster in enabled_clusters:
        cluster_id = cluster['cluster_id']
        read_name_cluster = save_common + days[m] + '_' + f'Available_Charging_Cluster_{cluster_id}' + file_suffix
        cluster_read_paths[cluster_id] = destination_folder + original_folder + f'Available_Charging_Cluster_{cluster_id}/' + read_name_cluster

    # If file exists for one day then that day exists
    if os.path.exists(read_path_ec):

        # Create save folder only if that day exists
        day_folder = save_common + days[m] + '/' # Day_i/
        save_folder = destination_folder + scenario_folder + day_folder
        create_folder(save_folder)
        
        # Read the nescessary files
        og_ec = pd.read_csv(read_path_ec)
        #og_ac_sl = pd.read_csv(read_path_ac_sl)
        #og_ac_sw = pd.read_csv(read_path_ac_sw)
        #og_ac_bl = pd.read_csv(read_path_ac_bl)
        og_soc = pd.read_csv(read_path_soc)
        og_cf = pd.read_csv(read_path_cf)
        og_hc = pd.read_csv(read_path_hc)
        og_dis = pd.read_csv(read_path_dis)
        og_area = pd.read_csv(read_path_area)


        ### NEW
        # Read cluster charging data
        og_ac_clusters = {}
        for cluster in enabled_clusters:
            cluster_id = cluster['cluster_id']
            if os.path.exists(cluster_read_paths[cluster_id]):
                og_ac_clusters[cluster_id] = pd.read_csv(cluster_read_paths[cluster_id])
            else:
                print(f'Warning: Cluster {cluster_id} data file not found')
                continue

        if not og_ac_clusters:
            print(f'Day {days[m]} - No cluster charging data available')
            return m
        
        num_vehicles_day = len(og_soc.columns)

        # Check if there are vehicles to simulate
        vehicles_to_simulate = any(not df.empty for df in og_ac_clusters.values())

        # If there is vehicles to simulate, then simulate
        if vehicles_to_simulate:

            # Declare variables
            vehicle_valid_drive = {'Vehicle_' + str(i): True for i in range(1, num_vehicles + 1)}
            start_vehicle_soc = {'Vehicle_' + str(i): 100 for i in range(1, num_vehicles + 1)}

            vehicle_steady_state = {col: False for col in og_soc.columns}
            steady_state_soc = pd.DataFrame(100, index = [1], columns=og_soc.columns)

            steady_state_reached = False
            iteration = 1

            ### Simulate until steady is reached
            while not steady_state_reached:

                # Initialise variables
                # Read the nescessary files
                og_ec = pd.read_csv(read_path_ec)
                #og_ac_sl = pd.read_csv(read_path_ac_sl)
                #og_ac_sw = pd.read_csv(read_path_ac_sw)
                #og_ac_bl = pd.read_csv(read_path_ac_bl)
                og_soc = pd.read_csv(read_path_soc)
                og_cf = pd.read_csv(read_path_cf)
                og_hc = pd.read_csv(read_path_hc)
                og_dis = pd.read_csv(read_path_dis)
                og_area = pd.read_csv(read_path_area)

                ### NEW
                # Re-read cluster charging data
                og_ac_clusters = {}
                for cluster in enabled_clusters:
                    cluster_id = cluster['cluster_id']
                    if os.path.exists(cluster_read_paths[cluster_id]):
                        og_ac_clusters[cluster_id] = pd.read_csv(cluster_read_paths[cluster_id])

                #print(og_ac_clusters)
                # Create nescessary other data frames
                grid_power = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')

                ### NEW
                # Create charger DataFrames dynamically for each cluster
                charger_clusters = {}
                for cluster in enabled_clusters:
                    cluster_id = cluster['cluster_id']
                    num_chargers = cluster['chargers']
                    charger_clusters[cluster_id] = pd.DataFrame('', index = range(len(og_ec)), 
                                                               columns = [f'Charger_{w}' for w in range(1, num_chargers + 1)])
                # TODO change for all the selected chargers
                #charger_sl = pd.DataFrame('', index = range(len(og_ec)), columns = [f'Charger_{w}' for w in range(1, grid_parameters['num_chargers_SL'] + 1)])
                #charger_sw = pd.DataFrame('', index = range(len(og_ec)), columns = [f'Charger_{w}' for w in range(1, grid_parameters['num_chargers_SW'] + 1)])
                #charger_bl = pd.DataFrame('', index = range(len(og_ec)), columns = [f'Charger_{w}' for w in range(1, grid_parameters['num_chargers_BL'] + 1)])

                #print(charger_clusters)

                # Battery characteriistic dataframes
                V_t = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')
                V_b = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')
                I_b = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')
                V_oc = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')
                V_oc_eq = pd.DataFrame(0, index = range(total_items), columns = og_ec.columns, dtype='float64')

                save_folder_2 = save_folder + 'Iteration_' + str(iteration) + '/'

                create_folder(save_folder_2) # Create iteration folder

                ### Re-initialise each vehicle to constant power charging
                CP_flag = {'Vehicle_' + str(i): 1 for i in range(1, num_vehicles + 1)}
                #priority_vehicles_sl = []
                #priority_vehicles_sw = []
                #priority_vehicles_bl = []
                #print(f'Day {days[m]} Simulating - I_{iteration}')
                #start_time = time.time()

                ### NEW
                # Create priority lists for each cluster
                priority_vehicles_clusters = {cluster['cluster_id']: [] for cluster in enabled_clusters}
                

                # TODO: change back to 86400 for secondly data
                with tqdm(total=1440, desc=f"Day {days[m]} Simulating - I_{iteration}", position=m) as pbar:

                    ### Simulate actual data
                    #simulate_charge(og_ec, og_ac_sl, og_ac_sw, og_ac_bl, og_soc, og_cf, og_hc, grid_power, charger_sl, charger_sw, charger_bl, priority_vehicles_sl, priority_vehicles_sw, priority_vehicles_bl, 
                    #                battery_capacity, pbar, V_t, V_b, I_b, V_oc, V_oc_eq, CP_flag, battery_parameters, grid_parameters, vehicle_valid_drive, start_vehicle_soc) # Does the actual simulating of vehicles
                    #print('\n')
                    ### NEW
                    simulate_charge(og_ec, og_ac_clusters, og_soc, og_cf, og_hc, grid_power, charger_clusters, 
                                  priority_vehicles_clusters, battery_capacity, pbar, V_t, V_b, I_b, V_oc, V_oc_eq, 
                                  CP_flag, battery_parameters, grid_parameters, vehicle_valid_drive, start_vehicle_soc, 
                                  enabled_clusters) # Does the actual simulating of vehicles


                pbar.close()

                #print(og_soc)

                steady_state_soc = pd.concat([steady_state_soc, og_soc.iloc[[-1]]], ignore_index=True)
                #steady_state_soc = steady_state_soc.append(og_soc.iloc[-1], ignore_index=True)
                #print(steady_state_soc)
                total_length = len(steady_state_soc)

                max_mask = iteration // 2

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
                                if vehicle_steady_state[vehicle_name] == False:
                                    first_values = np.array(steady_state_soc.loc[begin_start_row:begin_end_row, vehicle_name].to_list())
                                    end_values = np.array(steady_state_soc.loc[end_start_row:end_end_row, vehicle_name].to_list())
                                    differences = np.abs(first_values - end_values)

                                    if np.all(differences <= 1):
                                        vehicle_steady_state[vehicle_name] = True


                if all(value for value in vehicle_steady_state.values()):
                    steady_state_reached = True

                vehicle_steady_state = {col: False for col in og_soc.columns}

                #print(start_vehicle_soc)

                ### See how many vehicles have completed their trips
                for vehicle_name in og_soc.columns:
                    start_vehicle_soc[vehicle_name] = og_soc.iloc[-1][vehicle_name]

                #print(start_vehicle_soc)


                #print(end_vehicle_soc)
                #print(count_steady_states)
                #print(steady_state_reached)
                #print(save_folder_2)

                ### Prepare for plotting
                timedelta_index = pd.to_timedelta(integer_list, unit='m') # TODO: change back to s for secondly data
                base_date = pd.to_datetime('04:00:00')
                timedelta_index = base_date + timedelta_index

                ### Plot and save individual vehicle graphs
                print('\nSaving graphs')
                #save_individual_graphs(og_soc, V_b, save_folder_2, days[m], timedelta_index)
                save_complete_graphs(og_soc, grid_power, days[m], save_folder_2, timedelta_index, num_vehicles_day, og_area)
                    
                ### Save dataframes
                print('Saving files')
                save_path = save_folder_2 + save_name_ec
                og_ec.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_cf
                og_cf.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_ac_sl
                #og_ac_sl.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_ac_sw
                #og_ac_sw.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_ac_bl
                #og_ac_bl.to_csv(save_path, index=False)

                ### NEW
                # TODO check naming convention
                # Save cluster charging data
                """for cluster_id, df in og_ac_clusters.items():
                    save_path = save_folder_2 + f'Available_Charging_Cluster_{cluster_id}_Data.csv'
                    df.to_csv(save_path, index=False)
                """
                save_path = save_folder_2 + save_name_soc
                og_soc.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_dis
                og_dis.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_gp
                grid_power.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_charger_sl
                #charger_sl.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_charger_sw
                #charger_sw.to_csv(save_path, index=False)

                #save_path = save_folder_2 + save_name_charger_bl
                #charger_bl.to_csv(save_path, index=False)

                ### NEW
                # TODO check naming convention
                # Save charger assignment data
                for cluster_id, df in charger_clusters.items():
                    save_path = save_folder_2 + f'Charger_Cluster_{cluster_id}_Data.csv'
                    df.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_area
                og_area.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_V_b
                V_b.to_csv(save_path, index=False)

                save_path = save_folder_2 + save_name_I_b
                I_b.to_csv(save_path, index=False)

                if steady_state_reached == True: # If steady state has been reached, then stop simulating
                    break

                iteration = iteration + 1
            
            ### All vehicles become valid again to drive
            vehicle_valid_drive = {'Vehicle_' + str(i): True for i in range(1, num_vehicles + 1)}

            ### Save steady-state SOC
            plt.figure(figsize = (8, 5))

            for col in steady_state_soc.columns:
                plt.plot(steady_state_soc.index, steady_state_soc[col], color = color_palette[col], linestyle='-', label=col)


            plt.xticks(steady_state_soc.index)
            plt.ylim(-20, 140)

            plt.axhline(y=0, color='black', linewidth=plt.gca().spines['bottom'].get_linewidth())

            plt.xlabel('Number of Iterations')
            plt.ylabel('SOC')
            plt.title('Steady State of SOC')

            #plt.legend(loc = 'upper center', ncol = 4)

            save_path = save_folder + 'Steady_State_SOC.png'
            plt.savefig(save_path)
            # Save the plot to a specific location as a svg
            save_path = save_folder + 'Steady_State_SOC.svg'
            plt.savefig(save_path, format = 'svg')
            # Save the plot to a specific location as a svg
            save_path = save_folder + 'Steady_State_SOC.pdf'
            plt.savefig(save_path, format = 'pdf')

            plt.close()


        else:
            print(f'Day {days[m]} Simulating')
            print('No vehicles to simulate')


        #print(f'Day {days[m]} does not exist')

    return m
    

### Actually run the next day

# Set the multiprocessing start method to 'fork' or 'spawn'
if __name__ == '__main__':
    start_method = multiprocessing.get_start_method()
    if start_method != 'fork' and start_method != 'spawn':
        multiprocessing.set_start_method('fork')

    # Define the range of days to simulate
    days_to_simulate = range(0, length_days)
    num_processes = 4
         
    # Create a process pool
    with concurrent.futures.ProcessPoolExecutor(max_workers=num_processes) as executor:
        # Submit simulations for the days and store the future objects
        futures = {executor.submit(simulate_day, day, cluster_file_path): day for day in days_to_simulate}

        # Wait for all simulations to complete
        for future in concurrent.futures.as_completed(futures):
            future.result()

    print("All simulations complete.")

