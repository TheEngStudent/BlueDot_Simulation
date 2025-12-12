import pandas as pd
import os
from pathlib import Path

# --- Configuration ---

# The base directory where the source and destination folders reside
BASE_DIR = Path(r"D:\Masters\Simulations\Simulation_5\Outputs\Original_Data")

# Source folder containing the original CSV files
SOURCE_FOLDER = BASE_DIR / "Original_EC"

# The constant denominator mentioned in the scaling logic
DENOMINATOR = 0.342

# Define the two scaling operations: (numerator, folder_name)
SCALING_OPERATIONS = [
    (0.41, "0.41_EC"),
    (0.274, "0.274_EC"),
]

# --- Main Logic ---

def scale_and_save_data(source_dir: Path, numerator: float, destination_folder_name: str):
    """
    Reads CSV files from the source directory, scales specified columns,
    and saves the results to the new destination directory.

    Args:
        source_dir (Path): The path to the folder containing original CSVs.
        numerator (float): The numerator for the scaling factor (e.g., 0.41).
        destination_folder_name (str): The name of the new folder to create.
    """
    scale_factor = numerator / DENOMINATOR
    dest_dir = source_dir.parent / destination_folder_name
    
    # 1. Ensure the destination directory exists
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        print(f"Created/Ensured destination directory: {dest_dir}")
    except Exception as e:
        print(f"Error creating directory {dest_dir}: {e}")
        return

    print(f"\nStarting scaling for folder '{destination_folder_name}' with factor: {scale_factor:.5f}...")

    # 2. Iterate over all CSV files in the source directory
    csv_files = list(source_dir.glob("Day_*_Energy_Consumption.csv"))
    
    if not csv_files:
        print(f"No matching CSV files found in {source_dir}. Skipping operation.")
        return

    for file_path in csv_files:
        try:
            # Read the original CSV file
            df = pd.read_csv(file_path)
            
            # Identify columns that start with "Vehicle_"
            vehicle_columns = [col for col in df.columns if col.startswith("Vehicle_")]
            
            if not vehicle_columns:
                print(f"Warning: No 'Vehicle_' columns found in {file_path.name}. Copying file without scaling.")
                # If no columns are found, we still copy the file to preserve the structure
                df.to_csv(dest_dir / file_path.name, index=False)
                continue

            # 3. Apply the scaling factor to the identified columns
            # Ensure only numeric data is scaled, preventing errors if non-numeric data exists.
            df[vehicle_columns] = df[vehicle_columns].apply(pd.to_numeric, errors='coerce') * scale_factor
            
            # 4. Save the modified DataFrame to the new destination
            output_path = dest_dir / file_path.name
            df.to_csv(output_path, index=False)
            
            print(f" - Processed and saved: {file_path.name}")

        except Exception as e:
            print(f"An error occurred processing {file_path.name}: {e}")


if __name__ == "__main__":
    if not SOURCE_FOLDER.exists():
        print(f"Error: Source folder not found at {SOURCE_FOLDER}. Please check the path and try again.")
    else:
        for numerator, folder_name in SCALING_OPERATIONS:
            scale_and_save_data(SOURCE_FOLDER, numerator, folder_name)
        
        print("\nAll scaling operations complete!")