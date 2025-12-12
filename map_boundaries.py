import folium
import pandas as pd
import numpy as np
import os
import math
from folium.plugins import HeatMap
from sklearn.cluster import DBSCAN
from haversine import haversine, Unit
from shapely.geometry import Point, MultiPoint
from shapely.ops import unary_union
import osmnx as ox
from shapely.geometry import Polygon
from collections import OrderedDict
from tqdm import tqdm
import warnings
warnings.filterwarnings('ignore')

### Overall boundary box
boundary_box = [
    (-33.542808, 18.260032),
    (-33.542808, 19.642493),  
    (-34.352314, 19.642493),       
    (-34.352314, 18.260032)       
]

# You can adjust this radius (in meters)
QUERY_RADIUS = 300

# Area boundary boxes with clustering parameters
area_boundaries = {
    "Overall Boundary": {
        "coords": boundary_box,
        "color": "#d62728",  # Red
        "cluster_params": {"min_samples": 50, "eps": 150}  # Overall params (not used for clustering)
    },
    "Stellenbosch": {
        "coords": [
            (-33.894752, 18.807879),  
            (-33.894752, 18.90418),       
            (-33.990013, 18.90418),      
            (-33.990013, 18.807879)       
        ],
        "color": "#2ca02c",  # Green
        "cluster_params": {"min_samples": 50, "eps": 100}
    },
    "Northern Suburbs": {
        "coords": [
            (-33.806716, 18.763686),  
            (-33.806716, 18.525246),       
            (-33.976339, 18.525246),      
            (-33.976339, 18.763686)       
        ],
        "color": "#1f77b4",  # Blue
        "cluster_params": {"min_samples": 40, "eps": 160}
    },
    "Cape Flats": {
        "coords": [
            (-33.976339, 18.779894),  
            (-33.976339, 18.525246),       
            (-34.098171, 18.525246),      
            (-34.098171, 18.779894)       
        ],
        "color": "#800080",  # Purple
        "cluster_params": {"min_samples": 45, "eps": 100}
    },
    "Somerset West": {
        "coords": [
            (-34.041012, 18.941041),  
            (-34.041012, 18.779894),       
            (-34.186874, 18.779894),      
            (-34.186874, 18.941041)       
        ],
        "color": "#FFD700",  # Yellow (Gold)
        "cluster_params": {"min_samples": 30, "eps": 140}
    },
    "Paarl": {
        "coords": [
            (-33.606926, 18.893078),  
            (-33.606926, 19.069456),       
            (-33.794423, 19.069456),      
            (-33.794423, 18.893078)       
        ],
        "color": "#ff7f0e",  # Orange
        "cluster_params": {"min_samples": 10, "eps": 100}
    },
    "Worcester": {
        "coords": [
            (-33.542808, 19.292688),  
            (-33.542808, 19.642493),       
            (-33.738081, 19.642493),      
            (-33.738081, 19.292688)       
        ],
        "color": "#17becf",  # Cyan
        "cluster_params": {"min_samples": 30, "eps": 130}
    },
    "Cape Town": {
        "coords": [
            (-33.976339, 18.260032),  
            (-33.976339, 18.525246),       
            (-33.776698, 18.525246),      
            (-33.776698, 18.260032)       
        ],
        "color": "#e377c2",  # Magenta
        "cluster_params": {"min_samples": 20, "eps": 120}
    },
    "Southern Suburbs": {
        "coords": [
            (-34.279188, 18.260032),  
            (-34.279188, 18.525246),       
            (-33.976339, 18.525246),      
            (-33.976339, 18.260032)       
        ],
        "color": "#008080",  # Teal
        "cluster_params": {"min_samples": 30, "eps": 150}
    }
}

# Location type mappings for different services
LOCATION_TYPES = OrderedDict([
    ('taxi_rank', ['taxi_stand', 'taxi', 'public_transport']),
    ('train_station', ['train_station', 'station', 'railway']),
    ('shopping_mall', ['shopping_mall', 'mall', 'shop', 'retail']),
    ('shopping_center', ['shopping_centre', 'shopping_center', 'supermarket', 'convenience_store', 'store']),
    ('gas_station', ['fuel', 'gas_station', 'petrol', 'amenity']),
    ('school', ['school', 'university', 'college', 'kindergarten', 'primary_school', 'secondary_school', 'education']),
    ('hospital', ['hospital', 'clinic', 'medical', 'pharmacy', 'doctor', 'healthcare']),
    ('parking_lot', ['parking', 'car_park', 'parking_lot']),
])


### Clustering and Heatmap
def is_point_in_boundary(lat, lon, boundary_coords):
    """
    Check if a point is within a rectangular boundary
    boundary_coords should be [(lat1, lon1), (lat2, lon2), (lat3, lon3), (lat4, lon4)]
    representing the four corners of the rectangle
    """
    lats = [coord[0] for coord in boundary_coords]
    lons = [coord[1] for coord in boundary_coords]
    
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    
    return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon

def filter_points_by_area(df, area_name, boundary_coords):
    """Filter dataframe points that fall within the specified area boundary"""
    if df is None or df.empty:
        return df
    
    # Apply the boundary filter
    mask = df.apply(lambda row: is_point_in_boundary(row['Latitude'], row['Longitude'], boundary_coords), axis=1)
    filtered_df = df[mask].copy()
    
    print(f"  Area '{area_name}': {len(filtered_df)} points found within boundary")
    return filtered_df

def perform_area_dbscan_clustering(df, min_samples=10, eps=150, area_name="Unknown"):
    """
    Perform DBSCAN clustering on area-specific data
    """
    if df is None or df.empty:
        print(f"  No data for area '{area_name}'")
        return df, []
    
    print(f"  Starting DBSCAN clustering for '{area_name}' with min_samples={min_samples}, eps={eps}")
    print(f"  Dataset size: {len(df)} points")
    
    # Prepare coordinates
    coords = df[['Latitude', 'Longitude']].values
    
    # Convert eps from meters to radians for haversine metric
    eps_rad = eps / 6371000  # Earth radius in meters
    
    # Use DBSCAN with haversine metric
    dbscan = DBSCAN(
        eps=eps_rad, 
        min_samples=min_samples, 
        metric='haversine',
        algorithm='ball_tree'
    )
    
    # Convert coordinates to radians for haversine metric
    coords_rad = np.radians(coords)
    clusters = dbscan.fit_predict(coords_rad)
    
    # Create DataFrame with clusters
    df_clustered = df.copy()
    df_clustered['cluster'] = clusters
    df_clustered['area'] = area_name
    
    # Get unique clusters (excluding noise points labeled as -1)
    unique_clusters = [c for c in np.unique(clusters) if c != -1]
    
    print(f"  Completed '{area_name}': Found {len(unique_clusters)} cluster(s)")
    
    return df_clustered, unique_clusters

def create_cluster_polygons(df_clustered, clusters):
    """Create polygons around each cluster for visualization"""
    cluster_polygons = []
    
    if not clusters:
        return cluster_polygons
    
    print("  Creating cluster polygons...")
    for cluster_id in tqdm(clusters, desc="  Processing clusters", leave=False):
        cluster_points = df_clustered[df_clustered['cluster'] == cluster_id]
        
        if len(cluster_points) >= 3:
            # Create points for this cluster
            points = [Point(row['Longitude'], row['Latitude']) for _, row in cluster_points.iterrows()]
            
            # Create a buffer around points and union them
            buffered_points = [point.buffer(0.001) for point in points]  # Small buffer
            cluster_polygon = unary_union(buffered_points)
            
            # Get the convex hull for a cleaner shape
            hull = cluster_polygon.convex_hull
            
            # Convert back to lat/lon coordinates for folium
            if hasattr(hull, 'exterior'):
                coords = list(hull.exterior.coords)
                # Convert from (lon, lat) to (lat, lon) for folium
                folium_coords = [(lat, lon) for lon, lat in coords]

                # Get centroid for labeling
                centroid_latlon = (hull.centroid.y, hull.centroid.x)

                # Label the cluster using OSM
                label, osm_tag = label_cluster_from_osm(centroid_latlon[0], centroid_latlon[1], LOCATION_TYPES)

                cluster_polygons.append({
                    'cluster_id': cluster_id,
                    'coords': folium_coords,
                    'point_count': len(cluster_points),
                    'area': df_clustered['area'].iloc[0] if 'area' in df_clustered.columns else 'Unknown',
                    'label': label,
                    'osm_tag': osm_tag
                })
    
    return cluster_polygons

def load_stop_locations(csv_path: str, exclusion_file: str = None):
    """
    Load stop locations from CSV file and optionally remove points that exist in exclusion file
    """
    try:
        df = pd.read_csv(csv_path)
        
        # Check if required columns exist
        if 'Latitude' not in df.columns or 'Longitude' not in df.columns:
            raise ValueError("CSV must contain 'Latitude' and 'Longitude' columns")
        
        # Remove any rows with missing coordinates
        df = df.dropna(subset=['Latitude', 'Longitude'])
        
        original_count = len(df)
        
        # If exclusion file is provided, remove matching points
        if exclusion_file and os.path.exists(exclusion_file):
            try:
                exclusion_df = pd.read_csv(exclusion_file)
                
                # Check if exclusion file has required columns
                if 'Latitude' not in exclusion_df.columns or 'Longitude' not in exclusion_df.columns:
                    print(f"Warning: Exclusion file must contain 'Latitude' and 'Longitude' columns. Skipping exclusion.")
                else:
                    # Remove rows with missing coordinates from exclusion file
                    exclusion_df = exclusion_df.dropna(subset=['Latitude', 'Longitude'])
                    
                    # Create a set of (lat, lon) tuples for efficient lookup
                    exclusion_points = set(zip(exclusion_df['Latitude'], exclusion_df['Longitude']))
                    
                    # Filter out points that exist in the exclusion file
                    mask = ~df.apply(lambda row: (row['Latitude'], row['Longitude']) in exclusion_points, axis=1)
                    df = df[mask]
                    
                    excluded_count = original_count - len(df)
                    print(f"Excluded {excluded_count} points found in {exclusion_file}")
                    
            except Exception as e:
                print(f"Error loading exclusion file {exclusion_file}: {e}")
                print("Proceeding without exclusion...")
        
        print(f"Loaded {len(df)} stop locations from {csv_path}")
        return df[['Latitude', 'Longitude']]
    
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return None

def export_cluster_points_to_csv(df_clustered, save_path):
    """Export all clustered points to CSV with cluster information"""
    # Filter out noise points (cluster = -1)
    clustered_data = df_clustered[df_clustered['cluster'] != -1].copy()
    
    if clustered_data.empty:
        print(f"No clusters found to export to {save_path}")
        return clustered_data
    
    # Add cluster statistics
    cluster_stats = clustered_data.groupby(['area', 'cluster']).size().reset_index(name='points_in_cluster')
    clustered_data = clustered_data.merge(cluster_stats, on=['area', 'cluster'])
    
    # Create a global cluster ID (area_name + local_cluster_id)
    clustered_data['global_cluster_id'] = clustered_data['area'].astype(str) + '_' + clustered_data['cluster'].astype(str)
    
    # Reorder columns for better readability
    columns_order = ['global_cluster_id', 'area', 'cluster', 'points_in_cluster', 'Latitude', 'Longitude']
    
    # Add any other columns that might exist in the original data
    other_columns = [col for col in clustered_data.columns if col not in columns_order]
    final_columns = columns_order + other_columns
    
    clustered_data = clustered_data[final_columns]
    
    # Sort by area and then cluster ID
    clustered_data = clustered_data.sort_values(['area', 'cluster'])
    
    # Save to CSV
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    clustered_data.to_csv(save_path, index=False)
    
    print(f"Cluster points exported to: {save_path}")
    print(f"Exported {len(clustered_data)} points in {clustered_data['global_cluster_id'].nunique()} clusters across {clustered_data['area'].nunique()} areas")
    
    return clustered_data

def plot_area_specific_map(area_name, area_data, df_clustered, cluster_polygons, save_path):
    """Create a map specific to one area with its clusters"""
    if df_clustered.empty:
        print(f"No data to plot for area '{area_name}'")
        return
    
    # Calculate center of the area for map centering
    area_coords = area_data["coords"]
    center_lat = sum(coord[0] for coord in area_coords) / len(area_coords)
    center_lon = sum(coord[1] for coord in area_coords) / len(area_coords)
    
    # Create map centered on the area
    m = folium.Map(location=(center_lat, center_lon), zoom_start=12)
    
    # Add area boundary
    folium.Polygon(
        locations=area_coords,
        color=area_data["color"],
        fill=True,
        fill_color=area_data["color"],
        fill_opacity=0.2,
        weight=3,
        tooltip=f"Area: {area_name}"
    ).add_to(m)
    
    # Add heatmap of points in this area
    area_points = df_clustered[df_clustered['area'] == area_name]
    if not area_points.empty:
        heat_data = [[row['Latitude'], row['Longitude']] for _, row in area_points.iterrows()]
        HeatMap(
            heat_data,
            min_opacity=0.2,
            max_zoom=18,
            radius=15,
            blur=10,
            gradient={0.4: 'blue', 0.65: 'lime', 0.8: 'orange', 1.0: 'red'}
        ).add_to(m)
    
    # Add cluster polygons for this area
    area_cluster_polygons = [cp for cp in cluster_polygons if cp.get('area') == area_name]
    for cluster_poly in area_cluster_polygons:
        folium.Polygon(
            locations=cluster_poly['coords'],
            color='black',
            weight=3,
            fill=True,
            fill_color='gray',
            fill_opacity=0.4,
            tooltip=f"Area: {area_name}, Cluster {cluster_poly['cluster_id']}: {cluster_poly['point_count']} points"
        ).add_to(m)
    
    # Save map
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    m.save(save_path)
    print(f"Area-specific map for '{area_name}' saved to: {save_path}")

def plot_combined_clusters_map(area_boundaries_dict, all_clustered_data, all_cluster_polygons, save_path, 
                             map_center=(-34.0, 18.7), zoom=10):
    """Create a combined map showing all areas and their clusters"""
    m = folium.Map(location=map_center, zoom_start=zoom)
    
    # Add all area boundaries (including overall boundary)
    for name, details in area_boundaries_dict.items():
        coords = details["coords"]
        color = details.get("color", "blue")
        
        # Use different styling for overall boundary
        if name == "Overall Boundary":
            folium.Polygon(
                locations=coords,
                color="red",
                fill=False,  # No fill for overall boundary
                weight=3,    # Thicker line
                opacity=0.8,
                tooltip=f"Area: {name}"
            ).add_to(m)
        else:
            folium.Polygon(
                locations=coords,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.15,
                weight=2,
                tooltip=f"Area: {name}"
            ).add_to(m)
    
    # Add combined heatmap
    if not all_clustered_data.empty:
        heat_data = [[row['Latitude'], row['Longitude']] for _, row in all_clustered_data.iterrows()]
        HeatMap(
            heat_data,
            min_opacity=0.15,
            max_zoom=18,
            radius=12,
            blur=8,
            gradient={0.4: 'blue', 0.65: 'lime', 0.8: 'orange', 1.0: 'red'}
        ).add_to(m)
    
    # Add all cluster polygons
    for cluster_poly in all_cluster_polygons:
        folium.Polygon(
            locations=cluster_poly['coords'],
            color='black',
            weight=2,
            fill=True,
            fill_color='red',
            fill_opacity=0.3,
            tooltip=f"Area: {cluster_poly.get('area', 'Unknown')}, Cluster {cluster_poly['cluster_id']}: {cluster_poly['point_count']} points"
        ).add_to(m)
    
    # Save map
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    m.save(save_path)
    print(f"Combined clusters map saved to: {save_path}")

def plot_labeled_clusters_map(area_boundaries_dict, all_clustered_data, all_cluster_polygons, save_path,
                              map_center=(-34.0, 18.7), zoom=10):
    """Create a combined map showing all clusters, colored by label type."""
    
    m = folium.Map(location=map_center, zoom_start=zoom)

    # Draw area boundaries
    for name, details in area_boundaries_dict.items():
        coords = details["coords"]
        color = details.get("color", "blue")
        
        folium.Polygon(
            locations=coords,
            color="red" if name == "Overall Boundary" else color,
            fill=(name != "Overall Boundary"),
            fill_color=color if name != "Overall Boundary" else None,
            fill_opacity=0.15 if name != "Overall Boundary" else 0,
            weight=3 if name == "Overall Boundary" else 2,
            opacity=0.8,
            tooltip=f"Area: {name}"
        ).add_to(m)

    # Optional: add heatmap for density
    if not all_clustered_data.empty:
        heat_data = [[row['Latitude'], row['Longitude']] for _, row in all_clustered_data.iterrows()]
        HeatMap(
            heat_data,
            min_opacity=0.15,
            max_zoom=18,
            radius=12,
            blur=8,
            gradient={0.4: 'blue', 0.65: 'lime', 0.8: 'orange', 1.0: 'red'}
        ).add_to(m)

    # Color palette for different labels
    label_colors = {
        'taxi_rank': '#e6194b',        # red
        'shopping_mall': '#3cb44b',    # green
        'shopping_center': '#ffe119',  # yellow
        'school': '#4363d8',           # blue
        'parking_lot': '#f58231',      # orange
        'hospital': '#911eb4',         # purple
        'informal': '#a9a9a9',     # grey (default/fallback)
    }

    # Plot each cluster polygon with its label
    for cluster_poly in all_cluster_polygons:
        label = cluster_poly.get('label', 'informal'),
        color = label_colors.get(label, '#a9a9a9')  # default grey if label unknown

        tooltip = (
            f"Area: {cluster_poly.get('area', 'Unknown')}<br>"
            f"Cluster {cluster_poly['cluster_id']}: {cluster_poly['point_count']} points<br>"
            f"Label: {label}"
        )

        folium.Polygon(
            locations=cluster_poly['coords'],
            color='black',
            weight=1,
            fill=True,
            fill_color=color,
            fill_opacity=0.4,
            tooltip=tooltip
        ).add_to(m)

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    m.save(save_path)
    print(f"Labeled clusters map saved to: {save_path}")

def perform_area_based_clustering(area_boundaries_dict, stop_locations_df, output_dir):
    """
    Main function to perform area-based clustering
    """
    print("Starting area-based DBSCAN clustering...")
    
    all_clustered_data = []
    all_cluster_polygons = []
    area_statistics = {}
    
    # Process each area (skip Overall Boundary)
    for area_name, area_data in area_boundaries_dict.items():
        if area_name == "Overall Boundary":
            continue
            
        print(f"\nProcessing area: {area_name}")
        
        # Filter points for this area
        area_points = filter_points_by_area(stop_locations_df, area_name, area_data["coords"])
        
        if area_points.empty:
            print(f"  No points found in area '{area_name}', skipping...")
            continue
        
        # Get clustering parameters for this area
        params = area_data.get("cluster_params", {"min_samples": 10, "eps": 150})
        min_samples = params["min_samples"]
        eps = params["eps"]
        
        # Perform clustering for this area
        df_clustered, clusters = perform_area_dbscan_clustering(
            area_points, min_samples=min_samples, eps=eps, area_name=area_name
        )
        
        if clusters:
            # Create cluster polygons for this area
            cluster_polygons = create_cluster_polygons(df_clustered, clusters)
            
            # Add area information to cluster polygons
            for cp in cluster_polygons:
                cp['area'] = area_name
            
            # Store results
            all_clustered_data.append(df_clustered)
            all_cluster_polygons.extend(cluster_polygons)
            
            # Create area-specific map
            area_map_path = os.path.join(output_dir, f"map_{area_name.replace(' ', '_').lower()}.html")
            plot_area_specific_map(area_name, area_data, df_clustered, cluster_polygons, area_map_path)
            
            # Store statistics
            area_statistics[area_name] = {
                'total_points': len(area_points),
                'clustered_points': len(df_clustered[df_clustered['cluster'] != -1]),
                'noise_points': len(df_clustered[df_clustered['cluster'] == -1]),
                'num_clusters': len(clusters),
                'min_samples': min_samples,
                'eps': eps
            }
        else:
            print(f"  No clusters found for area '{area_name}'")
            area_statistics[area_name] = {
                'total_points': len(area_points),
                'clustered_points': 0,
                'noise_points': len(area_points),
                'num_clusters': 0,
                'min_samples': min_samples,
                'eps': eps
            }
    
    # Combine all clustered data
    if all_clustered_data:
        combined_clustered_data = pd.concat(all_clustered_data, ignore_index=True)
        
        # Export combined cluster data to CSV
        csv_path = os.path.join(output_dir, "all_areas_clusters.csv")
        export_cluster_points_to_csv(combined_clustered_data, csv_path)
        
        # Create combined map
        combined_map_path = os.path.join(output_dir, "combined_areas_clusters_map.html")
        plot_combined_clusters_map(area_boundaries_dict, combined_clustered_data, 
                                 all_cluster_polygons, combined_map_path)
        
        # Create labelled map
        labelled_map_path = os.path.join(output_dir, "labelled_clusters_map.html")
        plot_labeled_clusters_map(area_boundaries_dict, combined_clustered_data, 
                                 all_cluster_polygons, labelled_map_path)
        
        # Save overall statistics
        stats_path = os.path.join(output_dir, "area_clustering_statistics.txt")
        with open(stats_path, 'w') as f:
            f.write("Area-Based Clustering Statistics\n")
            f.write("=" * 50 + "\n\n")
            
            total_original_points = len(stop_locations_df)
            total_clustered_points = sum(stats['clustered_points'] for stats in area_statistics.values())
            total_clusters = sum(stats['num_clusters'] for stats in area_statistics.values())
            
            f.write(f"Overall Summary:\n")
            f.write(f"Total original points: {total_original_points}\n")
            f.write(f"Total clustered points: {total_clustered_points}\n")
            f.write(f"Total clusters across all areas: {total_clusters}\n\n")
            
            f.write("Area-specific Statistics:\n")
            f.write("-" * 30 + "\n")
            for area_name, stats in area_statistics.items():
                f.write(f"\n{area_name}:\n")
                f.write(f"  Parameters: min_samples={stats['min_samples']}, eps={stats['eps']}\n")
                f.write(f"  Total points in area: {stats['total_points']}\n")
                f.write(f"  Clustered points: {stats['clustered_points']}\n")
                f.write(f"  Noise points: {stats['noise_points']}\n")
                f.write(f"  Number of clusters: {stats['num_clusters']}\n")
        
        print(f"\nArea clustering statistics saved to: {stats_path}")
        print(f"Total clusters found across all areas: {total_clusters}")
        
    else:
        print("No clusters found in any area!")

    ### Save all clusters file
    cluster_summary_records = []

    for idx, cluster in enumerate(all_cluster_polygons, start=1):
        cluster_summary_records.append({
            'cluster_id': idx,
            'points_in_cluster': cluster.get('point_count', 0),
            'vertices': cluster.get('coords', []),  # already in (lat, lon) format
            'area': cluster.get('area', 'Unknown'),
            'label': cluster.get('label', 'informal')
        })


    # Convert to DataFrame and export
    cluster_summary_df = pd.DataFrame(cluster_summary_records)
    summary_csv_path = os.path.join(output_dir, "cluster_summary.csv")
    cluster_summary_df.to_csv(summary_csv_path, index=False)

    print(f"Cluster summary saved to: {summary_csv_path}")
    
    return all_clustered_data, all_cluster_polygons, area_statistics

# Rectangle plotting function with per-boundary colors (MAP 1)
def plot_area_boundaries_only(area_boundary_dict: dict, save_path: str, map_center: tuple = (-34.0, 18.7), zoom: int = 10):
    """Create map with only boundary areas"""
    m = folium.Map(location=map_center, zoom_start=zoom)

    # Add area boundaries
    for name, details in area_boundary_dict.items():
        coords = details["coords"]
        color = details.get("color", "blue")

        # Special handling for Overall Boundary - no fill
        if name == "Overall Boundary":
            folium.Polygon(
                locations=coords,
                color=color,
                fill=False,  # No fill for overall boundary
                tooltip=name
            ).add_to(m)
        else:
            folium.Polygon(
                locations=coords,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.4,
                tooltip=name
            ).add_to(m)

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    m.save(save_path)
    print(f"Boundaries-only map saved to: {save_path}")

# Combined boundary and heatmap function (MAP 2)
def plot_boundaries_with_heatmap(area_boundary_dict: dict, stop_locations_df, save_path: str, 
                                map_center: tuple = (-34.0, 18.7), zoom: int = 10):
    """Create map with boundaries and heatmap of stop locations"""
    m = folium.Map(location=map_center, zoom_start=zoom)

    # Add area boundary polygons
    for name, details in area_boundary_dict.items():
        coords = details["coords"]
        color = details.get("color", "blue")

        # Special handling for Overall Boundary - no fill
        if name == "Overall Boundary":
            folium.Polygon(
                locations=coords,
                color=color,
                fill=False,  # No fill for overall boundary
                tooltip=name
            ).add_to(m)
        else:
            folium.Polygon(
                locations=coords,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.3,  # Slightly more transparent to show heatmap better
                tooltip=name
            ).add_to(m)

    # Add heatmap if stop locations are available
    if stop_locations_df is not None and not stop_locations_df.empty:
        # Prepare data for heatmap (list of [lat, lon] pairs)
        heat_data = [[row['Latitude'], row['Longitude']] for _, row in stop_locations_df.iterrows()]
        
        # Add heatmap layer
        HeatMap(
            heat_data,
            min_opacity=0.2,
            max_zoom=18,
            radius=15,
            blur=10,
            gradient={0.4: 'blue', 0.65: 'lime', 0.8: 'orange', 1.0: 'red'}
        ).add_to(m)
        
        print(f"Added heatmap with {len(heat_data)} stop locations")
    else:
        print("Warning: No stop location data available for heatmap")

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    m.save(save_path)
    print(f"Combined boundaries and heatmap map saved to: {save_path}")

def label_cluster_from_osm(lat, lon, location_types, radius=300):
    """
    Query OSM features near a location and return the label of the closest matching feature.
    """
    try:
        # Define which tags to request from OSM
        tags = {
            'amenity': True,
            'shop': True,
            'building': True,
            'public_transport': True,
            'healthcare': True,
            'parking': True,
            'tourism': True,
            'leisure': True,
            'railway': True,
            'landuse': True
        }
        
        # Query OSM features for those tags around the point
        features = ox.features.features_from_point((lat, lon), dist=radius, tags=tags)

        if features.empty:
            return "informal", "none"
        
        # Store potential matches with their distances
        matches = []
        
        # Check each feature for matches
        for idx, feature in features.iterrows():
            for label, keywords in location_types.items():
                for tag_key, tag_value in feature.items():
                    if not isinstance(tag_value, str):
                        continue

                    tag_key = tag_key.lower()
                    tag_value = tag_value.lower()

                    # Check if tag key or value matches any keyword
                    if tag_key in keywords or tag_value in keywords:
                        # Calculate distance from cluster centroid to this feature
                        try:
                            # Get feature geometry centroid
                            if hasattr(feature, 'geometry') and feature.geometry is not None:
                                feature_geom = feature.geometry
                                if hasattr(feature_geom, 'centroid'):
                                    feature_lat = feature_geom.centroid.y
                                    feature_lon = feature_geom.centroid.x
                                else:
                                    # For point geometries
                                    feature_lat = feature_geom.y
                                    feature_lon = feature_geom.x
                                
                                # Calculate distance using haversine formula
                                distance = haversine((lat, lon), (feature_lat, feature_lon), unit=Unit.METERS)
                                
                                matched_tag = f"{tag_key}:{tag_value}"
                                matches.append({
                                    'label': label,
                                    'tag': matched_tag,
                                    'distance': distance
                                })
                                
                                # Break after first match for this feature to avoid duplicates
                                break
                        except Exception as e:
                            # If we can't get geometry, skip this feature
                            continue
                    
                # If we found a match for this feature, move to next feature
                if matches and matches[-1]['tag'] == f"{tag_key}:{tag_value}":
                    break
        
        # If we found matches, return the closest one
        if matches:
            closest_match = min(matches, key=lambda x: x['distance'])
            return closest_match['label'], closest_match['tag']
            
    except Exception as e:
        print(f"OSM query failed at ({lat}, {lon}): {e}")
    
    return "informal", "none"


# Main execution
if __name__ == "__main__":
    # Update these paths to match your setup
    csv_file_path = "D:/Masters/Simulations/Simulation_5/Usable_Data/stop_locations_20.csv"  
    csv_file_path_2 = "D:/Masters/Simulations/Simulation_5/Usable_Data/home_stop_locations.csv"  
    output_dir = "D:/Masters/Simulations/Simulation_5/Usable_Data/"
    
    # Output paths for maps
    boundaries_only_path = os.path.join(output_dir, "area_boundaries_only_map.html")
    combined_heatmap_path = os.path.join(output_dir, "area_boundaries_with_heatmap_map.html")
    
    # Load stop locations from CSV
    stop_locations = load_stop_locations(csv_file_path, csv_file_path_2)
    
    if stop_locations is None or stop_locations.empty:
        print("Error: No stop location data loaded. Please check your CSV files.")
        exit(1)
    
    # Generate Map 1: Boundaries only
    print("Creating Map 1: Boundaries only...")
    plot_area_boundaries_only(area_boundaries, boundaries_only_path)
    
    # Generate Map 2: Boundaries with heatmap
    print("Creating Map 2: Boundaries with heatmap...")
    plot_boundaries_with_heatmap(area_boundaries, stop_locations, combined_heatmap_path)
    
    # Generate area-based clustering maps and data
    print("\nCreating area-based clustering maps and data...")
    all_clustered_data, all_cluster_polygons, area_statistics = perform_area_based_clustering(
        area_boundaries, stop_locations, output_dir
    )
    
    print("\n" + "="*60)
    print("PROCESSING COMPLETE!")
    print("="*60)
    print(f"Generated files:")
    print(f"1. Boundaries only map: {boundaries_only_path}")
    print(f"2. Boundaries with heatmap: {combined_heatmap_path}")
    print(f"3. Combined clusters CSV: {os.path.join(output_dir, 'all_areas_clusters.csv')}")
    print(f"4. Combined clusters map: {os.path.join(output_dir, 'combined_areas_clusters_map.html')}")
    print(f"5. Individual area maps: map_[area_name].html")
    print(f"6. Statistics file: {os.path.join(output_dir, 'area_clustering_statistics.txt')}")