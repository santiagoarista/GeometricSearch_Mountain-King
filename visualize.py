"""
Visualization tools for 2.5D terrain mesh and geometric queries.
Includes 2D/3D plots, contour maps, elevation profiles, and more.
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.collections import LineCollection
import matplotlib.patches as patches
from terrain_mesh import TerrainMesh


def plot_mesh_2d(mesh: TerrainMesh, title: str = "Terrain Mesh (XY Projection)", 
                 figsize=(12, 10)):
    """
    Plot mesh triangles in 2D (XY projection).
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Extract triangle coordinates
    triangles = mesh.V[mesh.F]  # Shape: (num_faces, 3, 3)
    
    # Plot triangles
    for tri in triangles:
        xy = tri[:, :2]
        # Close the triangle
        xy = np.vstack([xy, xy[0]])
        ax.plot(xy[:, 0], xy[:, 1], 'b-', linewidth=0.3, alpha=0.3)
    
    # Plot vertices
    ax.scatter(mesh.V[:, 0], mesh.V[:, 1], c=mesh.V[:, 2], cmap='viridis', 
              s=5, alpha=0.6)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_title(title)
    ax.set_aspect('equal')
    cbar = plt.colorbar(ax.collections[0], ax=ax, label='Elevation (Z)')
    plt.tight_layout()
    
    return fig, ax


def plot_mesh_3d(mesh: TerrainMesh, title: str = "Terrain Mesh (3D)", figsize=(12, 10)):
    """
    Plot mesh in 3D with elevation-based coloring.
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='3d')
    
    # Plot triangles colored by elevation
    triangles = mesh.V[mesh.F]
    
    # Get colors based on Z values
    z_colors = mesh.V[:, 2]
    
    # Plot surface triangles
    for tri in triangles:
        xs = tri[:, 0]
        ys = tri[:, 1]
        zs = tri[:, 2]
        avg_z = np.mean(zs)
        ax.plot_trisurf(xs, ys, zs, color=plt.cm.viridis(avg_z / z_colors.max()), 
                       alpha=0.7, edgecolor='none')
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z (Elevation)')
    ax.set_title(title)
    
    return fig, ax


def plot_slope_heatmap(mesh: TerrainMesh, title: str = "Slope Heatmap", figsize=(12, 10)):
    """
    Plot slope values as a heatmap on the mesh.
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Compute slopes
    slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
    
    # Plot triangles colored by slope
    triangles = mesh.V[mesh.F]
    
    for i, tri in enumerate(triangles):
        xy = tri[:, :2]
        xy = np.vstack([xy, xy[0]])
        color = plt.cm.RdYlGn_r(slopes[i] / 90.0)  # Red = steep, green = flat
        ax.fill(xy[:, 0], xy[:, 1], color=color, edgecolor='none', alpha=0.7)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_title(title)
    ax.set_aspect('equal')
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=plt.cm.RdYlGn_r, 
                               norm=plt.Normalize(vmin=0, vmax=90))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Slope (degrees)')
    
    return fig, ax


def plot_aspect_heatmap(mesh: TerrainMesh, title: str = "Aspect Heatmap", figsize=(12, 10)):
    """
    Plot aspect (exposure direction) as a heatmap.
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Compute aspects
    aspects = np.array([mesh.face_aspect(i) for i in range(len(mesh.F))])
    
    # Plot triangles colored by aspect
    triangles = mesh.V[mesh.F]
    
    for i, tri in enumerate(triangles):
        xy = tri[:, :2]
        xy = np.vstack([xy, xy[0]])
        color = plt.cm.hsv(aspects[i] / 360.0)  # HSV wraps around
        ax.fill(xy[:, 0], xy[:, 1], color=color, edgecolor='none', alpha=0.7)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_title(title)
    ax.set_aspect('equal')
    
    # Add compass reference
    ax.text(0.02, 0.98, 'N (0°)', transform=ax.transAxes, va='top', fontsize=10)
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=plt.cm.hsv, 
                               norm=plt.Normalize(vmin=0, vmax=360))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Aspect (degrees)')
    
    return fig, ax


def plot_contours(mesh: TerrainMesh, num_levels: int = 10, 
                  title: str = "Contour Map", figsize=(12, 10)):
    """
    Plot contour lines as a topographic map.
    
    Args:
        mesh: TerrainMesh object
        num_levels: Number of contour levels
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Generate contours
    z_min = mesh.V[:, 2].min()
    z_max = mesh.V[:, 2].max()
    z_levels = np.linspace(z_min, z_max, num_levels)
    
    contours = mesh.contours(z_levels)
    
    # Plot contour lines
    colors = plt.cm.viridis(np.linspace(0, 1, num_levels))
    
    for z_level, color in zip(sorted(contours.keys()), colors):
        segments = contours[z_level]
        for segment in segments:
            if len(segment) > 1:
                ax.plot(segment[:, 0], segment[:, 1], color=color, linewidth=1.5, alpha=0.8)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_title(title)
    ax.set_aspect('equal')
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=plt.cm.viridis, 
                               norm=plt.Normalize(vmin=z_min, vmax=z_max))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Elevation (Z)')
    
    return fig, ax


def plot_elevation_profile(mesh: TerrainMesh, start_xy: np.ndarray, 
                          end_xy: np.ndarray, num_samples: int = 100,
                          title: str = "Elevation Profile", figsize=(12, 6)):
    """
    Plot elevation profile along a path.
    
    Args:
        mesh: TerrainMesh object
        start_xy: Start point (x, y)
        end_xy: End point (x, y)
        num_samples: Number of samples along path
        title: Plot title
        figsize: Figure size
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize)
    
    # Sample path
    path = np.linspace(start_xy, end_xy, num_samples)
    
    elevations = []
    slopes = []
    distances = []
    valid_indices = []
    
    cumulative_dist = 0
    for i, xy in enumerate(path):
        result = mesh.elevation_at(xy)
        if result:
            elevations.append(result['z'])
            slopes.append(result['slope'])
            valid_indices.append(i)
            
            if i > 0:
                cumulative_dist += np.linalg.norm(path[i] - path[i-1])
            distances.append(cumulative_dist)
    
    if elevations:
        # Plot elevation
        ax1.plot(distances, elevations, 'b-', linewidth=2, label='Elevation')
        ax1.fill_between(distances, elevations, alpha=0.3)
        ax1.set_ylabel('Elevation (Z)')
        ax1.set_title(title)
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # Plot slope
        ax2.plot(distances, slopes, 'r-', linewidth=2, label='Slope')
        ax2.axhline(y=30, color='orange', linestyle='--', label='Steep (>30°)')
        ax2.set_xlabel('Distance along path')
        ax2.set_ylabel('Slope (degrees)')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
    
    plt.tight_layout()
    return fig, (ax1, ax2)


def plot_shortest_path(mesh: TerrainMesh, start_vertex: int, end_vertex: int,
                       max_slope: float = None, title: str = "Shortest Path",
                       figsize=(12, 10)):
    """
    Plot shortest path on mesh with optional slope constraint.
    
    Args:
        mesh: TerrainMesh object
        start_vertex: Starting vertex index
        end_vertex: Ending vertex index
        max_slope: Optional max slope constraint
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    # Plot mesh background (light)
    triangles = mesh.V[mesh.F]
    for tri in triangles:
        xy = tri[:, :2]
        xy = np.vstack([xy, xy[0]])
        ax.plot(xy[:, 0], xy[:, 1], 'lightgray', linewidth=0.5, alpha=0.3)
    
    # Find and plot path
    path = mesh.shortest_path_dijkstra(start_vertex, end_vertex, max_slope=max_slope)
    
    if path:
        path_coords = mesh.V[path]
        ax.plot(path_coords[:, 0], path_coords[:, 1], 'r-', linewidth=3, 
               label='Path', zorder=5)
        ax.scatter(path_coords[:, 0], path_coords[:, 1], c=path_coords[:, 2], 
                  cmap='viridis', s=20, zorder=6, edgecolors='black', linewidth=0.5)
    
    # Plot start and end
    start_pos = mesh.V[start_vertex]
    end_pos = mesh.V[end_vertex]
    ax.scatter([start_pos[0]], [start_pos[1]], c='green', s=200, marker='o', 
              label='Start', zorder=10, edgecolors='black', linewidth=2)
    ax.scatter([end_pos[0]], [end_pos[1]], c='red', s=200, marker='*', 
              label='End', zorder=10, edgecolors='black', linewidth=2)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    constraint_text = f" (max slope {max_slope}°)" if max_slope else ""
    ax.set_title(title + constraint_text)
    ax.set_aspect('equal')
    ax.legend()
    
    # Add elevation colorbar
    sm = plt.cm.ScalarMappable(cmap='viridis', 
                               norm=plt.Normalize(vmin=mesh.V[:, 2].min(), 
                                                vmax=mesh.V[:, 2].max()))
    sm.set_array([])
    plt.colorbar(sm, ax=ax, label='Elevation (Z)')
    
    return fig, ax


def plot_slope_distribution(mesh: TerrainMesh, title: str = "Slope Distribution",
                           figsize=(12, 5)):
    """
    Plot histogram of slope values.
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
    
    ax.hist(slopes, bins=50, edgecolor='black', alpha=0.7, color='steelblue')
    ax.axvline(slopes.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean: {slopes.mean():.1f}°')
    ax.axvline(np.median(slopes), color='green', linestyle='--', linewidth=2, label=f'Median: {np.median(slopes):.1f}°')
    ax.set_xlabel('Slope (degrees)')
    ax.set_ylabel('Number of triangles')
    ax.set_title(title)
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    return fig, ax


def plot_aspect_distribution(mesh: TerrainMesh, title: str = "Aspect Distribution",
                            figsize=(10, 10)):
    """
    Plot aspect distribution as a polar histogram (rose diagram).
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig = plt.figure(figsize=figsize)
    ax = fig.add_subplot(111, projection='polar')
    
    aspects = np.array([mesh.face_aspect(i) for i in range(len(mesh.F))])
    
    # Convert to radians (0° is North)
    aspects_rad = np.radians(aspects)
    
    # Create rose diagram
    num_bins = 36
    bins = np.linspace(0, 2*np.pi, num_bins + 1)
    counts, _ = np.histogram(aspects_rad, bins=bins)
    
    # Plot
    theta = bins[:-1] + (bins[1] - bins[0]) / 2
    ax.bar(theta, counts, width=bins[1]-bins[0], alpha=0.7, edgecolor='black')
    
    # Set labels
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_xticks([0, np.pi/2, np.pi, 3*np.pi/2])
    ax.set_xticklabels(['N', 'E', 'S', 'W'])
    ax.set_title(title, pad=20)
    
    return fig, ax


def plot_elevation_heatmap(mesh: TerrainMesh, title: str = "Elevation Heatmap",
                          figsize=(12, 10)):
    """
    Plot elevation as a heatmap on the mesh.
    
    Args:
        mesh: TerrainMesh object
        title: Plot title
        figsize: Figure size
    """
    fig, ax = plt.subplots(figsize=figsize)
    
    z_min = mesh.V[:, 2].min()
    z_max = mesh.V[:, 2].max()
    
    # Plot triangles colored by average elevation
    triangles = mesh.V[mesh.F]
    
    for tri in triangles:
        xy = tri[:, :2]
        zs = tri[:, 2]
        avg_z = np.mean(zs)
        color = plt.cm.viridis((avg_z - z_min) / (z_max - z_min))
        xy_closed = np.vstack([xy, xy[0]])
        ax.fill(xy_closed[:, 0], xy_closed[:, 1], color=color, edgecolor='none', alpha=0.8)
    
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_title(title)
    ax.set_aspect('equal')
    
    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=plt.cm.viridis, 
                               norm=plt.Normalize(vmin=z_min, vmax=z_max))
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Elevation (Z)')
    
    return fig, ax


def plot_terrain_summary(mesh: TerrainMesh, figsize=(16, 12)):
    """
    Create a comprehensive summary plot with multiple visualizations.
    
    Args:
        mesh: TerrainMesh object
        figsize: Figure size
    """
    fig = plt.figure(figsize=figsize)
    
    # 1. Elevation heatmap
    ax1 = plt.subplot(2, 3, 1)
    triangles = mesh.V[mesh.F]
    z_min, z_max = mesh.V[:, 2].min(), mesh.V[:, 2].max()
    for tri in triangles:
        xy = tri[:, :2]
        zs = tri[:, 2]
        avg_z = np.mean(zs)
        color = plt.cm.viridis((avg_z - z_min) / (z_max - z_min))
        xy_closed = np.vstack([xy, xy[0]])
        ax1.fill(xy_closed[:, 0], xy_closed[:, 1], color=color, edgecolor='none', alpha=0.7)
    ax1.set_title('Elevation Map')
    ax1.set_aspect('equal')
    ax1.set_xlabel('X')
    ax1.set_ylabel('Y')
    
    # 2. Slope heatmap
    ax2 = plt.subplot(2, 3, 2)
    slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
    for i, tri in enumerate(triangles):
        xy = tri[:, :2]
        xy_closed = np.vstack([xy, xy[0]])
        color = plt.cm.RdYlGn_r(slopes[i] / 90.0)
        ax2.fill(xy_closed[:, 0], xy_closed[:, 1], color=color, edgecolor='none', alpha=0.7)
    ax2.set_title('Slope Map')
    ax2.set_aspect('equal')
    ax2.set_xlabel('X')
    ax2.set_ylabel('Y')
    
    # 3. Aspect heatmap
    ax3 = plt.subplot(2, 3, 3)
    aspects = np.array([mesh.face_aspect(i) for i in range(len(mesh.F))])
    for i, tri in enumerate(triangles):
        xy = tri[:, :2]
        xy_closed = np.vstack([xy, xy[0]])
        color = plt.cm.hsv(aspects[i] / 360.0)
        ax3.fill(xy_closed[:, 0], xy_closed[:, 1], color=color, edgecolor='none', alpha=0.7)
    ax3.set_title('Aspect Map')
    ax3.set_aspect('equal')
    ax3.set_xlabel('X')
    ax3.set_ylabel('Y')
    
    # 4. Slope distribution
    ax4 = plt.subplot(2, 3, 4)
    ax4.hist(slopes, bins=40, color='steelblue', edgecolor='black', alpha=0.7)
    ax4.axvline(slopes.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean: {slopes.mean():.1f}°')
    ax4.set_xlabel('Slope (degrees)')
    ax4.set_ylabel('Count')
    ax4.set_title('Slope Distribution')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # 5. Elevation distribution
    ax5 = plt.subplot(2, 3, 5)
    elevations = mesh.V[:, 2]
    ax5.hist(elevations, bins=40, color='green', edgecolor='black', alpha=0.7)
    ax5.axvline(elevations.mean(), color='red', linestyle='--', linewidth=2, label=f'Mean: {elevations.mean():.3f}')
    ax5.set_xlabel('Elevation (Z)')
    ax5.set_ylabel('Count')
    ax5.set_title('Elevation Distribution')
    ax5.legend()
    ax5.grid(True, alpha=0.3)
    
    # 6. Statistics text
    ax6 = plt.subplot(2, 3, 6)
    ax6.axis('off')
    
    stats_text = f"""
    TERRAIN STATISTICS
    
    Vertices: {len(mesh.V):,}
    Faces: {len(mesh.F):,}
    
    ELEVATION
    Min: {elevations.min():.4f}
    Max: {elevations.max():.4f}
    Mean: {elevations.mean():.4f}
    Std: {elevations.std():.4f}
    
    SLOPE
    Min: {slopes.min():.2f}°
    Max: {slopes.max():.2f}°
    Mean: {slopes.mean():.2f}°
    Median: {np.median(slopes):.2f}°
    
    ASPECT
    Evenly distributed
    across all directions
    """
    
    ax6.text(0.1, 0.5, stats_text, fontsize=11, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', 
            facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    return fig


def save_all_visualizations(mesh: TerrainMesh, output_dir: str = "./visualizations"):
    """
    Generate and save all visualization types.
    
    Args:
        mesh: TerrainMesh object
        output_dir: Directory to save visualizations
    """
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Generating visualizations in {output_dir}...")
    
    # 1. Summary plot
    fig = plot_terrain_summary(mesh)
    fig.savefig(f"{output_dir}/01_terrain_summary.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Terrain summary")
    
    # 2. Elevation heatmap
    fig, _ = plot_elevation_heatmap(mesh)
    fig.savefig(f"{output_dir}/02_elevation_heatmap.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Elevation heatmap")
    
    # 3. Slope heatmap
    fig, _ = plot_slope_heatmap(mesh)
    fig.savefig(f"{output_dir}/03_slope_heatmap.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Slope heatmap")
    
    # 4. Aspect heatmap
    fig, _ = plot_aspect_heatmap(mesh)
    fig.savefig(f"{output_dir}/04_aspect_heatmap.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Aspect heatmap")
    
    # 5. Contours
    fig, _ = plot_contours(mesh, num_levels=12)
    fig.savefig(f"{output_dir}/05_contours.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Contour map")
    
    # 6. Slope distribution
    fig, _ = plot_slope_distribution(mesh)
    fig.savefig(f"{output_dir}/06_slope_distribution.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Slope distribution")
    
    # 7. Aspect rose diagram
    fig, _ = plot_aspect_distribution(mesh)
    fig.savefig(f"{output_dir}/07_aspect_rose.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Aspect rose diagram")
    
    # 8. Mesh 2D
    fig, _ = plot_mesh_2d(mesh)
    fig.savefig(f"{output_dir}/08_mesh_2d.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Mesh 2D projection")
    
    # 9. Elevation profile
    z_min, z_max = mesh.V[:, 2].min(), mesh.V[:, 2].max()
    x_min, x_max = mesh.V[:, 0].min(), mesh.V[:, 0].max()
    y_min, y_max = mesh.V[:, 1].min(), mesh.V[:, 1].max()
    
    start_xy = np.array([x_min, y_min])
    end_xy = np.array([x_max, y_max])
    
    fig, _ = plot_elevation_profile(mesh, start_xy, end_xy, num_samples=100)
    fig.savefig(f"{output_dir}/09_elevation_profile.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Elevation profile")
    
    # 10. Shortest path
    lowest_idx = np.argmin(mesh.V[:, 2])
    highest_idx = np.argmax(mesh.V[:, 2])
    fig, _ = plot_shortest_path(mesh, lowest_idx, highest_idx)
    fig.savefig(f"{output_dir}/10_shortest_path.png", dpi=150, bbox_inches='tight')
    plt.close(fig)
    print("✓ Shortest path")
    
    print(f"\n✅ All visualizations saved to {output_dir}/")


if __name__ == "__main__":
    from terrain_mesh import load_point_cloud, clean_point_cloud, downsample_voxel_grid, build_tin
    
    # Load and build mesh
    print("Loading point cloud...")
    points = load_point_cloud("point_cloud.csv")
    cleaned = clean_point_cloud(points, statistical_filter=True)
    downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
    
    print("Building TIN...")
    vertices, faces = build_tin(downsampled)
    mesh = TerrainMesh(vertices, faces)
    
    # Generate all visualizations
    save_all_visualizations(mesh)
