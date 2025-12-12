############################## Read Me ####################################
"""
This program reads the gid power data from the different scenarios and
performs various plotting functions on it. The program does the followinf 
tasks:
    First:
        - Find the minimum power for the hour of each day
        - Find the maximum power for the hour for each day
        - Find the average power for the hour over all the days
        - Plot this on one graph and fill the gap as an area
        - This is combined grid power
    Second:
        - Find the maximum power in each day
        - Create box plots
        - Plot percentage completion for each N chargers with box plots
    Third:
        - Split the power graphs according to depot charging and home charging
        - Plot on the same graph with different colours
        - The same is done as in first
"""



import os
import glob
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import re
import matplotlib.dates as mdates
import numpy as np
import natsort
from matplotlib.lines import Line2D

#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/50kW_Charging/Taxi_Rank/'
#source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/50kW_Charging/Taxi_and_Infra/'
source_folder = 'D:/Masters/Simulations/Simulation_5/Outputs/50kW_Charging/Taxi_and_Infra_and_Informal/'
cluster_file_path = 'D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv'

# graph limits
per_vehicle_limit = 15
per_day_limit = 3700
 
plt.rcParams['figure.dpi'] = 600

### Prepare for plotting
integer_list = list(range(0, 1440))
timedelta_index = pd.to_timedelta(integer_list, unit='m')
base_date = pd.to_datetime('04:00:00')
timedelta_index = base_date + timedelta_index
# List to store the corresponding SCE folder names
sce_folder_names = []
# List to keep track of whether we have added the legend entry for each SCE folder
legend_added = []
# Create a list of markers to cycle through for different SCE folders
colour_list = [ '#d9ff00',
                '#00ffd5',
                '#00ff15',
                '#f2ff00',
                '#0019ff',
                '#ffea00',
                '#ff2f00'
             ]

# TODO change for other scenarios
total_vehicle_days = 12005


### Uncontrolled charging
positive_vehicle_days = [131]
positive_vehicle_days_true = [265]



# Main colors
depot_colour_SL = '#16f546' # Green
depot_colour_SW = '#fca103' # Orange
depot_colour_BL = '#2D71E6' # Blue

depot_colour_SL_2 = '#a3ff87' # Lighter Green
depot_colour_SW_2 = '#facc87' # Lighter Orange
depot_colour_BL_2 = '#8fbcff' # Lighter Blue

home_colour_gm = '#CB2D2D' # Red
home_colour_mt = '#ab05e8' # Purple

home_colour_gm_2 = '#eb8d8d' # Lighter Red
home_colour_mt_2 = '#d97ffa' # Lighter Purple

depot_colour_d = '#2D71E6'
depot_colour_hc = '#CB2D2D'

area_metadata = {
    0: {"area_id": 0, "color": "#808080", "name": "Unknown"},  # Grey for area 0
    1: {"area_id": 1, "color": "#2ca02c", "name": "Stellenbosch"},
    2: {"area_id": 2, "color": "#1f77b4", "name": "Northern Suburbs"},
    3: {"area_id": 3, "color": "#800080", "name": "Cape Flats"},
    4: {"area_id": 4, "color": "#FFD700", "name": "Somerset West"},
    5: {"area_id": 5, "color": "#ff7f0e", "name": "Paarl"},
    6: {"area_id": 6, "color": "#17becf", "name": "Worcester"},
    7: {"area_id": 7, "color": "#e377c2", "name": "Cape Town"},
    8: {"area_id": 8, "color": "#008080", "name": "Southern Suburbs"}
}


# PLOT FUNCTIONS - Moved to top of program
def create_overall_plots(timedelta_index, avg_values_array_vehicle, min_values_array_vehicle, 
                        max_values_array_vehicle, avg_values_array_sums, min_values_array_sums, 
                        max_values_array_sums, source_folder, sce_folder_name):
    """Create overall grid power analysis plots"""
    # Per vehicle plot
    plt.figure(figsize=(8, 6))
    plt.plot(timedelta_index, avg_values_array_vehicle, label='Average Power per Vehicle', color='#2D71E6')
    plt.xticks(rotation=45)
    plt.fill_between(timedelta_index, min_values_array_vehicle, max_values_array_vehicle, 
                    alpha=0.3, color='#ADD8E6', edgecolor='none')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day', fontsize=18)
    plt.ylabel('Grid Power [kW]', fontsize=18)
    #plt.title('Overall Maximum and Minimum Grid Power per Vehicle')
    plt.legend(fontsize=18)
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall_Vehicle.png'
    plt.savefig(save_path)
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall_Vehicle.svg'
    plt.savefig(save_path, format='svg')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall_Vehicle.pdf'
    plt.savefig(save_path, format='pdf')
    plt.close()
    
    # Total power plot
    plt.figure(figsize=(8, 6))
    plt.plot(timedelta_index, avg_values_array_sums, label='Average Power', color='#2D71E6')
    plt.xticks(rotation=45)
    plt.fill_between(timedelta_index, min_values_array_sums, max_values_array_sums, 
                    alpha=0.3, color='#ADD8E6', edgecolor='none')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Overall Maximum and Minimum Grid Power')
    plt.legend()
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall.png'
    plt.savefig(save_path)
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall.svg'
    plt.savefig(save_path, format='svg')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Overall.pdf'
    plt.savefig(save_path, format='pdf')
    plt.close()

    # At the end of the function, before plt.close()
    df_vehicle = pd.DataFrame({
        'Time': timedelta_index,
        'Avg_Power_per_Vehicle': avg_values_array_vehicle,
        'Min_Power_per_Vehicle': min_values_array_vehicle,
        'Max_Power_per_Vehicle': max_values_array_vehicle
    })

    df_sums = pd.DataFrame({
        'Time': timedelta_index,
        'Avg_Total_Power': avg_values_array_sums,
        'Min_Total_Power': min_values_array_sums,
        'Max_Total_Power': max_values_array_sums
    })
    # Merge both tables into one CSV
    df = pd.concat([df_vehicle.set_index('Time'), df_sums.set_index('Time')], axis=1).reset_index()
    df.to_csv(f'{source_folder}/{sce_folder_name}/overall_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Overall Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")

def create_area_plots(timedelta_index, area_grid_data, area_metadata, source_folder, sce_folder_name, 
                     area_all_day_vehicle_min_list_avg, area_all_day_vehicle_min_list_max,
                     area_all_day_sums_min_list_avg, area_all_day_sums_min_list_max, scenario_index):
    """Create area-based grid power analysis plots"""
    vehicle_dict = {}
    total_dict = {}
    # Per vehicle plot
    plt.figure(figsize=(8, 6))

    for area_id, area_info in area_metadata.items():
        if area_id in area_all_day_vehicle_min_list_avg and len(area_all_day_vehicle_min_list_avg[area_id]) > scenario_index:
            avg_values_area_vehicle = area_all_day_vehicle_min_list_avg[area_id][scenario_index]
            vehicle_dict[f'{area_info["name"]}_Avg'] = area_all_day_vehicle_min_list_avg[area_id][scenario_index]
            # max_values_area_vehicle = area_all_day_vehicle_min_list_max[area_id][scenario_index]
            
            plt.plot(timedelta_index, avg_values_area_vehicle, 
                        label=f'{area_info["name"]} Avg', color=area_info["color"])
            # plt.plot(timedelta_index, max_values_area_vehicle, 
            #         label=f'{area_info["name"]} Max', color=area_info["color"], linestyle = 'dotted')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day', fontsize=18)
    plt.ylabel('Grid Power [kW]', fontsize=18)
    #plt.title('Grid Power per Vehicle by Area')
    plt.legend(loc='upper center', fontsize=14, ncol=2)
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Vehicle.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Vehicle.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Vehicle.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    ### Overall plot
    plt.figure(figsize=(8, 6))

    for area_id, area_info in area_metadata.items():
        if area_id in area_all_day_sums_min_list_avg and len(area_all_day_sums_min_list_avg[area_id]) > scenario_index:
            avg_values_area = area_all_day_sums_min_list_avg[area_id][scenario_index]
            total_dict[f'{area_info["name"]}_Avg'] = area_all_day_sums_min_list_avg[area_id][scenario_index]
            # max_values_area = area_all_day_sums_min_list_max[area_id][scenario_index]
            
            plt.plot(timedelta_index, avg_values_area, 
                    label=f'{area_info["name"]} Avg', color=area_info["color"])
            # plt.plot(timedelta_index, max_values_area, 
            #         label=f'{area_info["name"]} Max', color=area_info["color"], linestyle = 'dotted')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, 1500)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Grid Power by Area')
    plt.legend(loc='upper right')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    df = pd.DataFrame({'Time': timedelta_index})
    for k, v in vehicle_dict.items():
        df[f"veh_{k}"] = v

    # Totals
    for k, v in total_dict.items():
        df[f"tot_{k}"] = v

    df.to_csv(f'{source_folder}/{sce_folder_name}/area_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Area Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")

def create_charging_type_plots(timedelta_index, charging_type_data, source_folder, sce_folder_name,
                              charging_type_all_day_vehicle_min_list_avg, charging_type_all_day_vehicle_min_list_max,
                              charging_type_all_day_sums_min_list_avg, charging_type_all_day_sums_min_list_max, scenario_index):
    """Create charging type-based grid power analysis plots"""
    
    # Define colors for each charging type
    type_colors = {
        'taxi_rank': '#2D71E6',  # Green
        'informal': '#32CD32',   # Red
        'infra': '#FF8C00'       # Blue
    }

    
    # Plot 1: Grid Power per Vehicle by Charging Type
    plt.figure(figsize=(8, 6))
    
    for charging_type in ['taxi_rank', 'informal', 'infra']:
        if (charging_type in charging_type_all_day_vehicle_min_list_avg and 
            len(charging_type_all_day_vehicle_min_list_avg[charging_type]) > scenario_index):
            
            avg_values_type = charging_type_all_day_vehicle_min_list_avg[charging_type][scenario_index]
            # max_values_type = charging_type_all_day_vehicle_min_list_max[charging_type][scenario_index]
            
            plt.plot(timedelta_index, avg_values_type, 
                    label=f'{charging_type.title()} Avg', color=type_colors[charging_type])
            # plt.plot(timedelta_index, max_values_type, 
            #         label=f'{charging_type.title()} Max', color=type_colors[charging_type], linestyle='dotted')
    
    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day', fontsize=18)
    plt.ylabel('Grid Power [kW]', fontsize=18)
    #plt.title('Grid Power per Vehicle by Charging Type')
    plt.legend(loc='upper right', fontsize=18)
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()
    
    # Plot 2: Total Grid Power by Charging Type
    plt.figure(figsize=(8, 6))
    
    for charging_type in ['taxi_rank', 'informal', 'infra']:
        if (charging_type in charging_type_all_day_sums_min_list_avg and 
            len(charging_type_all_day_sums_min_list_avg[charging_type]) > scenario_index):
            
            avg_values_sums = charging_type_all_day_sums_min_list_avg[charging_type][scenario_index]
            # max_values_sums = charging_type_all_day_sums_min_list_max[charging_type][scenario_index]
            
            plt.plot(timedelta_index, avg_values_sums, 
                    label=f'{charging_type.title()} Avg', color=type_colors[charging_type])
            # plt.plot(timedelta_index, max_values_sums, 
            #         label=f'{charging_type.title()} Max', color=type_colors[charging_type], linestyle='dotted')
    
    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Total Grid Power by Charging Type')
    plt.legend(loc='upper right')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    df = pd.DataFrame({'Time': timedelta_index})

    for charging_type in ['taxi_rank', 'informal', 'infra']:
        if charging_type in charging_type_all_day_vehicle_min_list_avg:
            df[f'{charging_type}_Vehicle_Avg'] = charging_type_all_day_vehicle_min_list_avg[charging_type][scenario_index]
        if charging_type in charging_type_all_day_sums_min_list_avg:
            df[f'{charging_type}_Total_Avg'] = charging_type_all_day_sums_min_list_avg[charging_type][scenario_index]

    df.to_csv(f'{source_folder}/{sce_folder_name}/charging_type_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Type Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")

def create_cluster_vs_home_plots(timedelta_index, avg_values_array_vehicle_cluster, min_values_array_vehicle_cluster,
                                max_values_array_vehicle_cluster, avg_values_array_sums_cluster, min_values_array_sums_cluster,
                                max_values_array_sums_cluster, avg_values_array_vehicle_hc, min_values_array_vehicle_hc,
                                max_values_array_vehicle_hc, avg_values_array_sums_hc, min_values_array_sums_hc,
                                max_values_array_sums_hc, source_folder, sce_folder_name, per_vehicle_limit, per_day_limit):
    """Create cluster vs home charging split plots"""
    
    # Per vehicle plot
    plt.figure(figsize=(8, 6))
    plt.plot(timedelta_index, avg_values_array_vehicle_cluster, label='Average Power per Vehicle - Cluster Charging', color='#2D71E6')
    plt.plot(timedelta_index, avg_values_array_vehicle_hc, label='Average Power per Vehicle - Home Charging', color='#CB2D2D')
    plt.xticks(rotation=45)
    plt.fill_between(timedelta_index, min_values_array_vehicle_cluster, max_values_array_vehicle_cluster, 
                    alpha=0.3, color='#ADD8E6', edgecolor='none')
    plt.fill_between(timedelta_index, min_values_array_vehicle_hc, max_values_array_vehicle_hc, 
                    alpha=0.3, color='#FFB9B9', edgecolor='none')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Grid Power per Vehicle - Cluster vs Home Charging')
    plt.legend()
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Vehicle.png'
    plt.savefig(save_path)
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Vehicle.svg'
    plt.savefig(save_path, format='svg')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Vehicle.pdf'
    plt.savefig(save_path, format='pdf')
    plt.close()

    # Total power plot
    plt.figure(figsize=(8, 6))
    plt.plot(timedelta_index, avg_values_array_sums_cluster, label='Total Power - Cluster Charging', color='#2D71E6')
    plt.plot(timedelta_index, avg_values_array_sums_hc, label='Total Power - Home Charging', color='#CB2D2D')
    plt.xticks(rotation=45)
    plt.fill_between(timedelta_index, min_values_array_sums_cluster, max_values_array_sums_cluster, 
                    alpha=0.3, color='#ADD8E6', edgecolor='none')
    plt.fill_between(timedelta_index, min_values_array_sums_hc, max_values_array_sums_hc, 
                    alpha=0.3, color='#FFB9B9', edgecolor='none')
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Total Grid Power - Cluster vs Home Charging')
    plt.legend()
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Total.png'
    plt.savefig(save_path)
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Total.svg'
    plt.savefig(save_path, format='svg')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Cluster_vs_Home_Total.pdf'
    plt.savefig(save_path, format='pdf')
    plt.close()

    df = pd.DataFrame({'Time': timedelta_index})
    df['Cluster_Vehicle_Avg'] = avg_values_array_vehicle_cluster
    df['Cluster_Vehicle_Min'] = min_values_array_vehicle_cluster
    df['Cluster_Vehicle_Max'] = max_values_array_vehicle_cluster
    df['Home_Vehicle_Avg'] = avg_values_array_vehicle_hc
    df['Home_Vehicle_Min'] = min_values_array_vehicle_hc
    df['Home_Vehicle_Max'] = max_values_array_vehicle_hc
    df['Cluster_Total_Avg'] = avg_values_array_sums_cluster
    df['Cluster_Total_Min'] = min_values_array_sums_cluster
    df['Cluster_Total_Max'] = max_values_array_sums_cluster
    df['Home_Total_Avg'] = avg_values_array_sums_hc
    df['Home_Total_Min'] = min_values_array_sums_hc
    df['Home_Total_Max'] = max_values_array_sums_hc

    df.to_csv(f'{source_folder}/{sce_folder_name}/cluster_vs_home_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Cluster vs Home Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")

def create_area_plots_home_charging(timedelta_index, area_metadata, source_folder, sce_folder_name,
                                   area_all_day_vehicle_min_list_avg, area_all_day_vehicle_min_list_max,
                                   area_all_day_sums_min_list_avg, area_all_day_sums_min_list_max,
                                   area_cluster_all_day_vehicle_min_list_avg, area_cluster_all_day_vehicle_min_list_max,
                                   area_cluster_all_day_sums_min_list_avg, area_cluster_all_day_sums_min_list_max,
                                   area_hc_all_day_vehicle_min_list_avg, area_hc_all_day_vehicle_min_list_max,
                                   area_hc_all_day_sums_min_list_avg, area_hc_all_day_sums_min_list_max,
                                   scenario_index, per_vehicle_limit, per_day_limit):
    """Create area-based grid power analysis plots for home charging scenarios"""
    
    # Overall area per vehicle plot
    plt.figure(figsize=(8, 6))
    for area_id, area_info in area_metadata.items():
        if area_id in area_all_day_vehicle_min_list_avg and len(area_all_day_vehicle_min_list_avg[area_id]) > scenario_index:
            avg_values_area_vehicle = area_all_day_vehicle_min_list_avg[area_id][scenario_index]
            # max_values_area_vehicle = area_all_day_vehicle_min_list_max[area_id][scenario_index]
            
            plt.plot(timedelta_index, avg_values_area_vehicle, 
                    label=f'{area_info["name"]} Avg', color=area_info["color"])
            # plt.plot(timedelta_index, max_values_area_vehicle, 
            #         label=f'{area_info["name"]} Max', color=area_info["color"], linestyle='dotted')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Grid Power per Vehicle by Area - Overall')
    plt.legend(loc='upper right')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Vehicle.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Vehicle.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Vehicle.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    # Overall area total power plot
    plt.figure(figsize=(8, 6))
    for area_id, area_info in area_metadata.items():
        if area_id in area_all_day_sums_min_list_avg and len(area_all_day_sums_min_list_avg[area_id]) > scenario_index:
            avg_values_area_sums = area_all_day_sums_min_list_avg[area_id][scenario_index]
            #max_values_area_sums = area_all_day_sums_min_list_max[area_id][scenario_index]
            
            plt.plot(timedelta_index, avg_values_area_sums, 
                    label=f'{area_info["name"]} Avg', color=area_info["color"])
            # plt.plot(timedelta_index, max_values_area_sums, 
            #         label=f'{area_info["name"]} Max', color=area_info["color"], linestyle='dotted')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Total Grid Power by Area - Overall')
    plt.legend(loc='upper right')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Total.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Total.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Overall_Total.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    # Area cluster vs home charging per vehicle plot
    plt.figure(figsize=(8, 6))
    for area_id, area_info in area_metadata.items():
        # Cluster charging
        if (area_id in area_cluster_all_day_vehicle_min_list_avg and 
            len(area_cluster_all_day_vehicle_min_list_avg[area_id]) > scenario_index):
            avg_values_area_cluster_vehicle = area_cluster_all_day_vehicle_min_list_avg[area_id][scenario_index]
            plt.plot(timedelta_index, avg_values_area_cluster_vehicle, 
                    label=f'{area_info["name"]} Avg', color=area_info["color"])
        
        # Home charging
        if (area_id in area_hc_all_day_vehicle_min_list_avg and 
            len(area_hc_all_day_vehicle_min_list_avg[area_id]) > scenario_index):
            avg_values_area_hc_vehicle = area_hc_all_day_vehicle_min_list_avg[area_id][scenario_index]
            plt.plot(timedelta_index, avg_values_area_hc_vehicle, 
                     color=area_info["color"], linestyle='--')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day', fontsize=18)
    plt.ylabel('Grid Power [kW]', fontsize=18)
    #plt.title('Grid Power per Vehicle by Area - Cluster vs Home Charging')
    plt.legend(loc='upper center', fontsize=14, ncol=2)
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Vehicle.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Vehicle.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Vehicle.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    # Area cluster vs home charging total power plot
    plt.figure(figsize=(8, 6))
    for area_id, area_info in area_metadata.items():
        # Cluster charging
        if (area_id in area_cluster_all_day_sums_min_list_avg and 
            len(area_cluster_all_day_sums_min_list_avg[area_id]) > scenario_index):
            avg_values_area_cluster_sums = area_cluster_all_day_sums_min_list_avg[area_id][scenario_index]
            plt.plot(timedelta_index, avg_values_area_cluster_sums, 
                    label=f'{area_info["name"]} Cluster', color=area_info["color"])
        
        # Home charging
        if (area_id in area_hc_all_day_sums_min_list_avg and 
            len(area_hc_all_day_sums_min_list_avg[area_id]) > scenario_index):
            avg_values_area_hc_sums = area_hc_all_day_sums_min_list_avg[area_id][scenario_index]
            plt.plot(timedelta_index, avg_values_area_hc_sums, 
                    label=f'{area_info["name"]} Home Charging', color='#CB2D2D', linestyle='--')

    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Total Grid Power by Area - Cluster vs Home Charging')
    plt.legend(loc='upper right')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Total.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Total.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Area_Cluster_vs_Home_Total.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    df = pd.DataFrame({'Time': timedelta_index})

    for area_id, area_info in area_metadata.items():
        if area_id in area_all_day_vehicle_min_list_avg: 
            df[f'{area_info["name"]}_Overall_Vehicle_Avg'] = area_all_day_vehicle_min_list_avg[area_id][scenario_index]
        if area_id in area_all_day_sums_min_list_avg:
            df[f'{area_info["name"]}_Overall_Total_Avg'] = area_all_day_sums_min_list_avg[area_id][scenario_index]
        if area_id in area_cluster_all_day_vehicle_min_list_avg:
            df[f'{area_info["name"]}_Cluster_Vehicle_Avg'] = area_cluster_all_day_vehicle_min_list_avg[area_id][scenario_index]
        if area_id in area_cluster_all_day_sums_min_list_avg:
            df[f'{area_info["name"]}_Cluster_Total_Avg'] = area_cluster_all_day_sums_min_list_avg[area_id][scenario_index]
        if area_id in area_hc_all_day_vehicle_min_list_avg:
            df[f'{area_info["name"]}_Home_Vehicle_Avg'] = area_hc_all_day_vehicle_min_list_avg[area_id][scenario_index]
        if area_id in area_hc_all_day_sums_min_list_avg:
            df[f'{area_info["name"]}_Home_Total_Avg'] = area_hc_all_day_sums_min_list_avg[area_id][scenario_index]

    df.to_csv(f'{source_folder}/{sce_folder_name}/area_home_charging_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Home Area Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")

def create_charging_type_plots_home_charging(timedelta_index, source_folder, sce_folder_name,
                                            charging_type_all_day_vehicle_min_list_avg, charging_type_all_day_vehicle_min_list_max,
                                            charging_type_all_day_sums_min_list_avg, charging_type_all_day_sums_min_list_max,
                                            scenario_index, per_vehicle_limit, per_day_limit):
    """Create charging type-based grid power analysis plots for home charging scenarios"""
    
    # Define colors for each charging type
    type_colors = {
        'taxi_rank': '#2D71E6',
        'informal': '#32CD32',
        'infra': '#FF8C00',
        'home_charging': '#CB2D2D'
    }
    
    # Plot 1: Grid Power per Vehicle by Charging Type
    plt.figure(figsize=(8, 6))
    
    for charging_type in ['taxi_rank', 'informal', 'infra', 'home_charging']:
        if (charging_type in charging_type_all_day_vehicle_min_list_avg and 
            len(charging_type_all_day_vehicle_min_list_avg[charging_type]) > scenario_index):
            
            avg_values_type = charging_type_all_day_vehicle_min_list_avg[charging_type][scenario_index]
            # max_values_type = charging_type_all_day_vehicle_min_list_max[charging_type][scenario_index]
            
            plt.plot(timedelta_index, avg_values_type, 
                    label=f'{charging_type.replace("_", " ").title()} Avg', color=type_colors[charging_type])
            # plt.plot(timedelta_index, max_values_type, 
            #         label=f'{charging_type.replace("_", " ").title()} Max', color=type_colors[charging_type], linestyle='dotted')
    
    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_vehicle_limit)
    plt.xlabel('Time of Day', fontsize=18)
    plt.ylabel('Grid Power [kW]', fontsize=18)
    #plt.title('Grid Power per Vehicle by Charging Type')
    plt.legend(loc='upper right', fontsize=18)
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Vehicle.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()
    
    # Plot 2: Total Grid Power by Charging Type
    plt.figure(figsize=(8, 6))
    
    for charging_type in ['taxi_rank', 'informal', 'infra', 'home_charging']:
        if (charging_type in charging_type_all_day_sums_min_list_avg and 
            len(charging_type_all_day_sums_min_list_avg[charging_type]) > scenario_index):
            
            avg_values_sums = charging_type_all_day_sums_min_list_avg[charging_type][scenario_index]
            # max_values_sums = charging_type_all_day_sums_min_list_max[charging_type][scenario_index]
            
            plt.plot(timedelta_index, avg_values_sums, 
                    label=f'{charging_type.replace("_", " ").title()} Avg', color=type_colors[charging_type])
            # plt.plot(timedelta_index, max_values_sums, 
            #         label=f'{charging_type.replace("_", " ").title()} Max', color=type_colors[charging_type], linestyle='dotted')
    
    plt.xticks(rotation=45)
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.ylim(0, per_day_limit)
    plt.xlabel('Time of Day')
    plt.ylabel('Grid Power [kW]')
    plt.title('Total Grid Power by Charging Type')
    plt.legend(loc='upper left')
    plt.subplots_adjust(bottom=0.2)
    plt.tight_layout()
    
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Total.png'
    plt.savefig(save_path, bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Total.svg'
    plt.savefig(save_path, format='svg', bbox_inches='tight')
    save_path = source_folder + '/' + sce_folder_name + '/Grid_Power_Charging_Type_Total.pdf'
    plt.savefig(save_path, format='pdf', bbox_inches='tight')
    plt.close()

    df = pd.DataFrame({'Time': timedelta_index})

    for charging_type in ['taxi_rank', 'informal', 'infra', 'home_charging']:
        if charging_type in charging_type_all_day_vehicle_min_list_avg:
            df[f'{charging_type}_Vehicle_Avg'] = charging_type_all_day_vehicle_min_list_avg[charging_type][scenario_index]
        if charging_type in charging_type_all_day_sums_min_list_avg:
            df[f'{charging_type}_Total_Avg'] = charging_type_all_day_sums_min_list_avg[charging_type][scenario_index]

    df.to_csv(f'{source_folder}/{sce_folder_name}/charging_type_home_power_data.csv', index=False)

    # ---- Energy + Max calc ----
    print(f"\n=== Results for Home Type Power ===")
    for col in df.columns:
        if col.lower() in ["time", "timestamp"]:
            continue

        total_energy = df[col].sum() / 60.0   # kWh (since values are kW at 1-min steps)
        max_power = df[col].max()             # kW

        print(f"{col}: {total_energy:.2f} kWh, max = {max_power:.2f} kW")



####################################################################################################
################################## Home Charging = False ###########################################
################################ First: Minimum and Maximum ########################################
####################################################################################################

print('No Home Charging Scenarios')

cluster_summary = pd.read_csv(cluster_file_path)
sce_folders = glob.glob(os.path.join(source_folder, 'SCE*False'))

# Storage for overall results
all_day_vehicle_min = []
all_day_sums_min = []

# Storage for plotting functions
all_day_vehicle_min_list_avg = []
all_day_sums_min_list_avg = []
all_day_vehicle_min_list_max = []
all_day_sums_min_list_max = []

# Storage for area-based results - ADD THESE LINES
area_all_day_vehicle_min = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_vehicle_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_vehicle_min_list_max = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min_list_max = {area_id: [] for area_id in area_metadata.keys()}

# Update the storage variables for charging type results (replace the charging location ones):
charging_type_all_day_vehicle_min = {'taxi_rank': [], 'informal': [], 'infra': []}
charging_type_all_day_sums_min = {'taxi_rank': [], 'informal': [], 'infra': []}
charging_type_all_day_vehicle_min_list_avg = {'taxi_rank': [], 'informal': [], 'infra': []}
charging_type_all_day_sums_min_list_avg = {'taxi_rank': [], 'informal': [], 'infra': []}
charging_type_all_day_vehicle_min_list_max = {'taxi_rank': [], 'informal': [], 'infra': []}
charging_type_all_day_sums_min_list_max = {'taxi_rank': [], 'informal': [], 'infra': []}


# Storage for area-based results
area_results = {}
for area_id in area_metadata.keys():
    area_results[area_id] = {
        'all_day_vehicle_min': [],
        'all_day_sums_min': [],
        'all_day_vehicle_min_list_avg': [],
        'all_day_sums_min_list_avg': [],
        'all_day_vehicle_min_list_max': [],
        'all_day_sums_min_list_max': []
    }

# Storage for charging type results
charging_type_results = {}

n_iterations = 0

for sce_folder in sce_folders:

    n_iterations = n_iterations + 1

    day_subfolders = glob.glob(os.path.join(sce_folder, 'Day*'))
    sce_folder_name = os.path.basename(sce_folder)

    print(sce_folder_name)

    all_grid_vehicle_min = []
    all_grid_sums_min = []

    # Storage for charging locations (dynamic)
    charging_location_data = {}
    
    # Storage for area-based data
    area_grid_data = {area_id: {'vehicle': [], 'sums': []} for area_id in area_metadata.keys()}
    
    # Storage for charging location results - ADD THESE LINES
    charging_type_data = {'taxi_rank': {'vehicle': [], 'sums': []}, 
                     'informal': {'vehicle': [], 'sums': []}, 
                     'infra': {'vehicle': [], 'sums': []}}


    for day_subfolder in day_subfolders:

        # Find the last iteration subfolder
        iteration_subfolders = natsort.natsorted(glob.glob(os.path.join(day_subfolder, 'Iteration*')))
        last_iteration_folder = iteration_subfolders[-1]

        # Read the 'grid_power' file from each Day subfolder
        grid_power_file = os.path.join(last_iteration_folder, 'grid_power.csv')
        soc_file = os.path.join(last_iteration_folder, 'soc.csv')
        cf_file = os.path.join(last_iteration_folder, 'charging_variable.csv')
        area_location_file = os.path.join(last_iteration_folder, 'area_location.csv')

        # Perform your file-reading operations on grid_power_file here
        grid_power = pd.read_csv(grid_power_file)
        soc_data = pd.read_csv(soc_file)
        cf_data = pd.read_csv(cf_file)
        area_location = pd.read_csv(area_location_file)

        total_active_vehicles = (soc_data.iloc[-1] != 0).sum()

        # Get unique charging locations from charging_variable.csv
        unique_clusters = cf_data.values.flatten()
        unique_clusters = pd.Series(unique_clusters).dropna().unique()
        unique_clusters = sorted([int(x) for x in unique_clusters if 0 < int(x) != 999])  # Remove 0s and convert to int
        
        # Initialize charging location data for this day if not exists
        for cluster_num in unique_clusters:
            if cluster_num not in charging_location_data:
                charging_location_data[cluster_num] = {'vehicle': [], 'sums': []}
        
        #print(charging_location_data)
        #print(len(charging_location_data))

        ### SCENARIO 1: Overall grid power analysis
        grid_sums = grid_power.sum(axis=1)
        grid_sums = grid_sums / 1000
        grid_vehicle = grid_sums / total_active_vehicles
        all_grid_vehicle_min.append(grid_vehicle)
        all_grid_sums_min.append(grid_sums)

        ### SCENARIO 2: Area-based analysis
        for area_id in area_metadata.keys():
            area_mask = area_location.eq(area_id).astype(int)
            #print(area_id)
            #print(area_mask)
            grid_power_area = area_mask * grid_power
            grid_sums_area = grid_power_area.sum(axis=1) / 1000
            
            total_active_vehicles_area = len(grid_power_area.columns[(grid_power_area != 0).any()])
            if total_active_vehicles_area == 0:
                total_active_vehicles_area = 1

            #print(total_active_vehicles_area)
            
            grid_vehicle_area = grid_sums_area / total_active_vehicles_area
            area_grid_data[area_id]['vehicle'].append(grid_vehicle_area)
            area_grid_data[area_id]['sums'].append(grid_sums_area)
            

        ### SCENARIO 3: Charging type analysis using charging_variable.csv and cluster labels
        # Create masks for each charging type
        taxi_rank_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)
        informal_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)
        infra_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)

        for cluster_num in unique_clusters:
            # Get the cluster label from cluster_summary
            cluster_info = cluster_summary[cluster_summary['cluster_id'] == cluster_num]
            if not cluster_info.empty:
                cluster_label = cluster_info.iloc[0]['label'].lower()  # Convert to lowercase for comparison
                
                # Create mask for this specific cluster
                cluster_mask = cf_data.eq(cluster_num).astype(int)
                
                # Add to appropriate charging type mask
                if cluster_label == 'taxi_rank':
                    taxi_rank_mask += cluster_mask
                elif cluster_label == 'informal':
                    informal_mask += cluster_mask
                else:  # Everything else is 'infra'
                    infra_mask += cluster_mask

        # Process each charging type
        charging_types = {
            'taxi_rank': taxi_rank_mask,
            'informal': informal_mask,
            'infra': infra_mask
        }

        for charging_type, type_mask in charging_types.items():
            grid_power_type = type_mask * grid_power
            grid_sums_type = grid_power_type.sum(axis=1) / 1000
            
            total_active_vehicles_type = len(grid_power_type.columns[(grid_power_type != 0).any()])
            if total_active_vehicles_type == 0:
                total_active_vehicles_type = 1
            
            grid_vehicle_type = grid_sums_type / total_active_vehicles_type
            charging_type_data[charging_type]['vehicle'].append(grid_vehicle_type)
            charging_type_data[charging_type]['sums'].append(grid_sums_type)


    ### Process overall results
    # Per vehicle
    result_matrix_vehicle = pd.concat(all_grid_vehicle_min, axis=1)
    na_column_indices = result_matrix_vehicle.columns[result_matrix_vehicle.isna().any()]
    result_matrix_vehicle = result_matrix_vehicle.dropna(axis=1)
    
    max_values_array_vehicle = result_matrix_vehicle.max(axis=1).values
    min_values_array_vehicle = result_matrix_vehicle.min(axis=1).values
    avg_values_array_vehicle = result_matrix_vehicle.mean(axis=1).values
    max_day_array_vehicles = result_matrix_vehicle.max().values

    # Per day
    result_matrix_sums = pd.concat(all_grid_sums_min, axis=1)
    result_matrix_sums = result_matrix_sums.drop(na_column_indices, axis=1)
    
    max_values_array_sums = result_matrix_sums.max(axis=1).values
    min_values_array_sums = result_matrix_sums.min(axis=1).values
    avg_values_array_sums = result_matrix_sums.mean(axis=1).values
    max_day_array_sums = result_matrix_sums.max().values
    
    all_day_vehicle_min.append(max_day_array_vehicles)
    all_day_vehicle_min_list_avg.append(avg_values_array_vehicle)
    all_day_vehicle_min_list_max.append(max_values_array_vehicle)


    all_day_sums_min.append(max_day_array_sums)
    all_day_sums_min_list_avg.append(avg_values_array_sums)
    all_day_sums_min_list_max.append(max_values_array_sums)

    ### Process area-based results
    for area_id in area_metadata.keys():
        if len(area_grid_data[area_id]['vehicle']) > 0:
            # Per vehicle
            result_matrix_area_vehicle = pd.concat(area_grid_data[area_id]['vehicle'], axis=1)
            result_matrix_area_vehicle = result_matrix_area_vehicle.dropna(axis=1)
            
            if not result_matrix_area_vehicle.empty:
                max_values_area_vehicle = result_matrix_area_vehicle.max(axis=1).values
                min_values_area_vehicle = result_matrix_area_vehicle.min(axis=1).values
                avg_values_area_vehicle = result_matrix_area_vehicle.mean(axis=1).values
                max_day_area_vehicles = result_matrix_area_vehicle.max().values
                
                area_all_day_vehicle_min[area_id].append(max_day_area_vehicles)
                area_all_day_vehicle_min_list_avg[area_id].append(avg_values_area_vehicle)
                area_all_day_vehicle_min_list_max[area_id].append(max_values_area_vehicle)
        
        if len(area_grid_data[area_id]['sums']) > 0:
            # Per day
            result_matrix_area_sums = pd.concat(area_grid_data[area_id]['sums'], axis=1)
            result_matrix_area_sums = result_matrix_area_sums.dropna(axis=1)
            
            if not result_matrix_area_sums.empty:
                max_values_area_sums = result_matrix_area_sums.max(axis=1).values
                min_values_area_sums = result_matrix_area_sums.min(axis=1).values
                avg_values_area_sums = result_matrix_area_sums.mean(axis=1).values
                max_day_area_sums = result_matrix_area_sums.max().values
                
                area_all_day_sums_min[area_id].append(max_day_area_sums)
                area_all_day_sums_min_list_avg[area_id].append(avg_values_area_sums)
                area_all_day_sums_min_list_max[area_id].append(max_values_area_sums)

    ### Process charging type results
    for charging_type in ['taxi_rank', 'informal', 'infra']:
        if len(charging_type_data[charging_type]['vehicle']) > 0:
            # Per vehicle
            result_matrix_type_vehicle = pd.concat(charging_type_data[charging_type]['vehicle'], axis=1)
            result_matrix_type_vehicle = result_matrix_type_vehicle.dropna(axis=1)
            
            if not result_matrix_type_vehicle.empty:
                max_values_type_vehicle = result_matrix_type_vehicle.max(axis=1).values
                min_values_type_vehicle = result_matrix_type_vehicle.min(axis=1).values
                avg_values_type_vehicle = result_matrix_type_vehicle.mean(axis=1).values
                max_day_type_vehicles = result_matrix_type_vehicle.max().values
                
                charging_type_all_day_vehicle_min[charging_type].append(max_day_type_vehicles)
                charging_type_all_day_vehicle_min_list_avg[charging_type].append(avg_values_type_vehicle)
                charging_type_all_day_vehicle_min_list_max[charging_type].append(max_values_type_vehicle)
        
        if len(charging_type_data[charging_type]['sums']) > 0:
            # Per day
            result_matrix_type_sums = pd.concat(charging_type_data[charging_type]['sums'], axis=1)
            result_matrix_type_sums = result_matrix_type_sums.dropna(axis=1)
            
            if not result_matrix_type_sums.empty:
                max_values_type_sums = result_matrix_type_sums.max(axis=1).values
                min_values_type_sums = result_matrix_type_sums.min(axis=1).values
                avg_values_type_sums = result_matrix_type_sums.mean(axis=1).values
                max_day_type_sums = result_matrix_type_sums.max().values
                
                charging_type_all_day_sums_min[charging_type].append(max_day_type_sums)
                charging_type_all_day_sums_min_list_avg[charging_type].append(avg_values_type_sums)
                charging_type_all_day_sums_min_list_max[charging_type].append(max_values_type_sums)

    print('Saving Graphs')

    # Create all plots by calling the functions with required parameters
    create_overall_plots(timedelta_index, avg_values_array_vehicle, min_values_array_vehicle, 
                        max_values_array_vehicle, avg_values_array_sums, min_values_array_sums, 
                        max_values_array_sums, source_folder, sce_folder_name)
    
    create_area_plots(timedelta_index, area_grid_data, area_metadata, source_folder, sce_folder_name,
                     area_all_day_vehicle_min_list_avg, area_all_day_vehicle_min_list_max,
                     area_all_day_sums_min_list_avg, area_all_day_sums_min_list_max, n_iterations-1)
    
    create_charging_type_plots(timedelta_index, charging_type_data, source_folder, sce_folder_name,
                          charging_type_all_day_vehicle_min_list_avg, charging_type_all_day_vehicle_min_list_max,
                          charging_type_all_day_sums_min_list_avg, charging_type_all_day_sums_min_list_max, n_iterations-1)


    
        
####################################################################################################
################################## Home Charging = True ############################################
################################ Updated with New Graph Types ######################################
####################################################################################################

print('\n')
print('Home Charging Scenarios')

sce_folders = glob.glob(os.path.join(source_folder, 'SCE*True'))

# Storage for overall results
all_day_vehicle_min = []
all_day_sums_min = []

# Storage for cluster vs home charging split
all_day_vehicle_min_cluster = []
all_day_sums_min_cluster = []
all_day_vehicle_min_hc = []
all_day_sums_min_hc = []

# Storage for area-based results
area_all_day_vehicle_min = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_vehicle_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_vehicle_min_list_max = {area_id: [] for area_id in area_metadata.keys()}
area_all_day_sums_min_list_max = {area_id: [] for area_id in area_metadata.keys()}

# Storage for area-based cluster vs home charging split
area_cluster_all_day_vehicle_min = {area_id: [] for area_id in area_metadata.keys()}
area_cluster_all_day_sums_min = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_vehicle_min = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_sums_min = {area_id: [] for area_id in area_metadata.keys()}

# Storage for charging type results (cluster types + home charging)
charging_type_all_day_vehicle_min = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}
charging_type_all_day_sums_min = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}
charging_type_all_day_vehicle_min_list_avg = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}
charging_type_all_day_sums_min_list_avg = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}
charging_type_all_day_vehicle_min_list_max = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}
charging_type_all_day_sums_min_list_max = {'taxi_rank': [], 'informal': [], 'infra': [], 'home_charging': []}

# Storage for plotting functions - overall
all_day_vehicle_min_list_avg = []
all_day_sums_min_list_avg = []
all_day_vehicle_min_list_max = []
all_day_sums_min_list_max = []

# Storage for plotting functions - cluster vs home charging split
all_day_vehicle_min_list_cluster_avg = []
all_day_sums_min_list_cluster_avg = []
all_day_vehicle_min_list_cluster_max = []
all_day_sums_min_list_cluster_max = []
all_day_vehicle_min_list_hc_avg = []
all_day_sums_min_list_hc_avg = []
all_day_vehicle_min_list_hc_max = []
all_day_sums_min_list_hc_max = []

# Storage for area-based cluster vs home charging plotting
area_cluster_all_day_vehicle_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_cluster_all_day_sums_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_cluster_all_day_vehicle_min_list_max = {area_id: [] for area_id in area_metadata.keys()}
area_cluster_all_day_sums_min_list_max = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_vehicle_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_sums_min_list_avg = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_vehicle_min_list_max = {area_id: [] for area_id in area_metadata.keys()}
area_hc_all_day_sums_min_list_max = {area_id: [] for area_id in area_metadata.keys()}

n_iterations = 0

for sce_folder in sce_folders:

    n_iterations = n_iterations + 1

    day_subfolders = glob.glob(os.path.join(sce_folder, 'Day*'))
    sce_folder_name = os.path.basename(sce_folder)

    print(sce_folder_name)

    # Storage for this scenario iteration
    all_grid_vehicle_min = []
    all_grid_sums_min = []
    
    all_grid_vehicle_min_cluster = []
    all_grid_sums_min_cluster = []
    all_grid_vehicle_min_hc = []
    all_grid_sums_min_hc = []

    # Storage for area-based data
    area_grid_data = {area_id: {'vehicle': [], 'sums': []} for area_id in area_metadata.keys()}
    area_cluster_grid_data = {area_id: {'vehicle': [], 'sums': []} for area_id in area_metadata.keys()}
    area_hc_grid_data = {area_id: {'vehicle': [], 'sums': []} for area_id in area_metadata.keys()}
    
    # Storage for charging type data
    charging_type_data = {'taxi_rank': {'vehicle': [], 'sums': []}, 
                         'informal': {'vehicle': [], 'sums': []}, 
                         'infra': {'vehicle': [], 'sums': []},
                         'home_charging': {'vehicle': [], 'sums': []}}

    for day_subfolder in day_subfolders:

        # Find the last iteration subfolder
        iteration_subfolders = natsort.natsorted(glob.glob(os.path.join(day_subfolder, 'Iteration*')))
        last_iteration_folder = iteration_subfolders[-1]

        # Read the required files
        grid_power_file = os.path.join(last_iteration_folder, 'grid_power.csv')
        soc_file = os.path.join(last_iteration_folder, 'soc.csv')
        cf_file = os.path.join(last_iteration_folder, 'charging_variable.csv')
        area_location_file = os.path.join(last_iteration_folder, 'area_location.csv')

        grid_power = pd.read_csv(grid_power_file)
        soc_data = pd.read_csv(soc_file)
        cf_data = pd.read_csv(cf_file)
        area_location = pd.read_csv(area_location_file)

        total_active_vehicles = (soc_data.iloc[-1] != 0).sum()

        # Get unique clusters for charging type analysis
        unique_clusters = cf_data.values.flatten()
        unique_clusters = pd.Series(unique_clusters).dropna().unique()
        unique_clusters = sorted([int(x) for x in unique_clusters if int(x) > 0])  # Remove negatives and zeros

        ### 1. Overall grid power analysis
        grid_sums = grid_power.sum(axis=1) / 1000
        grid_vehicle = grid_sums / total_active_vehicles
        all_grid_vehicle_min.append(grid_vehicle)
        all_grid_sums_min.append(grid_sums)

        ### 2. Cluster vs Home Charging Split
        # All cluster charging (positive values in cf_data)
        cluster_mask = cf_data.gt(0).astype(int)
        grid_power_cluster = cluster_mask * grid_power
        grid_sums_cluster = grid_power_cluster.sum(axis=1) / 1000
        grid_vehicle_cluster = grid_sums_cluster / total_active_vehicles
        all_grid_vehicle_min_cluster.append(grid_vehicle_cluster)
        all_grid_sums_min_cluster.append(grid_sums_cluster)

        # Home charging (-1 values in cf_data)
        hc_mask = cf_data.eq(-1).astype(int)
        grid_power_hc = hc_mask * grid_power
        grid_sums_hc = grid_power_hc.sum(axis=1) / 1000
        grid_vehicle_hc = grid_sums_hc / total_active_vehicles
        all_grid_vehicle_min_hc.append(grid_vehicle_hc)
        all_grid_sums_min_hc.append(grid_sums_hc)

        ### 3. Area-based analysis
        for area_id in area_metadata.keys():
            area_mask = area_location.eq(area_id).astype(int)
            
            # Overall area power
            grid_power_area = area_mask * grid_power
            grid_sums_area = grid_power_area.sum(axis=1) / 1000
            total_active_vehicles_area = len(grid_power_area.columns[(grid_power_area != 0).any()])
            if total_active_vehicles_area == 0:
                total_active_vehicles_area = 1
            grid_vehicle_area = grid_sums_area / total_active_vehicles_area
            area_grid_data[area_id]['vehicle'].append(grid_vehicle_area)
            area_grid_data[area_id]['sums'].append(grid_sums_area)
            
            # Area cluster power
            grid_power_area_cluster = area_mask * cluster_mask * grid_power
            grid_sums_area_cluster = grid_power_area_cluster.sum(axis=1) / 1000
            total_active_vehicles_area_cluster = len(grid_power_area_cluster.columns[(grid_power_area_cluster != 0).any()])
            if total_active_vehicles_area_cluster == 0:
                total_active_vehicles_area_cluster = 1
            grid_vehicle_area_cluster = grid_sums_area_cluster / total_active_vehicles_area_cluster
            area_cluster_grid_data[area_id]['vehicle'].append(grid_vehicle_area_cluster)
            area_cluster_grid_data[area_id]['sums'].append(grid_sums_area_cluster)
            
            # Area home charging power
            grid_power_area_hc = area_mask * hc_mask * grid_power
            grid_sums_area_hc = grid_power_area_hc.sum(axis=1) / 1000
            total_active_vehicles_area_hc = len(grid_power_area_hc.columns[(grid_power_area_hc != 0).any()])
            if total_active_vehicles_area_hc == 0:
                total_active_vehicles_area_hc = 1
            grid_vehicle_area_hc = grid_sums_area_hc / total_active_vehicles_area_hc
            area_hc_grid_data[area_id]['vehicle'].append(grid_vehicle_area_hc)
            area_hc_grid_data[area_id]['sums'].append(grid_sums_area_hc)

        ### 4. Charging type analysis (cluster types + home charging)
        # Create masks for each charging type
        taxi_rank_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)
        informal_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)
        infra_mask = pd.DataFrame(0, index=cf_data.index, columns=cf_data.columns)

        for cluster_num in unique_clusters:
            cluster_info = cluster_summary[cluster_summary['cluster_id'] == cluster_num]
            if not cluster_info.empty:
                cluster_label = cluster_info.iloc[0]['label'].lower()
                cluster_mask_single = cf_data.eq(cluster_num).astype(int)
                
                if cluster_label == 'taxi_rank':
                    taxi_rank_mask += cluster_mask_single
                elif cluster_label == 'informal':
                    informal_mask += cluster_mask_single
                else:  # Everything else is 'infra'
                    infra_mask += cluster_mask_single

        # Process each charging type including home charging
        charging_types = {
            'taxi_rank': taxi_rank_mask,
            'informal': informal_mask,
            'infra': infra_mask,
            'home_charging': hc_mask
        }

        for charging_type, type_mask in charging_types.items():
            grid_power_type = type_mask * grid_power
            grid_sums_type = grid_power_type.sum(axis=1) / 1000
            
            total_active_vehicles_type = len(grid_power_type.columns[(grid_power_type != 0).any()])
            if total_active_vehicles_type == 0:
                total_active_vehicles_type = 1
            
            grid_vehicle_type = grid_sums_type / total_active_vehicles_type
            charging_type_data[charging_type]['vehicle'].append(grid_vehicle_type)
            charging_type_data[charging_type]['sums'].append(grid_sums_type)

    ### Process overall results
    # Overall
    result_matrix_vehicle = pd.concat(all_grid_vehicle_min, axis=1).dropna(axis=1)
    result_matrix_sums = pd.concat(all_grid_sums_min, axis=1).dropna(axis=1)
    
    na_column_indices = result_matrix_vehicle.columns[result_matrix_vehicle.isna().any()]
    
    max_values_array_vehicle = result_matrix_vehicle.max(axis=1).values
    min_values_array_vehicle = result_matrix_vehicle.min(axis=1).values
    avg_values_array_vehicle = result_matrix_vehicle.mean(axis=1).values
    max_day_array_vehicles = result_matrix_vehicle.max().values

    max_values_array_sums = result_matrix_sums.max(axis=1).values
    min_values_array_sums = result_matrix_sums.min(axis=1).values
    avg_values_array_sums = result_matrix_sums.mean(axis=1).values
    max_day_array_sums = result_matrix_sums.max().values
    
    all_day_vehicle_min.append(max_day_array_vehicles)
    all_day_sums_min.append(max_day_array_sums)
    all_day_vehicle_min_list_avg.append(avg_values_array_vehicle)
    all_day_vehicle_min_list_max.append(max_values_array_vehicle)
    all_day_sums_min_list_avg.append(avg_values_array_sums)
    all_day_sums_min_list_max.append(max_values_array_sums)

    # Cluster vs Home Charging Split
    result_matrix_vehicle_cluster = pd.concat(all_grid_vehicle_min_cluster, axis=1).dropna(axis=1)
    result_matrix_sums_cluster = pd.concat(all_grid_sums_min_cluster, axis=1).dropna(axis=1)
    result_matrix_vehicle_hc = pd.concat(all_grid_vehicle_min_hc, axis=1).dropna(axis=1)
    result_matrix_sums_hc = pd.concat(all_grid_sums_min_hc, axis=1).dropna(axis=1)
    
    max_values_array_vehicle_cluster = result_matrix_vehicle_cluster.max(axis=1).values
    min_values_array_vehicle_cluster = result_matrix_vehicle_cluster.min(axis=1).values
    avg_values_array_vehicle_cluster = result_matrix_vehicle_cluster.mean(axis=1).values
    max_day_array_vehicles_cluster = result_matrix_vehicle_cluster.max().values

    max_values_array_sums_cluster = result_matrix_sums_cluster.max(axis=1).values
    min_values_array_sums_cluster = result_matrix_sums_cluster.min(axis=1).values
    avg_values_array_sums_cluster = result_matrix_sums_cluster.mean(axis=1).values
    max_day_array_sums_cluster = result_matrix_sums_cluster.max().values

    max_values_array_vehicle_hc = result_matrix_vehicle_hc.max(axis=1).values
    min_values_array_vehicle_hc = result_matrix_vehicle_hc.min(axis=1).values
    avg_values_array_vehicle_hc = result_matrix_vehicle_hc.mean(axis=1).values
    max_day_array_vehicles_hc = result_matrix_vehicle_hc.max().values

    max_values_array_sums_hc = result_matrix_sums_hc.max(axis=1).values
    min_values_array_sums_hc = result_matrix_sums_hc.min(axis=1).values
    avg_values_array_sums_hc = result_matrix_sums_hc.mean(axis=1).values
    max_day_array_sums_hc = result_matrix_sums_hc.max().values

    all_day_vehicle_min_cluster.append(max_day_array_vehicles_cluster)
    all_day_sums_min_cluster.append(max_day_array_sums_cluster)
    all_day_vehicle_min_hc.append(max_day_array_vehicles_hc)
    all_day_sums_min_hc.append(max_day_array_sums_hc)
    
    all_day_vehicle_min_list_cluster_avg.append(avg_values_array_vehicle_cluster)
    all_day_vehicle_min_list_cluster_max.append(max_values_array_vehicle_cluster)
    all_day_sums_min_list_cluster_avg.append(avg_values_array_sums_cluster)
    all_day_sums_min_list_cluster_max.append(max_values_array_sums_cluster)
    
    all_day_vehicle_min_list_hc_avg.append(avg_values_array_vehicle_hc)
    all_day_vehicle_min_list_hc_max.append(max_values_array_vehicle_hc)
    all_day_sums_min_list_hc_avg.append(avg_values_array_sums_hc)
    all_day_sums_min_list_hc_max.append(max_values_array_sums_hc)

    ### Process area-based results
    for area_id in area_metadata.keys():
        # Overall area results
        if len(area_grid_data[area_id]['vehicle']) > 0:
            result_matrix_area_vehicle = pd.concat(area_grid_data[area_id]['vehicle'], axis=1).dropna(axis=1)
            if not result_matrix_area_vehicle.empty:
                max_values_area_vehicle = result_matrix_area_vehicle.max(axis=1).values
                min_values_area_vehicle = result_matrix_area_vehicle.min(axis=1).values
                avg_values_area_vehicle = result_matrix_area_vehicle.mean(axis=1).values
                max_day_area_vehicles = result_matrix_area_vehicle.max().values
                
                area_all_day_vehicle_min[area_id].append(max_day_area_vehicles)
                area_all_day_vehicle_min_list_avg[area_id].append(avg_values_area_vehicle)
                area_all_day_vehicle_min_list_max[area_id].append(max_values_area_vehicle)
        
        if len(area_grid_data[area_id]['sums']) > 0:
            result_matrix_area_sums = pd.concat(area_grid_data[area_id]['sums'], axis=1).dropna(axis=1)
            if not result_matrix_area_sums.empty:
                max_values_area_sums = result_matrix_area_sums.max(axis=1).values
                min_values_area_sums = result_matrix_area_sums.min(axis=1).values
                avg_values_area_sums = result_matrix_area_sums.mean(axis=1).values
                max_day_area_sums = result_matrix_area_sums.max().values
                
                area_all_day_sums_min[area_id].append(max_day_area_sums)
                area_all_day_sums_min_list_avg[area_id].append(avg_values_area_sums)
                area_all_day_sums_min_list_max[area_id].append(max_values_area_sums)

        # Area cluster results
        if len(area_cluster_grid_data[area_id]['vehicle']) > 0:
            result_matrix_area_cluster_vehicle = pd.concat(area_cluster_grid_data[area_id]['vehicle'], axis=1).dropna(axis=1)
            if not result_matrix_area_cluster_vehicle.empty:
                max_values_area_cluster_vehicle = result_matrix_area_cluster_vehicle.max(axis=1).values
                min_values_area_cluster_vehicle = result_matrix_area_cluster_vehicle.min(axis=1).values
                avg_values_area_cluster_vehicle = result_matrix_area_cluster_vehicle.mean(axis=1).values
                max_day_area_cluster_vehicles = result_matrix_area_cluster_vehicle.max().values
                
                area_cluster_all_day_vehicle_min[area_id].append(max_day_area_cluster_vehicles)
                area_cluster_all_day_vehicle_min_list_avg[area_id].append(avg_values_area_cluster_vehicle)
                area_cluster_all_day_vehicle_min_list_max[area_id].append(max_values_area_cluster_vehicle)
        
        if len(area_cluster_grid_data[area_id]['sums']) > 0:
            result_matrix_area_cluster_sums = pd.concat(area_cluster_grid_data[area_id]['sums'], axis=1).dropna(axis=1)
            if not result_matrix_area_cluster_sums.empty:
                max_values_area_cluster_sums = result_matrix_area_cluster_sums.max(axis=1).values
                min_values_area_cluster_sums = result_matrix_area_cluster_sums.min(axis=1).values
                avg_values_area_cluster_sums = result_matrix_area_cluster_sums.mean(axis=1).values
                max_day_area_cluster_sums = result_matrix_area_cluster_sums.max().values
                
                area_cluster_all_day_sums_min[area_id].append(max_day_area_cluster_sums)
                area_cluster_all_day_sums_min_list_avg[area_id].append(avg_values_area_cluster_sums)
                area_cluster_all_day_sums_min_list_max[area_id].append(max_values_area_cluster_sums)

        # Area home charging results
        if len(area_hc_grid_data[area_id]['vehicle']) > 0:
            result_matrix_area_hc_vehicle = pd.concat(area_hc_grid_data[area_id]['vehicle'], axis=1).dropna(axis=1)
            if not result_matrix_area_hc_vehicle.empty:
                max_values_area_hc_vehicle = result_matrix_area_hc_vehicle.max(axis=1).values
                min_values_area_hc_vehicle = result_matrix_area_hc_vehicle.min(axis=1).values
                avg_values_area_hc_vehicle = result_matrix_area_hc_vehicle.mean(axis=1).values
                max_day_area_hc_vehicles = result_matrix_area_hc_vehicle.max().values
                
                area_hc_all_day_vehicle_min[area_id].append(max_day_area_hc_vehicles)
                area_hc_all_day_vehicle_min_list_avg[area_id].append(avg_values_area_hc_vehicle)
                area_hc_all_day_vehicle_min_list_max[area_id].append(max_values_area_hc_vehicle)
        
        if len(area_hc_grid_data[area_id]['sums']) > 0:
            result_matrix_area_hc_sums = pd.concat(area_hc_grid_data[area_id]['sums'], axis=1).dropna(axis=1)
            if not result_matrix_area_hc_sums.empty:
                max_values_area_hc_sums = result_matrix_area_hc_sums.max(axis=1).values
                min_values_area_hc_sums = result_matrix_area_hc_sums.min(axis=1).values
                avg_values_area_hc_sums = result_matrix_area_hc_sums.mean(axis=1).values
                max_day_area_hc_sums = result_matrix_area_hc_sums.max().values
                
                area_hc_all_day_sums_min[area_id].append(max_day_area_hc_sums)
                area_hc_all_day_sums_min_list_avg[area_id].append(avg_values_area_hc_sums)
                area_hc_all_day_sums_min_list_max[area_id].append(max_values_area_hc_sums)

    ### Process charging type results
    for charging_type in ['taxi_rank', 'informal', 'infra', 'home_charging']:
        if len(charging_type_data[charging_type]['vehicle']) > 0:
            result_matrix_type_vehicle = pd.concat(charging_type_data[charging_type]['vehicle'], axis=1).dropna(axis=1)
            if not result_matrix_type_vehicle.empty:
                max_values_type_vehicle = result_matrix_type_vehicle.max(axis=1).values
                min_values_type_vehicle = result_matrix_type_vehicle.min(axis=1).values
                avg_values_type_vehicle = result_matrix_type_vehicle.mean(axis=1).values
                max_day_type_vehicles = result_matrix_type_vehicle.max().values
                
                charging_type_all_day_vehicle_min[charging_type].append(max_day_type_vehicles)
                charging_type_all_day_vehicle_min_list_avg[charging_type].append(avg_values_type_vehicle)
                charging_type_all_day_vehicle_min_list_max[charging_type].append(max_values_type_vehicle)
        
        if len(charging_type_data[charging_type]['sums']) > 0:
            result_matrix_type_sums = pd.concat(charging_type_data[charging_type]['sums'], axis=1).dropna(axis=1)
            if not result_matrix_type_sums.empty:
                max_values_type_sums = result_matrix_type_sums.max(axis=1).values
                min_values_type_sums = result_matrix_type_sums.min(axis=1).values
                avg_values_type_sums = result_matrix_type_sums.mean(axis=1).values
                max_day_type_sums = result_matrix_type_sums.max().values
                
                charging_type_all_day_sums_min[charging_type].append(max_day_type_sums)
                charging_type_all_day_sums_min_list_avg[charging_type].append(avg_values_type_sums)
                charging_type_all_day_sums_min_list_max[charging_type].append(max_values_type_sums)

    print('Saving Graphs')

    ### Graph 1: Overall Grid Power
    create_overall_plots(timedelta_index, avg_values_array_vehicle, min_values_array_vehicle, 
                        max_values_array_vehicle, avg_values_array_sums, min_values_array_sums, 
                        max_values_array_sums, source_folder, sce_folder_name)

    ### Graph 2: Cluster vs Home Charging Split
    create_cluster_vs_home_plots(timedelta_index, avg_values_array_vehicle_cluster, min_values_array_vehicle_cluster,
                                max_values_array_vehicle_cluster, avg_values_array_sums_cluster, min_values_array_sums_cluster,
                                max_values_array_sums_cluster, avg_values_array_vehicle_hc, min_values_array_vehicle_hc,
                                max_values_array_vehicle_hc, avg_values_array_sums_hc, min_values_array_sums_hc,
                                max_values_array_sums_hc, source_folder, sce_folder_name, per_vehicle_limit, per_day_limit)

    ### Graph 3: Area-based Graphs
    create_area_plots_home_charging(timedelta_index, area_metadata, source_folder, sce_folder_name,
                                   area_all_day_vehicle_min_list_avg, area_all_day_vehicle_min_list_max,
                                   area_all_day_sums_min_list_avg, area_all_day_sums_min_list_max,
                                   area_cluster_all_day_vehicle_min_list_avg, area_cluster_all_day_vehicle_min_list_max,
                                   area_cluster_all_day_sums_min_list_avg, area_cluster_all_day_sums_min_list_max,
                                   area_hc_all_day_vehicle_min_list_avg, area_hc_all_day_vehicle_min_list_max,
                                   area_hc_all_day_sums_min_list_avg, area_hc_all_day_sums_min_list_max,
                                   n_iterations - 1, per_vehicle_limit, per_day_limit)

    ### Graph 4: Charging Type Graphs (Cluster Types + Home Charging)
    create_charging_type_plots_home_charging(timedelta_index, source_folder, sce_folder_name,
                                            charging_type_all_day_vehicle_min_list_avg, charging_type_all_day_vehicle_min_list_max,
                                            charging_type_all_day_sums_min_list_avg, charging_type_all_day_sums_min_list_max,
                                            n_iterations - 1, per_vehicle_limit, per_day_limit)

print('\nCompleted Home Charging Scenarios Analysis')
