"""
Demo script: Load mountain point cloud, build TIN, and perform geometric queries.
"""

import numpy as np
import json
from pathlib import Path
from terrain_mesh import (
    load_point_cloud, clean_point_cloud, downsample_voxel_grid,
    build_tin, TerrainMesh
)


def demo_pipeline():
    """Complete pipeline: load → clean → downsample → build TIN → queries."""
    
    # Paths
    data_dir = Path(__file__).parent
    point_cloud_file = data_dir / "point_cloud.csv"
    
    print("=" * 70)
    print("2.5D TERRAIN MESH - GEOMETRIC SEARCH DEMO")
    print("=" * 70)
    
    # Step 1: Load point cloud
    print("\n[1] LOADING POINT CLOUD")
    print(f"    Reading from: {point_cloud_file}")
    points = load_point_cloud(str(point_cloud_file))
    print(f"    Loaded {len(points)} points")
    print(f"    X range: [{points[:, 0].min():.4f}, {points[:, 0].max():.4f}]")
    print(f"    Y range: [{points[:, 1].min():.4f}, {points[:, 1].max():.4f}]")
    print(f"    Z range: [{points[:, 2].min():.4f}, {points[:, 2].max():.4f}]")
    
    # Step 2: Clean point cloud
    print("\n[2] CLEANING POINT CLOUD")
    z_min, z_max = points[:, 2].min(), points[:, 2].max()
    z_clip = (z_min, z_max)  # Keep all (no clipping)
    cleaned = clean_point_cloud(points, z_clip=z_clip, statistical_filter=True)
    print(f"    After cleaning: {len(cleaned)} points (removed {len(points) - len(cleaned)})")
    
    # Step 3: Downsample
    print("\n[3] DOWNSAMPLING (voxel grid)")
    grid_size = 0.01  # Adjust based on point density
    downsampled = downsample_voxel_grid(cleaned, grid_size)
    print(f"    Grid size: {grid_size}")
    print(f"    After downsampling: {len(downsampled)} points")
    
    # Step 4: Build TIN
    print("\n[4] BUILDING 2.5D TIN (Delaunay triangulation)")
    vertices, faces = build_tin(downsampled)
    print(f"    Vertices: {len(vertices)}")
    print(f"    Faces (triangles): {len(faces)}")
    
    # Step 5: Create TerrainMesh object
    print("\n[5] CREATING TERRAIN MESH STRUCTURE")
    mesh = TerrainMesh(vertices, faces, grid_size=0.02)
    print(f"    Grid bins created: {len(mesh.grid_bins)} cells")
    print(f"    Adjacency structure built")
    
    # Step 6: Geometric queries
    print("\n" + "=" * 70)
    print("GEOMETRIC SEARCH QUERIES")
    print("=" * 70)
    
    # Query 1: Elevation at specific locations
    print("\n[QUERY 1] ELEVATION LOOKUP")
    query_points = [
        (0.3, 0.3),
        (0.5, 0.5),
        (0.7, 0.2),
    ]
    for xy in query_points:
        result = mesh.elevation_at(np.array(xy))
        if result:
            print(f"    At ({xy[0]:.2f}, {xy[1]:.2f}): "
                  f"z={result['z']:.4f}, slope={result['slope']:.1f}°, "
                  f"aspect={result['aspect']:.1f}°")
        else:
            print(f"    At ({xy[0]:.2f}, {xy[1]:.2f}): Outside mesh")
    
    # Query 2: Nearest surface point
    print("\n[QUERY 2] NEAREST SURFACE POINT")
    query_3d_points = [
        (0.3, 0.3, 1.0),
        (0.5, 0.5, 0.5),
        (0.7, 0.2, 0.8),
    ]
    for xyz in query_3d_points:
        result = mesh.nearest_surface_point(np.array(xyz))
        if result:
            foot = result['foot_point']
            dist = result['vertical_distance']
            print(f"    Query ({xyz[0]:.2f}, {xyz[1]:.2f}, {xyz[2]:.2f})")
            print(f"    → Foot point: ({foot[0]:.4f}, {foot[1]:.4f}, {foot[2]:.4f})")
            print(f"    → Vertical distance: {dist:.4f}")
    
    # Query 3: Slope statistics
    print("\n[QUERY 3] SLOPE STATISTICS")
    face_slopes = [mesh.face_slope(i) for i in range(len(faces))]
    print(f"    Min slope: {min(face_slopes):.2f}°")
    print(f"    Max slope: {max(face_slopes):.2f}°")
    print(f"    Mean slope: {np.mean(face_slopes):.2f}°")
    print(f"    Gentle slopes (<5°): {sum(s < 5 for s in face_slopes)} faces")
    print(f"    Steep slopes (>30°): {sum(s > 30 for s in face_slopes)} faces")
    
    # Query 4: Aspect distribution
    print("\n[QUERY 4] ASPECT DISTRIBUTION")
    face_aspects = [mesh.face_aspect(i) for i in range(len(faces))]
    print(f"    North-facing (0±45°): {sum(a < 45 or a >= 315 for a in face_aspects)} faces")
    print(f"    East-facing (90±45°): {sum(45 <= a < 135 for a in face_aspects)} faces")
    print(f"    South-facing (180±45°): {sum(135 <= a < 225 for a in face_aspects)} faces")
    print(f"    West-facing (270±45°): {sum(225 <= a < 315 for a in face_aspects)} faces")
    
    # Query 5: Shortest path (if we have nearby vertices)
    print("\n[QUERY 5] SHORTEST PATH (Dijkstra)")
    if len(vertices) > 10:
        # Find highest and lowest points
        min_idx = np.argmin(vertices[:, 2])
        max_idx = np.argmax(vertices[:, 2])
        
        lowest_z = vertices[min_idx, 2]
        highest_z = vertices[max_idx, 2]
        
        path = mesh.shortest_path_dijkstra(min_idx, max_idx, max_slope=None)
        if path:
            print(f"    Path from lowest (z={lowest_z:.4f}) to highest (z={highest_z:.4f})")
            print(f"    Path length: {len(path)} vertices")
            
            # Compute path length
            polyline = mesh.shortest_path_polyline(path)
            segment_lengths = np.linalg.norm(np.diff(polyline, axis=0), axis=1)
            total_length = np.sum(segment_lengths)
            print(f"    Total 3D distance: {total_length:.4f}")
            
            # Try with slope constraint
            path_constrained = mesh.shortest_path_dijkstra(min_idx, max_idx, max_slope=15.0)
            if path_constrained:
                polyline_c = mesh.shortest_path_polyline(path_constrained)
                segment_lengths_c = np.linalg.norm(np.diff(polyline_c, axis=0), axis=1)
                total_length_c = np.sum(segment_lengths_c)
                print(f"    With max slope 15°: {len(path_constrained)} vertices, "
                      f"distance {total_length_c:.4f}")
            else:
                print(f"    No path found with max slope 15°")
    
    # Query 6: Contour lines
    print("\n[QUERY 6] CONTOUR LINES")
    z_min = vertices[:, 2].min()
    z_max = vertices[:, 2].max()
    z_levels = np.linspace(z_min, z_max, 5)
    print(f"    Generating contours at elevations:")
    contours = mesh.contours(z_levels)
    for z_level in sorted(contours.keys()):
        segments = contours[z_level]
        total_length = sum(np.linalg.norm(np.diff(seg, axis=0)) for seg in segments)
        print(f"    {z_level:.4f}: {len(segments)} segments, total length {total_length:.4f}")
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Input points: {len(points)}")
    print(f"Cleaned points: {len(cleaned)}")
    print(f"Downsampled points: {len(downsampled)}")
    print(f"TIN vertices: {len(vertices)}")
    print(f"TIN faces: {len(faces)}")
    print(f"Average slope: {np.mean(face_slopes):.2f}°")
    print(f"Terrain bounds (XY): "
          f"[{vertices[:, 0].min():.4f}, {vertices[:, 0].max():.4f}] × "
          f"[{vertices[:, 1].min():.4f}, {vertices[:, 1].max():.4f}]")
    print(f"Elevation range: [{z_min:.4f}, {z_max:.4f}]")
    
    return mesh


if __name__ == "__main__":
    mesh = demo_pipeline()
