import shutil
import os
from pathlib import Path
from datetime import datetime
from datetime import timedelta
from tqdm import tqdm
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

vehicle_efficiency = 0.342 #kWh/km

### Box coordinates - Bellville Taxi Rank
boundary_box = [
    (-33.542808, 18.260032),  
    (-34.352314, 19.642493),       
    (-33.542808, 19.642493),      
    (-34.352314, 18.260032)       
]

def is_within_boundary(lat, lon, boundary_box):
    """Check if a lat/lon point is within the boundary box"""
    # Extract boundary coordinates
    min_lat = min(boundary_box[0][0], boundary_box[1][0])
    max_lat = max(boundary_box[0][0], boundary_box[1][0])
    min_lon = min(boundary_box[0][1], boundary_box[1][1])
    max_lon = max(boundary_box[0][1], boundary_box[1][1])
    
    return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon

def check_vehicle_within_boundary(csv_file_path, boundary_box):
    """Check if all vehicle positions in the CSV are within the boundary box"""
    try:
        df = pd.read_csv(csv_file_path)
        
        # Find latitude and longitude columns (case-insensitive)
        lat_cols = [col for col in df.columns if 'lat' in col.lower()]
        lon_cols = [col for col in df.columns if 'lon' in col.lower() or 'lng' in col.lower()]
        
        if not lat_cols or not lon_cols:
            print(f"Warning: No lat/lon columns found in {csv_file_path}")
            return True  # If no coordinates, assume it's within boundary
        
        lat_col = lat_cols[0]
        lon_col = lon_cols[0]
        
        # Check if any position is outside the boundary
        for _, row in df.iterrows():
            lat = row[lat_col]
            lon = row[lon_col]
            
            # Skip NaN values
            if pd.isna(lat) or pd.isna(lon):
                continue
                
            if not is_within_boundary(lat, lon, boundary_box):
                return False
        
        return True
        
    except Exception as e:
        print(f"Error checking boundary for {csv_file_path}: {str(e)}")
        return True  # If error, assume it's within boundary

def get_day_from_date_folder(date_folder_name):
    """Extract day number from date folder name (YYYY-MM-DD format)"""
    try:
        date_obj = datetime.strptime(date_folder_name, '%Y-%m-%d')
        return f"{date_obj.day:02d}"  # Format with leading zero if needed
    except ValueError:
        print(f"Warning: Could not parse date from folder name: {date_folder_name}")
        return "01"  # Default fallback

def count_total_date_folders(input_base):
    """Count total number of date folders in the inputs directory"""
    total_date_folders = 0
    
    for vehicle_folder in input_base.iterdir():
        if not vehicle_folder.is_dir() or not vehicle_folder.name.startswith("Vehicle_"):
            continue
        
        date_folders = [d for d in vehicle_folder.iterdir() if d.is_dir()]
        total_date_folders += len(date_folders)
    
    return total_date_folders

def count_minutes(column_stop, minutes):
    empty_stop = np.empty_like(column_stop)
    first_true_flag = 1
    counter_true = 0

    ### Check if vehicle has stopped for more than the specified number of minutes
    for j in range(0, len(column_stop) - 1):

        ### Counts the number of true values starting at the specific index 
        if column_stop[j] == True:
            if first_true_flag == 1:
                current_index = j
                first_true_flag = 0
            elif first_true_flag == 0:
                counter_true = counter_true + 1

        ### If false, stop is automatically false
        if column_stop[j] == False:
            empty_stop[j] = False
            counter_true = 0

        if column_stop[j] != column_stop[j + 1]:
            first_true_flag = 1
            if counter_true >= minutes:  # Changed here: use minutes directly
                for m in range(current_index, current_index + counter_true + 1):
                    empty_stop[m] = True
                counter_true = 0
            elif counter_true < minutes and column_stop[j + 1] == False:
                for g in range(current_index, current_index + counter_true + 1):
                    empty_stop[g] = False
                counter_true = 0

    else:
        if counter_true >= minutes:
            for m in range(current_index, current_index + counter_true + 2):
                empty_stop[m] = True

    return empty_stop

def format_seconds(x, _):
    return str(timedelta(seconds=int(x)))[:-3]

def plot_start_end_times(start_times, end_times):

    def time_to_seconds(t):
        return t.hour * 3600 + t.minute * 60 + t.second
    

    # Convert time objects to seconds since midnight
    start_seconds = [time_to_seconds(t) for t in start_times]
    end_seconds = [time_to_seconds(t) for t in end_times]

    # Plotting the histogram
    plt.figure(figsize=(10, 6))
    plt.hist(start_seconds, bins=24, color='skyblue', edgecolor='black')
    plt.hist(end_seconds, bins=24, color='salmon', edgecolor='black')
    plt.xlabel('Time of Day')
    plt.ylabel('Number of Files')
    plt.title('Distribution of Data Duration per File')
    plt.grid(True)

    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_seconds))

    # Save to Usable_Data
    histogram_path = os.path.join(Path(r"D:\Masters\Simulations\Simulation_5\Usable_Data"), 'duration_histogram.png')
    plt.savefig(histogram_path)
    plt.close()

def resample_csv_to_minutes(csv_file_path, output_file_path, start_times, end_times):
    """
    Resample CSV data to minute intervals with specific aggregation rules:
    - Latitude/Longitude: Use last value in each minute
    - Distance: Sum all values in each minute
    - Speed: Sum all values in each minute
    - Timestamp: Change to Time_of_Day with minute resolution
    """
    try:
        # Read the CSV file
        df = pd.read_csv(csv_file_path)
        
        
        # Find timestamp column (could be various names)
        timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'timestamp' in col.lower()]
        if not timestamp_cols:
            print(f"Warning: No timestamp column found in {csv_file_path}")
            return False
        
        timestamp_col = timestamp_cols[0]  # Use the first timestamp column found
        
        # Convert timestamp to datetime
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        
        # Set timestamp as index for resampling
        df.set_index(timestamp_col, inplace=True)
        
        # Define aggregation rules
        agg_rules = {}
        
        # Find relevant columns (case-insensitive)
        lat_cols = [col for col in df.columns if 'lat' in col.lower()]
        lon_cols = [col for col in df.columns if 'lon' in col.lower() or 'lng' in col.lower()]
        dist_cols = [col for col in df.columns if 'dist' in col.lower()]
        speed_cols = [col for col in df.columns if 'speed' in col.lower() or 'velocity' in col.lower()]
        
        # Add aggregation rules for each column type
        for col in lat_cols + lon_cols:
            agg_rules[col] = 'last'  # Use last value in minute
        
        for col in dist_cols + speed_cols:
            agg_rules[col] = 'sum'  # Sum all values in minute
        
        if not agg_rules:
            print(f"Warning: No relevant columns found in {csv_file_path}")
            return False
        
        # Resample to minute intervals
        df_resampled = df.resample('min').agg(agg_rules)  # 'min' means minute frequency
        
        # Forward fill latitude and longitude values for missing minutes
        lat_lon_cols = []
        for col in df_resampled.columns:
            if any(x in col.lower() for x in ['lat', 'lon', 'lng']):
                lat_lon_cols.append(col)
        
        # Forward fill only the lat/lon columns
        df_resampled[lat_lon_cols] = df_resampled[lat_lon_cols].ffill()
        
        # Fill distance and speed NaN values with 0 (they should already be 0 from sum aggregation, but just to be sure)
        dist_speed_cols = []
        for col in df_resampled.columns:
            if any(x in col.lower() for x in ['dist', 'speed', 'velocity']):
                dist_speed_cols.append(col)
        
        df_resampled[dist_speed_cols] = df_resampled[dist_speed_cols].fillna(0)
        
        # Remove rows where all values are NaN (no data in that minute)
        # But keep rows that have forward-filled lat/lon data
        df_resampled = df_resampled.dropna(subset=lat_lon_cols, how='all')
        
        # Reset index to make timestamp a column again
        df_resampled.reset_index(inplace=True)
        
        # Rename timestamp column to Time_of_Day
        df_resampled.rename(columns={timestamp_col: 'Time_of_Day'}, inplace=True)
        
        # Keep only the specified columns (Time_of_Day, lat, lon, distance, speed)
        final_columns = ['Time_of_Day']
        for col in df_resampled.columns:
            if col != 'Time_of_Day' and (
                any(x in col.lower() for x in ['lat', 'lon', 'lng', 'dist', 'speed', 'velocity'])
            ):
                final_columns.append(col)
        
        df_final = df_resampled[final_columns]
        
        # Capitalize first letter of column names
        df_final.columns = [col.capitalize() for col in df_final.columns]
        
        # Fill missing data from 4:00 AM to first vehicle entry
        if not df_final.empty:
            # Get the date of the first entry
            first_timestamp = df_final['Time_of_day'].iloc[0]
            date_part = first_timestamp.date()
            
            start_times.append(first_timestamp.time())

            # Create 4:00 AM timestamp for the same date  
            start_time = pd.Timestamp.combine(date_part, pd.Timestamp('04:00:00').time())
            
            # Only add missing entries if first entry is after 4:00 AM
            if first_timestamp > start_time:
                # Find lat/lon column names
                lat_cols = [col for col in df_final.columns if 'lat' in col.lower()]
                lon_cols = [col for col in df_final.columns if 'lon' in col.lower() or 'lng' in col.lower()]
                
                # Get first row values for lat/lon
                first_lat = df_final[lat_cols[0]].iloc[0] if lat_cols else 0
                first_lon = df_final[lon_cols[0]].iloc[0] if lon_cols else 0
                
                # Create time range from 4:00 AM to first entry (exclusive)
                time_range = pd.date_range(start=start_time, end=first_timestamp, freq='min', inclusive='left')
                
                # Create DataFrame for missing entries
                missing_data = []
                for timestamp in time_range:
                    row_data = {'Time_of_day': timestamp}
                    
                    # Add lat/lon columns with first entry values
                    for col in df_final.columns:
                        if 'lat' in col.lower():
                            row_data[col] = first_lat
                        elif 'lon' in col.lower() or 'lng' in col.lower():
                            row_data[col] = first_lon
                        elif 'dist' in col.lower() or 'speed' in col.lower() or 'velocity' in col.lower():
                            row_data[col] = 0

                    missing_data.append(row_data)
                
                # Create DataFrame and concatenate
                if missing_data:
                    missing_df = pd.DataFrame(missing_data)
                    df_final = pd.concat([missing_df, df_final], ignore_index=True)
                    df_final = df_final.sort_values('Time_of_day').reset_index(drop=True)

        # Append entries until 03:59 the next day
        if not df_final.empty:
            last_time = df_final['Time_of_day'].iloc[-1]
            end_time = (last_time + pd.Timedelta(days=1)).replace(hour=3, minute=59, second=0)

            end_times.append(last_time.time())

            if last_time < end_time:
                last_lat = df_final[[c for c in df_final.columns if 'lat' in c.lower()][0]].iloc[-1]
                last_lon = df_final[[c for c in df_final.columns if 'lon' in c.lower()][0]].iloc[-1]

                next_times = pd.date_range(start=last_time + pd.Timedelta(minutes=1), end=end_time, freq='min')
                fill_data = []
                for t in next_times:
                    row = {'Time_of_day': t}
                    for col in df_final.columns:
                        if 'lat' in col.lower():
                            row[col] = last_lat
                        elif 'lon' in col.lower():
                            row[col] = last_lon
                        elif 'dist' in col.lower() or 'speed' in col.lower() or 'velocity' in col.lower():
                            row[col] = 0
                    fill_data.append(row)
                df_final = pd.concat([df_final, pd.DataFrame(fill_data)], ignore_index=True)

        df_final.rename(columns={'Time_of_day': 'Time_of_Day'}, inplace=True)

        # Add energy consumption and stopped value
        df_final['Energy_Consumption'] = df_final["Distance"] * (vehicle_efficiency/1000)

        df_final['Stopped'] = df_final["Distance"] == 0

        df_final['20_Min_Stop'] = count_minutes(df_final['Stopped'], 20)

        # Save the resampled data
        df_final.to_csv(output_file_path, index=False)
        
        return True
        
    except Exception as e:
        print(f"Error processing {csv_file_path}: {str(e)}")
        return False

def copy_and_rename_structure():
    """Copy entire structure from Inputs to Usable_Data with renaming"""
    
    # Define paths
    input_base = Path(r"D:\Masters\Simulations\Simulation_5\Inputs")
    output_base = Path(r"D:\Masters\Simulations\Simulation_5\Usable_Data")
    
    # Check if input directory exists
    if not input_base.exists():
        print(f"Error: Input directory does not exist: {input_base}")
        return False
    
    # Count total date folders in original dataset
    total_original_date_folders = count_total_date_folders(input_base)
    
    # Create output base directory (remove if exists to start fresh)
    if output_base.exists():
        print(f"Removing existing Usable_Data directory...")
        shutil.rmtree(output_base)
    
    output_base.mkdir(parents=True, exist_ok=True)
    
    print(f"Copying structure from:")
    print(f"  Source: {input_base}")
    print(f"  Target: {output_base}")
    print()
    
    # Count total operations for progress bar
    vehicle_folders = [v for v in input_base.iterdir() if v.is_dir() and v.name.startswith("Vehicle_")]
    total_date_folders_to_process = 0
    
    for vehicle_folder in vehicle_folders:
        date_folders = [d for d in vehicle_folder.iterdir() if d.is_dir()]
        total_date_folders_to_process += len(date_folders)
    
    total_vehicles = 0
    total_folders_copied = 0
    total_files_copied = 0
    boundary_violations_removed = 0  # Track files removed due to boundary violations
    
    # Create progress bar
    with tqdm(total=total_date_folders_to_process, desc="Processing date folders", unit="folder") as pbar:
        # Process each vehicle folder
        start_times = []
        end_times = []

        for vehicle_folder in sorted(vehicle_folders):
            vehicle_name = vehicle_folder.name  # e.g., "Vehicle_1"
            vehicle_num = vehicle_name.split('_')[1]  # Extract number part
            total_vehicles += 1
            
            # Create corresponding vehicle folder in output
            output_vehicle_folder = output_base / vehicle_name
            output_vehicle_folder.mkdir(exist_ok=True)
            
            # Process each date folder within the vehicle folder
            date_folders = [d for d in vehicle_folder.iterdir() if d.is_dir()]
            
            for date_folder in sorted(date_folders):
                original_date_name = date_folder.name  # e.g., "2022-11-01"
                
                day_str = get_day_from_date_folder(original_date_name)  # e.g., "01"
                
                # Create new folder name: Vehicle_x_day
                new_folder_name = f"{vehicle_name}_{day_str}"  # e.g., "Vehicle_1_01"
                
                # Update progress bar description
                pbar.set_postfix({"Current": f"{vehicle_name} - {original_date_name} -> {new_folder_name}"})
                
                # Check if any CSV files in this folder have vehicles outside boundary
                csv_files = list(date_folder.glob("*.csv"))
                within_boundary = True
                
                for csv_file in csv_files:
                    if not check_vehicle_within_boundary(csv_file, boundary_box):
                        within_boundary = False
                        break
                
                if not within_boundary:
                    boundary_violations_removed += 1
                    pbar.set_postfix({"Current": f"{vehicle_name} - {original_date_name} (REMOVED - outside boundary)"})
                    pbar.update(1)
                    continue
                
                # Create new folder in output
                output_date_folder = output_vehicle_folder / new_folder_name
                output_date_folder.mkdir(exist_ok=True)
                total_folders_copied += 1
                
                # Copy and rename CSV files with resampling
                for csv_file in csv_files:
                    # New filename: vehicle_day_min.csv
                    new_filename = "vehicle_day_min.csv"
                    output_file_path = output_date_folder / new_filename
                    
                    # Resample CSV data to minute intervals
                    success = resample_csv_to_minutes(csv_file, output_file_path, start_times, end_times)
                    
                    if success:
                        total_files_copied += 1
                    else:
                        print(f"Warning: Failed to process {csv_file.name}")
                
                pbar.update(1)

    # Plot the distribution of start and end time
    if start_times and end_times:
        plot_start_end_times(start_times, end_times)
    
    print(f"\n=== COPY SUMMARY ===")
    print(f"Total vehicles processed: {total_vehicles}")
    print(f"Total date folders copied: {total_folders_copied}")
    print(f"Total CSV files copied: {total_files_copied}")
    print(f"Files removed due to boundary violations: {boundary_violations_removed}")
    print(f"Target directory: {output_base}")
    print(f"Total Number of vehicle-days from original dataset: {total_original_date_folders}")

    if start_times:
        print(f"First observed mobility: {min(start_times)}")
    
    return True

def verify_copied_structure():
    """Verify the copied and renamed directory structure"""
    output_base = Path(r"D:\Masters\Simulations\Simulation_5\Usable_Data")
    
    if not output_base.exists():
        print("Usable_Data directory does not exist.")
        return
    
    print(f"\n=== COPIED STRUCTURE VERIFICATION ===")
    print(f"Base: {output_base}")
    
    total_subfolders_copied = 0
    
    for vehicle_folder in sorted(output_base.iterdir()):
        if vehicle_folder.is_dir() and vehicle_folder.name.startswith("Vehicle_"):
            print(f"\n├── {vehicle_folder.name}/")
            
            day_folders = sorted([d for d in vehicle_folder.iterdir() if d.is_dir()])
            total_subfolders_copied += len(day_folders)
            
            for i, day_folder in enumerate(day_folders):
                is_last = (i == len(day_folders) - 1)
                prefix = "└──" if is_last else "├──"
                
                csv_files = list(day_folder.glob("*.csv"))
                print(f"│   {prefix} {day_folder.name}/ ({len(csv_files)} files)")
                
                # Show CSV filenames
                for csv_file in csv_files:
                    print(f"│   │       {csv_file.name}")
    
    print(f"\nTotal subfolders in copied structure: {total_subfolders_copied}")

def show_sample_structure():
    """Show a sample of the expected vs actual structure"""
    input_base = Path(r"D:\Masters\Simulations\Simulation_5\Inputs")
    output_base = Path(r"D:\Masters\Simulations\Simulation_5\Usable_Data")
    
    print(f"\n=== STRUCTURE COMPARISON EXAMPLE ===")
    
    # Find first vehicle folder to show example
    if input_base.exists():
        for vehicle_folder in sorted(input_base.iterdir()):
            if vehicle_folder.is_dir() and vehicle_folder.name.startswith("Vehicle_"):
                vehicle_name = vehicle_folder.name
                print(f"\nExample for {vehicle_name}:")
                
                # Show first few date folders
                date_folders = sorted([d for d in vehicle_folder.iterdir() if d.is_dir()])[:3]
                
                for date_folder in date_folders:
                    original_name = date_folder.name
                    day_str = get_day_from_date_folder(original_name)
                    new_name = f"{vehicle_name}_{day_str}"
                    
                    print(f"  BEFORE: {vehicle_name}/{original_name}/Vehicle_X_YYYY-MM-DD.csv")
                    print(f"  AFTER:  {vehicle_name}/{new_name}/vehicle_day_min.csv")
                    print()
                
                break
    
    if not input_base.exists():
        print("Input directory not found - cannot show comparison")

if __name__ == "__main__":
    # Show structure comparison
    show_sample_structure()
    
    # Ask user if they want to proceed
    response = input("Do you want to copy and rename the structure? (y/n): ").lower().strip()
    
    if response in ['y', 'yes']:
        success = copy_and_rename_structure()
        if success:
            print("\nVerifying copied structure...")
            #verify_copied_structure()
    else:
        print("Operation cancelled.")