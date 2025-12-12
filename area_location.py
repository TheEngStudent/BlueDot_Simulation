import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from tqdm import tqdm
import re
from collections import Counter

def process_vehicle_data_and_create_plots():
    """
    Process vehicle data to create area plots and count cluster labels
    """
    
    # Configuration
    source_folder = 'D:/Masters/Simulations/Simulation_5/Usable_Data/'
    cluster_file_path = 'D:/Masters/Simulations/Simulation_5/Usable_Data/cluster_summary_edited.csv'

    # Area metadata - Added area 0 with grey color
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
    
    # Read cluster data and count labels
    print("Reading cluster data...")
    try:
        cluster_data = pd.read_csv(cluster_file_path)
        print("Cluster data loaded successfully!")
        
        # Count different cluster labels (assuming there's a column with cluster labels)
        # You may need to adjust the column name based on your actual cluster file structure
        cluster_columns = cluster_data.columns.tolist()
        print(f"Cluster file columns: {cluster_columns}")
        
        # Count unique values in each column that might contain cluster labels
        for col in cluster_columns:
            if cluster_data[col].dtype in ['object', 'int64', 'float64']:
                unique_values = cluster_data[col].value_counts()
                print(f"\nCounts for column '{col}':")
                print(unique_values)
                
    except FileNotFoundError:
        print(f"Cluster file not found at: {cluster_file_path}")
        return
    
    # Find all vehicle_day_final.csv files
    print(f"\nSearching for vehicle_day_final.csv files in: {source_folder}")
    
    vehicle_files = []
    for root, dirs, files in os.walk(source_folder):
        for file in files:
            if file == 'vehicle_day_final.csv':
                vehicle_files.append(os.path.join(root, file))
    
    print(f"Found {len(vehicle_files)} vehicle_day_final.csv files")
    
    if len(vehicle_files) == 0:
        print("No vehicle_day_final.csv files found!")
        return
    
    # Initialize data structures for area plot
    all_area_data = []
    time_bins = np.arange(0, 1440, 1)  # 1440 minutes in a day, 1-minute bins
    
    # Process each vehicle file
    print("Processing vehicle files...")
    for file_path in tqdm(vehicle_files, desc="Processing vehicle files"):
        try:
            # Read vehicle data
            vehicle_day = pd.read_csv(file_path)
            
            # Check if required columns exist
            if 'Area_Location' not in vehicle_day.columns:
                print(f"Warning: 'Area_Location' column not found in {file_path}")
                continue
            
            if 'Time_of_Day' not in vehicle_day.columns:
                print(f"Warning: 'Time_of_Day' column not found in {file_path}")
                continue
            
            # Convert Time_of_Day to minutes if it's not already
            if vehicle_day['Time_of_Day'].dtype == 'object':
                try:
                    vehicle_day['Time_of_Day'] = pd.to_datetime(vehicle_day['Time_of_Day'])
                    vehicle_day['Time_Minutes'] = vehicle_day['Time_of_Day'].dt.hour * 60 + vehicle_day['Time_of_Day'].dt.minute
                except:
                    print(f"Warning: Could not convert Time_of_Day in {file_path}")
                    continue
            else:
                vehicle_day['Time_Minutes'] = vehicle_day['Time_of_Day']
            
            # Extract vehicle ID from path
            match = re.search(r'Vehicle_(\d+)_\d+', file_path)
            vehicle_id = int(match.group(1)) if match else len(all_area_data)
            
            # Store data for this vehicle
            vehicle_data = {
                'vehicle_id': vehicle_id,
                'time_minutes': vehicle_day['Time_Minutes'].values,
                'area_locations': vehicle_day['Area_Location'].values
            }
            all_area_data.append(vehicle_data)
            
        except Exception as e:
            print(f"Error processing {file_path}: {str(e)}")
            continue
    
    if not all_area_data:
        print("No valid vehicle data found!")
        return
    
    print("Creating area plot...")

    # Debug: Print unique areas found in data
    all_unique_areas = set()
    for data in all_area_data:
        all_unique_areas.update(data['area_locations'])
    print(f"Debug: All unique areas found in data: {sorted(all_unique_areas)}")

    # Convert area values to integers and filter valid areas
    all_areas = []
    for data in all_area_data:
        for area in data['area_locations']:
            try:
                area_int = int(area)
                if area_int in area_metadata:
                    all_areas.append(area_int)
            except (ValueError, TypeError):
                print(f"Warning: Invalid area value found: {area}")
                continue
    
    all_areas = sorted(set(all_areas))
    print(f"Found {len(all_areas)} unique area locations: {all_areas}")

    if not all_areas:
        print("No valid area locations found! Check your data format.")
        return

    time_bins = np.arange(0, 1440, 1)
    time_area_matrix = np.zeros((len(time_bins), len(all_areas)))

    # Map area to index for faster lookup
    area_to_idx = {area: i for i, area in enumerate(all_areas)}

    # Fill the matrix - optimized version
    print("Filling time-area matrix...")
    
    # Combine all vehicle data into one large DataFrame for faster processing
    all_data_list = []
    for i, vehicle_data in enumerate(tqdm(all_area_data, desc="Combining vehicle data")):
        df = pd.DataFrame({
            'time': vehicle_data['time_minutes'],
            'area': vehicle_data['area_locations'],
            'vehicle_id': vehicle_data['vehicle_id']
        }).dropna()
        all_data_list.append(df)
    
    # Concatenate all data at once
    print("Concatenating all vehicle data...")
    combined_df = pd.concat(all_data_list, ignore_index=True)
    
    # Convert area to int and filter valid data
    print("Processing combined data...")
    combined_df['area'] = combined_df['area'].astype(int)
    combined_df['time'] = combined_df['time'].astype(int)
    
    # Filter valid areas and times
    combined_df = combined_df[
        (combined_df['area'].isin(all_areas)) & 
        (combined_df['time'] >= 0) & 
        (combined_df['time'] < 1440)
    ]
    
    # Group by time and area to get counts
    print("Grouping data by time and area...")
    grouped = combined_df.groupby(['time', 'area']).size().reset_index(name='count')
    
    # Fill the matrix efficiently
    print("Filling matrix with grouped data...")
    for _, row in tqdm(grouped.iterrows(), total=len(grouped), desc="Filling matrix"):
        time_idx = int(row['time'])
        area_idx = area_to_idx[row['area']]
        time_area_matrix[time_idx, area_idx] = row['count']

    # Prepare color list and labels
    colors = [area_metadata[area]['color'] for area in all_areas]
    area_labels = [area_metadata[area]['name'] for area in all_areas]

    # If you want the plot to visually start at 04:00, reorder the data properly
    # instead of using np.roll() which creates artificial wrap-around
    if True:  # Set to True if you want 04:00 to appear at the left edge
        shift_minutes = 240
        
        # Properly reorder the data: 04:00-23:59 followed by 00:00-03:59
        reordered_matrix = np.vstack([
            time_area_matrix[shift_minutes:, :],  # 04:00 to 23:59
            time_area_matrix[:shift_minutes, :]   # 00:00 to 03:59
        ])
        
        # Create corresponding time bins
        reordered_time_bins = np.concatenate([
            np.arange(shift_minutes, 1440),  # 240 to 1439
            np.arange(0, shift_minutes) + 1440  # 1440 to 1679 (represents next day 00:00-03:59)
        ])
        
        plt.figure(figsize=(15, 10))
        plt.stackplot(reordered_time_bins, *reordered_matrix.T, labels=area_labels, colors=colors, alpha=0.7)
        
        # Set x-axis labels
        tick_positions = []
        time_labels = []
        
        # From 04:00 to 23:59
        for i in range(240, 1440, 120):
            tick_positions.append(i)
            time_labels.append(f'{i // 60:02d}:{i % 60:02d}')
        
        # From 00:00 to 03:59 (shown as next day)
        for i in range(0, 240, 120):
            tick_positions.append(i + 1440)
            time_labels.append(f'{i // 60:02d}:{i % 60:02d}')
        
        plt.xticks(tick_positions, time_labels, rotation=45)
        
    else:
        # Plot without any shifting - standard 00:00 to 23:59 view
        plt.figure(figsize=(15, 10))
        plt.stackplot(time_bins, *time_area_matrix.T, labels=area_labels, colors=colors, alpha=0.7)
        
        # Set x-axis labels - every 2 hours
        tick_positions = range(0, 1440, 120)
        time_labels = [f'{pos // 60:02d}:{pos % 60:02d}' for pos in tick_positions]
        plt.xticks(tick_positions, time_labels, rotation=45)

    plt.xlabel('Time of Day', fontsize = 14)
    plt.ylabel('Number of Vehicle-days', fontsize = 14)
    #plt.title('Vehicle-day Distribution Across Areas')
    plt.legend(loc='lower center', bbox_to_anchor=(0.5, 1.02), ncol=3, fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    # Save in multiple formats
    for ext in ['png', 'svg', 'pdf']:
        plot_save_path = os.path.join(source_folder, f'vehicle_area_distribution.{ext}')
        plt.savefig(plot_save_path, dpi=300, bbox_inches='tight')
        print(f"Plot saved to: {plot_save_path}")
    
    # Summary
    print("\n=== SUMMARY STATISTICS ===")
    print(f"Total vehicles processed: {len(all_area_data)}")
    print(f"Unique areas found: {len(all_areas)}")
    print(f"Area locations: {[area_metadata[area]['name'] for area in all_areas]}")

    area_totals = np.sum(time_area_matrix, axis=0)
    print("\nTotal vehicle-minutes per area:")
    for area, total in zip(all_areas, area_totals):
        print(f"  {area_metadata[area]['name']}: {total:.0f} vehicle-minutes")

    print("\nPeak times for each area:")
    for i, area in enumerate(all_areas):
        peak_time_idx = np.argmax(time_area_matrix[:, i])
        peak_time = f"{peak_time_idx//60:02d}:{peak_time_idx%60:02d}"
        peak_count = time_area_matrix[peak_time_idx, i]
        print(f"  {area_metadata[area]['name']}: Peak at {peak_time} with {peak_count:.0f} vehicles")

    plt.show()

if __name__ == "__main__":
    process_vehicle_data_and_create_plots()