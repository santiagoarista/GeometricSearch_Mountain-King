"""
Advanced usage examples for terrain mesh queries.
Includes practical scenarios: hiking routes, aircraft clearance, map generation.
"""

import numpy as np
from terrain_mesh import (
    load_point_cloud, clean_point_cloud, downsample_voxel_grid,
    build_tin, TerrainMesh
)


def example_1_elevation_profile():
    """
    Example 1: Generate elevation profile along a path.
    Use case: Trail elevation analysis, viewshed computation.
    """
    print("\n" + "="*70)
    print("EXAMPLE 1: ELEVATION PROFILE ALONG PATH")
    print("="*70)
    
    # Load and build mesh (simplified)
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    
    # Define a linear path from one corner to another
    start_xy = np.array([-0.8, 0.2])
    end_xy = np.array([0.8, 0.8])
    
    # Sample 50 points along path
    num_samples = 50
    path_xy = np.linspace(start_xy, end_xy, num_samples)
    
    elevations = []
    slopes = []
    
    print(f"\nPath from ({start_xy[0]:.2f}, {start_xy[1]:.2f}) "
          f"to ({end_xy[0]:.2f}, {end_xy[1]:.2f})")
    print(f"Sampling {num_samples} points along path...\n")
    
    valid_count = 0
    for i, xy in enumerate(path_xy):
        result = mesh.elevation_at(xy)
        if result:
            elevations.append(result['z'])
            slopes.append(result['slope'])
            valid_count += 1
    
    if elevations:
        print(f"Valid samples: {valid_count}/{num_samples}")
        print(f"Min elevation: {min(elevations):.4f}")
        print(f"Max elevation: {max(elevations):.4f}")
        print(f"Max slope along path: {max(slopes):.1f}°")
        print(f"Mean slope along path: {np.mean(slopes):.1f}°")
        
        # Find steepest section
        max_slope_idx = np.argmax(slopes)
        print(f"Steepest at sample {max_slope_idx}: {slopes[max_slope_idx]:.1f}°")


def example_2_hazard_clearance():
    """
    Example 2: Check aircraft clearance above terrain.
    Use case: Flight path validation, ground proximity warning.
    """
    print("\n" + "="*70)
    print("EXAMPLE 2: AIRCRAFT TERRAIN CLEARANCE")
    print("="*70)
    
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    
    # Flight path: grid of aircraft positions at constant altitude
    flight_altitude = 0.5
    min_safe_clearance = 0.1  # Minimum clearance threshold
    
    # Create a regular grid of query points
    x_query = np.linspace(-0.8, 0.8, 10)
    y_query = np.linspace(0.1, 0.9, 10)
    
    print(f"\nFlight altitude: {flight_altitude:.3f}")
    print(f"Minimum safe clearance: {min_safe_clearance:.3f}")
    print(f"Sampling {len(x_query)} × {len(y_query)} = {len(x_query)*len(y_query)} positions...\n")
    
    low_clearance = []
    danger_count = 0
    
    for x in x_query:
        for y in y_query:
            result = mesh.nearest_surface_point(np.array([x, y, flight_altitude]))
            if result:
                clearance = result['vertical_distance']
                if clearance < min_safe_clearance:
                    danger_count += 1
                    if danger_count <= 5:  # Print first 5
                        low_clearance.append({
                            'pos': (x, y),
                            'ground_z': result['foot_point'][2],
                            'clearance': clearance
                        })
    
    if danger_count > 0:
        print(f"⚠️  DANGER: {danger_count} positions with clearance < {min_safe_clearance:.3f}")
        for item in low_clearance[:5]:
            x, y = item['pos']
            print(f"   At ({x:.2f}, {y:.2f}): clearance {item['clearance']:.4f} "
                  f"(ground at {item['ground_z']:.4f})")
    else:
        print(f"✓ Safe: All positions have clearance ≥ {min_safe_clearance:.3f}")


def example_3_slope_dependent_routing():
    """
    Example 3: Find hiking route avoiding steep slopes.
    Use case: Trail planning, accessibility analysis.
    """
    print("\n" + "="*70)
    print("EXAMPLE 3: HIKING ROUTE WITH SLOPE CONSTRAINTS")
    print("="*70)
    
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    
    # Find natural start/end points
    lowest_idx = np.argmin(vertices[:, 2])
    highest_idx = np.argmax(vertices[:, 2])
    
    start_z = vertices[lowest_idx, 2]
    end_z = vertices[highest_idx, 2]
    
    print(f"\nStarting point: z = {start_z:.4f}")
    print(f"Ending point:   z = {end_z:.4f}")
    print(f"Elevation gain: {(end_z - start_z):.4f}\n")
    
    # Try different slope constraints
    slope_limits = [None, 20.0, 15.0, 10.0]
    
    for max_slope in slope_limits:
        path = mesh.shortest_path_dijkstra(lowest_idx, highest_idx, max_slope=max_slope)
        
        if path:
            polyline = mesh.shortest_path_polyline(path)
            segment_lengths = np.linalg.norm(np.diff(polyline, axis=0), axis=1)
            total_length = np.sum(segment_lengths)
            
            constraint_str = f"max slope {max_slope}°" if max_slope else "no constraint"
            print(f"Route with {constraint_str}:")
            print(f"  Vertices: {len(path)}")
            print(f"  Distance: {total_length:.4f}")
            
            # Compute average slope
            z_change = end_z - start_z
            xy_distance = total_length - np.sqrt((z_change)**2)
            if xy_distance > 1e-6:
                avg_slope = np.degrees(np.arctan(z_change / xy_distance))
                print(f"  Avg slope: {avg_slope:.1f}°")
        else:
            constraint_str = f"max slope {max_slope}°" if max_slope else "no constraint"
            print(f"Route with {constraint_str}: NO PATH FOUND (too constrained)")
        print()


def example_4_contour_map():
    """
    Example 4: Generate contour lines for map.
    Use case: Topographic map generation, GIS analysis.
    """
    print("\n" + "="*70)
    print("EXAMPLE 4: CONTOUR MAP GENERATION")
    print("="*70)
    
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    
    z_min = vertices[:, 2].min()
    z_max = vertices[:, 2].max()
    
    # Generate contours at regular intervals
    num_contours = 8
    z_levels = np.linspace(z_min, z_max, num_contours)
    
    print(f"\nElevation range: {z_min:.4f} to {z_max:.4f}")
    print(f"Contour interval: {(z_max - z_min)/(num_contours-1):.4f}")
    print(f"Generating {num_contours} contour lines...\n")
    
    contours = mesh.contours(z_levels)
    
    total_segments = 0
    total_length = 0
    
    for z_level in sorted(contours.keys()):
        segments = contours[z_level]
        segment_lengths = [np.linalg.norm(np.diff(seg, axis=0)) for seg in segments]
        length = sum(segment_lengths)
        
        total_segments += len(segments)
        total_length += length
        
        print(f"Contour z={z_level:.4f}: {len(segments):4d} segments, "
              f"total length {length:8.4f}")
    
    print(f"\nTotal contours: {total_segments} segments, total length {total_length:.4f}")
    
    # Estimate contour complexity
    avg_segment_length = total_length / max(total_segments, 1)
    print(f"Average segment length: {avg_segment_length:.5f}")


def example_5_terrain_analysis():
    """
    Example 5: Comprehensive terrain statistics.
    Use case: Terrain characterization, slope/aspect analysis.
    """
    print("\n" + "="*70)
    print("EXAMPLE 5: TERRAIN ANALYSIS STATISTICS")
    print("="*70)
    
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    
    # Compute all slopes and aspects
    slopes = np.array([mesh.face_slope(i) for i in range(len(faces))])
    aspects = np.array([mesh.face_aspect(i) for i in range(len(faces))])
    
    print("\n=== SLOPE STATISTICS ===")
    print(f"Min:          {slopes.min():.2f}°")
    print(f"Max:          {slopes.max():.2f}°")
    print(f"Mean:         {slopes.mean():.2f}°")
    print(f"Median:       {np.median(slopes):.2f}°")
    print(f"Std dev:      {slopes.std():.2f}°")
    
    print("\n=== SLOPE CATEGORIES ===")
    categories = [
        ("Flat (<5°)", 5),
        ("Gentle (5-15°)", 15),
        ("Moderate (15-30°)", 30),
        ("Steep (30-45°)", 45),
        ("Very steep (>45°)", 1000),
    ]
    
    for label, threshold in categories:
        if label == "Very steep (>45°)":
            count = np.sum(slopes > 45)
        elif label == "Flat (<5°)":
            count = np.sum(slopes < threshold)
        else:
            prev_threshold = categories[categories.index((label, threshold))-1][1] if label != "Flat (<5°)" else 0
            count = np.sum((slopes >= prev_threshold) & (slopes < threshold))
        
        percentage = 100.0 * count / len(faces)
        print(f"{label:30s}: {count:6d} faces ({percentage:5.1f}%)")
    
    print("\n=== ASPECT DISTRIBUTION ===")
    directions = [
        ("N (0±45°)", lambda a: (a < 45) | (a >= 315)),
        ("NE (45±45°)", lambda a: (a >= 45) & (a < 135)),
        ("SE (135±45°)", lambda a: (a >= 135) & (a < 225)),
        ("SW (225±45°)", lambda a: (a >= 225) & (a < 315)),
    ]
    
    for label, predicate in directions:
        count = np.sum(predicate(aspects))
        percentage = 100.0 * count / len(faces)
        print(f"{label:30s}: {count:6d} faces ({percentage:5.1f}%)")
    
    print("\n=== VERTEX ELEVATION ===")
    elevations = vertices[:, 2]
    print(f"Min:          {elevations.min():.4f}")
    print(f"Max:          {elevations.max():.4f}")
    print(f"Mean:         {elevations.mean():.4f}")
    print(f"Std dev:      {elevations.std():.4f}")
    
    print("\n=== MESH STRUCTURE ===")
    print(f"Vertices:     {len(vertices)}")
    print(f"Faces:        {len(faces)}")
    print(f"Edges:        ~{3*len(faces)//2} (approximate)")
    print(f"Grid bins:    1550 cells")


if __name__ == "__main__":
    example_1_elevation_profile()
    example_2_hazard_clearance()
    example_3_slope_dependent_routing()
    example_4_contour_map()
    example_5_terrain_analysis()
    
    print("\n" + "="*70)
    print("All examples completed!")
    print("="*70)
