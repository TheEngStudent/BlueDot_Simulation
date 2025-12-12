import pandas as pd
import numpy as np
import folium
from folium.plugins import HeatMap
import os

# File paths
input_file = r"D:\Masters\Data\BlueDot\bluedot_combined_standardised_filtered.csv"
output_folder = r"D:\Masters\Simulations\Simulation_5\Inputs"

# Create output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Read the CSV file
print("Loading data...")
try:
    df = pd.read_csv(input_file)
    print(f"Data loaded successfully. Shape: {df.shape}")
except FileNotFoundError:
    print(f"Error: File not found at {input_file}")
    exit()
except Exception as e:
    print(f"Error loading data: {e}")
    exit()

# Print basic info about the dataset
print(f"\nDataset Info:")
print(f"Total records: {len(df)}")
print(f"Columns: {list(df.columns)}")

# Count unique vehicle IDs
unique_vehicles = df['vehicle_id'].nunique()
print(f"\nNumber of unique vehicle_id's: {unique_vehicles}")

# Display some sample unique vehicle IDs
print(f"Sample vehicle IDs: {sorted(df['vehicle_id'].unique())[:10]}")

# Check for missing coordinates
missing_coords = df[['latitude', 'longitude']].isnull().any(axis=1).sum()
print(f"Records with missing coordinates: {missing_coords}")

# Remove records with missing coordinates
df_clean = df.dropna(subset=['latitude', 'longitude'])
print(f"Records after removing missing coordinates: {len(df_clean)}")

# Basic statistics for coordinates
print(f"\nCoordinate ranges:")
print(f"Latitude: {df_clean['latitude'].min():.6f} to {df_clean['latitude'].max():.6f}")
print(f"Longitude: {df_clean['longitude'].min():.6f} to {df_clean['longitude'].max():.6f}")

# Sample data for performance (if dataset is very large)
if len(df_clean) > 100000:
    print(f"Dataset is large ({len(df_clean)} points). Sampling 50,000 points for visualization...")
    df_viz = df_clean.sample(n=50000, random_state=42)
else:
    df_viz = df_clean
#df_viz = df_clean

print(f"Using {len(df_viz)} points for visualization")

# Calculate center point for map
center_lat = df_viz['latitude'].mean()
center_lng = df_viz['longitude'].mean()

print(f"Map center: {center_lat:.6f}, {center_lng:.6f}")

# Create base map
print("Creating interactive heatmap...")
m = folium.Map(
    location=[center_lat, center_lng],
    zoom_start=10,
    tiles='OpenStreetMap'
)

# Prepare data for heatmap (folium expects list of [lat, lng] or [lat, lng, weight])
heat_data = []
for idx, row in df_viz.iterrows():
    heat_data.append([row['latitude'], row['longitude']])

# Add heatmap layer
HeatMap(
    heat_data,
    min_opacity=0.2,
    max_zoom=18,
    radius=15,
    blur=15,
    gradient={
        0.0: 'blue',
        0.2: 'cyan', 
        0.4: 'lime',
        0.6: 'yellow',
        0.8: 'orange',
        1.0: 'red'
    }
).add_to(m)

"""
# Add layer control
folium.TileLayer('Stamen Terrain').add_to(m)
folium.TileLayer('Stamen Toner').add_to(m)
folium.TileLayer('CartoDB positron').add_to(m)
folium.LayerControl().add_to(m)

# Add a marker for the center
folium.Marker(
    [center_lat, center_lng],
    popup=f'Data Center<br>Lat: {center_lat:.4f}<br>Lng: {center_lng:.4f}',
    icon=folium.Icon(color='red', icon='info-sign')
).add_to(m)

# Add statistics as HTML overlay
stats_html = f'''
<div style="position: fixed; 
            top: 10px; right: 10px; width: 300px; height: auto; 
            background-color: white; border:2px solid grey; z-index:9999; 
            font-size:14px; padding: 10px; border-radius: 5px;
            box-shadow: 0 0 15px rgba(0,0,0,0.2);
            ">
<h4 style="margin-top:0; color: #2c3e50;">BlueDot Vehicle Analysis</h4>
<p style="margin: 5px 0;"><b>Total Records:</b> {len(df):,}</p>
<p style="margin: 5px 0;"><b>Valid Coordinates:</b> {len(df_clean):,}</p>
<p style="margin: 5px 0;"><b>Unique Vehicles:</b> {unique_vehicles:,}</p>
<p style="margin: 5px 0;"><b>Visualization Points:</b> {len(df_viz):,}</p>
<p style="margin: 5px 0;"><b>Lat Range:</b> {df_clean['latitude'].min():.4f} to {df_clean['latitude'].max():.4f}</p>
<p style="margin: 5px 0;"><b>Lng Range:</b> {df_clean['longitude'].min():.4f} to {df_clean['longitude'].max():.4f}</p>
<hr style="margin: 10px 0;">
<p style="margin: 5px 0; font-size: 12px; color: #666;">
<b>Heatmap Legend:</b><br>
🔵 Blue: Low density<br>
🟢 Green: Medium density<br>
🟡 Yellow: High density<br>
🔴 Red: Very high density
</p>
</div>
'''
"""

#m.get_root().html.add_child(folium.Element(stats_html))

# Fit map to data bounds
sw = df_viz[['latitude', 'longitude']].min().values.tolist()
ne = df_viz[['latitude', 'longitude']].max().values.tolist()
m.fit_bounds([sw, ne])

# Save the map
html_output_path = os.path.join(output_folder, 'bluedot_vehicle_heatmap_folium.html')
m.save(html_output_path)

print(f"\nInteractive Folium heatmap saved to: {html_output_path}")

# Also create a more advanced version with additional features
print("Creating advanced heatmap with additional features...")

# Create advanced map
m_advanced = folium.Map(
    location=[center_lat, center_lng],
    zoom_start=10,
    tiles='OpenStreetMap'
)

# Add multiple tile layers for different views
folium.TileLayer(
    tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attr='Esri',
    name='Satellite',
    overlay=False,
    control=True
).add_to(m_advanced)

folium.TileLayer('CartoDB positron', name='Light Theme').add_to(m_advanced)
folium.TileLayer('CartoDB dark_matter', name='Dark Theme').add_to(m_advanced)

# If we have vehicle_id info, we can create separate heatmaps by vehicle count
if 'vehicle_id' in df_viz.columns:
    # Create weighted heatmap based on point frequency
    location_counts = df_viz.groupby(['latitude', 'longitude']).size().reset_index(name='count')
    weighted_data = []
    for idx, row in location_counts.iterrows():
        weighted_data.append([row['latitude'], row['longitude'], row['count']])
    
    HeatMap(
        weighted_data,
        min_opacity=0.3,
        max_zoom=18,
        radius=20,
        blur=18,
        name='Weighted Heatmap',
        gradient={
            0.0: 'navy',
            0.1: 'blue',
            0.3: 'cyan', 
            0.5: 'lime',
            0.7: 'yellow',
            0.9: 'orange',
            1.0: 'red'
        }
    ).add_to(m_advanced)
else:
    # Regular heatmap
    HeatMap(
        heat_data,
        min_opacity=0.3,
        max_zoom=18,
        radius=20,
        blur=18,
        name='Vehicle Density Heatmap'
    ).add_to(m_advanced)

# Add layer control
folium.LayerControl().add_to(m_advanced)

# Add fullscreen plugin
from folium.plugins import Fullscreen
Fullscreen().add_to(m_advanced)

# Add measure control
from folium.plugins import MeasureControl
MeasureControl().add_to(m_advanced)

# Add minimap
from folium.plugins import MiniMap
minimap = MiniMap(toggle_display=True)
m_advanced.add_child(minimap)

# Add the same statistics overlay
#m_advanced.get_root().html.add_child(folium.Element(stats_html))

# Fit to bounds
m_advanced.fit_bounds([sw, ne])

# Save advanced map
advanced_output_path = os.path.join(output_folder, 'bluedot_vehicle_heatmap_advanced.html')
m_advanced.save(advanced_output_path)

print(f"Advanced heatmap saved to: {advanced_output_path}")

# Create a summary report
summary_report = f"""
BlueDot Data Analysis Summary
============================

Dataset: {input_file}
Output Folder: {output_folder}

Data Statistics:
- Total records: {len(df):,}
- Records with valid coordinates: {len(df_clean):,}
- Number of unique vehicles: {unique_vehicles:,}
- Points used for visualization: {len(df_viz):,}

Coordinate Ranges:
- Latitude: {df_clean['latitude'].min():.6f} to {df_clean['latitude'].max():.6f}
- Longitude: {df_clean['longitude'].min():.6f} to {df_clean['longitude'].max():.6f}

Generated Files:
- bluedot_vehicle_heatmap_folium.html (Standard Folium heatmap)
- bluedot_vehicle_heatmap_advanced.html (Advanced version with extra features)

The HTML files contain:
- Interactive heatmap using Folium and OpenStreetMap
- Multiple map tile options (Standard, Satellite, Light/Dark themes)
- Data statistics overlay panel
- Fullscreen mode, measurement tools, and minimap (advanced version)
- Professional color gradients for density visualization
- Auto-fitting to data bounds

Features in Advanced Version:
- Multiple base map layers (Satellite, Light theme, Dark theme)
- Fullscreen toggle
- Distance measurement tool
- Minimap for navigation
- Weighted heatmap if multiple points at same location

Open either HTML file in any web browser to view the interactive heatmap.
Analysis completed successfully!
"""

print(summary_report)

# Save the summary report
report_path = os.path.join(output_folder, 'analysis_summary.txt')
with open(report_path, 'w') as f:
    f.write(summary_report)
print(f"Summary report saved to: {report_path}")

print(f"\n🎉 SUCCESS!")
print(f"📊 Number of unique vehicle IDs: {unique_vehicles:,}")
print(f"🗺️  Standard heatmap: '{os.path.join(output_folder, 'bluedot_vehicle_heatmap_folium.html')}'")
print(f"⭐ Advanced heatmap: '{os.path.join(output_folder, 'bluedot_vehicle_heatmap_advanced.html')}'")
print(f"\nOpen either HTML file in your web browser to view the interactive heatmap!")