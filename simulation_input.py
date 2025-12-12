import pandas as pd
import os
from pathlib import Path
from datetime import datetime

def organize_bluedot_data():
    # File paths
    input_file = r"D:\Masters\Data\BlueDot\bluedot_combined_standardised_filtered.csv"
    output_base = r"D:\Masters\Simulations\Simulation_5\Inputs"
    
    # Read the CSV file
    print("Reading CSV file...")
    try:
        df = pd.read_csv(input_file)
        print(f"Successfully loaded {len(df)} rows of data")
    except FileNotFoundError:
        print(f"Error: Could not find file {input_file}")
        return
    except Exception as e:
        print(f"Error reading file: {e}")
        return
    
    # Create base output directory
    Path(output_base).mkdir(parents=True, exist_ok=True)
    
    # Get unique vehicle IDs and create mapping to Vehicle_X format
    unique_vehicles = sorted(df['vehicle_id'].unique())
    vehicle_mapping = {vehicle_id: f"Vehicle_{i+1}" for i, vehicle_id in enumerate(unique_vehicles)}
    
    print(f"Found {len(unique_vehicles)} unique vehicles")
    print("Vehicle ID mapping:")
    for original_id, new_name in vehicle_mapping.items():
        print(f"  {original_id} -> {new_name}")
    
    # Process each vehicle
    for vehicle_id, vehicle_folder in vehicle_mapping.items():
        print(f"\nProcessing {vehicle_folder} (ID: {vehicle_id})...")
        
        # Filter data for this vehicle
        vehicle_data = df[df['vehicle_id'] == vehicle_id].copy()
        
        # Convert date column to datetime and extract unique dates
        vehicle_data['date_parsed'] = pd.to_datetime(vehicle_data['date'])
        unique_dates = vehicle_data['date_parsed'].dt.date.unique()
        
        print(f"  Found {len(unique_dates)} unique dates for {vehicle_folder}")
        
        # Create vehicle directory
        vehicle_path = Path(output_base) / vehicle_folder
        vehicle_path.mkdir(exist_ok=True)
        
        # Process each date
        for date in sorted(unique_dates):
            # Format date as YYYY-MM-DD
            date_str = date.strftime('%Y-%m-%d')
            
            # Create date directory
            date_path = vehicle_path / date_str
            date_path.mkdir(exist_ok=True)
            
            # Filter data for this date
            date_data = vehicle_data[vehicle_data['date_parsed'].dt.date == date].copy()
            
            # Drop the temporary date_parsed column
            date_data = date_data.drop('date_parsed', axis=1)
            
            # Sort by timestamp for consistency
            date_data = date_data.sort_values('timestamp')
            
            # Save to CSV
            output_file = date_path / f"{vehicle_folder}_{date_str}.csv"
            date_data.to_csv(output_file, index=False)
            
            print(f"    Saved {len(date_data)} rows to {date_str}/{vehicle_folder}_{date_str}.csv")
    
    # Print summary
    print(f"\n=== SUMMARY ===")
    print(f"Data organized successfully!")
    print(f"Base directory: {output_base}")
    print(f"Total vehicles processed: {len(unique_vehicles)}")
    
    # Count total files created
    total_files = 0
    for vehicle_folder in vehicle_mapping.values():
        vehicle_path = Path(output_base) / vehicle_folder
        if vehicle_path.exists():
            for date_folder in vehicle_path.iterdir():
                if date_folder.is_dir():
                    csv_files = list(date_folder.glob("*.csv"))
                    total_files += len(csv_files)
    
    print(f"Total CSV files created: {total_files}")

def verify_structure():
    """Verify the created directory structure"""
    output_base = r"D:\Masters\Simulations\Simulation_5\Inputs"
    base_path = Path(output_base)
    
    if not base_path.exists():
        print("Output directory does not exist yet.")
        return
    
    print(f"\n=== DIRECTORY STRUCTURE ===")
    print(f"Base: {output_base}")
    
    for vehicle_folder in sorted(base_path.iterdir()):
        if vehicle_folder.is_dir() and vehicle_folder.name.startswith("Vehicle_"):
            print(f"\n├── {vehicle_folder.name}/")
            
            date_folders = sorted([d for d in vehicle_folder.iterdir() if d.is_dir()])
            for i, date_folder in enumerate(date_folders):
                is_last = (i == len(date_folders) - 1)
                prefix = "└──" if is_last else "├──"
                
                csv_files = list(date_folder.glob("*.csv"))
                print(f"│   {prefix} {date_folder.name}/ ({len(csv_files)} CSV files)")

if __name__ == "__main__":
    # First verify if the structure already exists
    verify_structure()
    
    # Ask user if they want to proceed
    response = input("\nDo you want to organize the BlueDot data? (y/n): ").lower().strip()
    
    if response in ['y', 'yes']:
        organize_bluedot_data()
        print("\nVerifying created structure...")
        verify_structure()
    else:
        print("Operation cancelled.")