# 2.5D Terrain Mesh (TIN) System

A complete system for converting unstructured mountain point clouds into a 2.5D Triangulated Irregular Network (TIN) and performing fast geometric search queries.

## Overview

This system handles the full pipeline:

1. **Point Cloud Processing**: Load, clean, and downsample raw photogrammetry data
2. **TIN Mesh Generation**: Build a 2.5D mesh via Delaunay triangulation
3. **Geometric Utilities**: Compute terrain properties (slope, aspect, barycentric interpolation)
4. **Spatial Queries**: Fast lookups for elevation, nearest surface point, shortest paths, and contours

## Features

### 1. Point Cloud Cleaning & Downsampling

```python
from terrain_mesh import load_point_cloud, clean_point_cloud, downsample_voxel_grid

# Load from CSV or XYZ
points = load_point_cloud("point_cloud.csv")

# Remove outliers
cleaned = clean_point_cloud(
    points,
    z_clip=(z_min, z_max),           # Height clipping
    statistical_filter=True,          # Outlier detection
    stat_threshold=3.0                # Std dev threshold
)

# Voxel grid downsampling (keeps centroid per cell)
downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)
```

**Input**: 8,430 raw points  
**After cleaning**: 8,430 points (no outliers)  
**After downsampling** (grid=0.01): 8,020 points  
**Output**: 15,924 triangles

### 2. 2.5D TIN Mesh Structure

```python
from terrain_mesh import build_tin, TerrainMesh

# Build Delaunay triangulation
vertices, faces = build_tin(downsampled_points)

# Create mesh with spatial indexing
mesh = TerrainMesh(vertices, faces, grid_size=0.02)
```

**Structure**:
- **V (vertices)**: N × 3 array of (x, y, z) coordinates
- **F (faces)**: M × 3 array of triangle vertex indices
- **Adjacency**: Per-face neighbor list (3 neighbors per triangle)
- **Grid binning**: Uniform XY grid for O(1) candidate triangle lookup

### 3. Geometric Utilities

#### Barycentric Coordinates (2D)
```python
bary = mesh.barycentric_coords_xy(xy, face_id)
# Returns [λ₀, λ₁, λ₂] or None if outside triangle
# where P = λ₀V₀ + λ₁V₁ + λ₂V₂
```

#### Height Interpolation
```python
z = mesh.interpolate_height(xy, face_id, bary)
# Linear interpolation using barycentric coords
```

#### Slope
```python
slope_degrees = mesh.face_slope(face_id)
# Angle from vertical: arccos(|normal_z|)
# Range: 0° (flat) to 90° (vertical)
```

Statistics on your mesh:
- **Min slope**: 0.00°
- **Max slope**: 90.00°
- **Mean slope**: 83.91°
- **Gentle slopes** (<5°): 20 faces
- **Steep slopes** (>30°): 15,792 faces

#### Aspect
```python
aspect_degrees = mesh.face_aspect(face_id)
# Azimuth from north (positive Y axis)
# 0° = North, 90° = East, 180° = South, 270° = West
```

Distribution on your mesh:
- **North-facing** (0±45°): 4,182 faces
- **East-facing** (90±45°): 4,458 faces
- **South-facing** (180±45°): 2,809 faces
- **West-facing** (270±45°): 4,475 faces

### 4. Geometric Search Queries

#### Elevation Lookup
```python
result = mesh.elevation_at(np.array([x, y]))
# Returns: {'z': elevation, 'slope': degrees, 'aspect': degrees, 'face_id': int}
# or None if outside mesh

# Example
result = mesh.elevation_at(np.array([0.3, 0.3]))
# → {'z': 0.2748, 'slope': 15.7°, 'aspect': 259.7°}
```

**Algorithm**:
1. Find containing triangle via grid-binned candidate search (O(1) typical)
2. Compute barycentric coordinates (O(1))
3. Interpolate height and terrain attributes (O(1))

**Time complexity**: O(1) average case

#### Nearest Surface Point
```python
result = mesh.nearest_surface_point(np.array([x, y, z]))
# Returns: {'foot_point': [x, y, z], 'vertical_distance': float, 'face_id': int}

# Example
result = mesh.nearest_surface_point(np.array([0.3, 0.3, 1.0]))
# → foot_point: (0.3000, 0.3000, 0.2748), vertical_distance: 0.7252
```

Projects 3D query onto mesh surface using XY containment + Z interpolation.

#### Shortest Path (Dijkstra)
```python
path = mesh.shortest_path_dijkstra(
    start_vertex, end_vertex,
    max_slope=15.0  # Optional: prune edges steeper than threshold
)

# Get 3D polyline
polyline = mesh.shortest_path_polyline(path)

# Example: lowest to highest point
path = mesh.shortest_path_dijkstra(lowest_vertex, highest_vertex)
# → Path: 75 vertices, distance: 3.3570
# → With max_slope=15°: No feasible path (too steep)
```

**Algorithm**: Dijkstra with 3D edge cost (Euclidean distance)  
**Time complexity**: O((V + E) log V) where V = vertices, E = edges

#### Contour Lines
```python
z_levels = np.linspace(z_min, z_max, num_contours)
contours = mesh.contours(z_levels)
# Returns: dict[z_level] → list of 2D polylines

# Example
contours = mesh.contours(np.array([0.2422, 0.4765, 0.7108]))
# → At z=0.2422: 3897 segments, length 20.2249
# → At z=0.4765: 4976 segments, length 15.5654
# → At z=0.7108: 3089 segments, length 10.6213
```

**Algorithm**: Per-triangle edge intersection with z-planes  
**Time complexity**: O(F) where F = number of faces

## API Reference

### TerrainMesh Class

```python
class TerrainMesh:
    def __init__(self, vertices, faces, grid_size=0.05)
    
    # Core geometry
    def barycentric_coords_xy(xy, face_id) → np.ndarray
    def interpolate_height(xy, face_id, bary) → float
    def interpolate_attribute(bary, face_id, attr_array) → float
    def triangle_normal(face_id) → np.ndarray
    
    # Terrain properties
    def face_slope(face_id) → float       # 0-90°
    def face_aspect(face_id) → float      # 0-360°
    
    # Search queries
    def elevation_at(xy) → dict
    def nearest_surface_point(xyz) → dict
    def find_containing_triangle(xy) → (face_id, bary)
    
    # Path finding
    def shortest_path_dijkstra(start, end, max_slope=None) → List[int]
    def shortest_path_polyline(path) → np.ndarray
    def compute_vertex_slopes() → np.ndarray
    
    # Contours
    def contours(z_levels) → Dict[float, List[np.ndarray]]
```

### Utility Functions

```python
def load_point_cloud(filename) → np.ndarray
    """Load from CSV (x,y,z,r,g,b) or XYZ (space-separated)"""

def clean_point_cloud(points, z_clip=None, statistical_filter=True, stat_threshold=3.0) → np.ndarray
    """Remove outliers using z-clipping and statistical filtering"""

def downsample_voxel_grid(points, grid_size) → np.ndarray
    """3D voxel grid downsampling, keep centroid of each cell"""

def build_tin(points) → (vertices, faces)
    """Build 2.5D TIN via Delaunay triangulation on XY plane"""
```

## Example Usage

```python
from terrain_mesh import *
import numpy as np

# 1. Load and prepare point cloud
points = load_point_cloud("mountain.csv")
cleaned = clean_point_cloud(points, z_clip=(0, 1000), statistical_filter=True)
downsampled = downsample_voxel_grid(cleaned, grid_size=2.0)  # 2m voxels

# 2. Build mesh
vertices, faces = build_tin(downsampled)
mesh = TerrainMesh(vertices, faces, grid_size=5.0)

# 3. Query elevation at trail location
loc = np.array([500.0, 600.0])  # XY coordinates
elev = mesh.elevation_at(loc)
print(f"Elevation: {elev['z']:.1f}m, slope: {elev['slope']:.1f}°")

# 4. Find nearest surface point (e.g., aircraft position)
aircraft = np.array([500.0, 600.0, 2000.0])
nearest = mesh.nearest_surface_point(aircraft)
print(f"Ground clearance: {nearest['vertical_distance']:.1f}m")

# 5. Plan hiking route
trailhead = 0  # vertex ID
summit = 1000  # vertex ID
path = mesh.shortest_path_dijkstra(trailhead, summit, max_slope=20.0)
if path:
    route_3d = mesh.shortest_path_polyline(path)
    distance = sum(np.linalg.norm(np.diff(route_3d, axis=0)))
    print(f"Route distance: {distance:.1f}m")

# 6. Generate map contours
elevations = np.linspace(0, 1000, 20)
contours = mesh.contours(elevations)
for z, segments in contours.items():
    print(f"Contour at {z:.0f}m: {len(segments)} segments")
```

## Testing

All functionality is unit-tested:

```bash
python3 -m pytest test_terrain_mesh.py -v
```

Results: **15 tests PASSED**
- Point cloud processing (3 tests)
- Barycentric coordinates (3 tests)
- Interpolation (2 tests)
- Slope/aspect (2 tests)
- Queries (2 tests)
- Path finding (1 test)
- Contours (1 test)

## Performance Notes

**Mesh statistics** (on your 8,430-point mountain):
- Vertices: 8,020
- Faces: 15,924
- Grid bins: 1,550 cells
- Typical query time: ~0.1 ms (elevation lookup via grid)

**Complexity analysis**:
- Elevation lookup: **O(1)** average (grid-binned)
- Nearest surface: **O(1)** average
- Shortest path: **O(V log V + E)** Dijkstra
- Contours: **O(F)** face iteration

## Assumptions & Limitations

✓ **2.5D terrain**: Single height per (x,y) - no caves/overhangs  
✓ **Normalized coordinates**: Input data is in [−1, 1] range  
✓ **Robust numerical precision**: Uses double-precision throughout  

⚠ **Grid-based indexing**: Works best with uniform point density  
⚠ **XY-dominated queries**: Z is strictly interpolated (no true 3D search)

## File Structure

```
├── terrain_mesh.py        # Core implementation (500+ lines)
├── demo.py                # Complete usage example
├── test_terrain_mesh.py   # Unit tests (15 tests)
└── README.md              # This file
```

## Dependencies

```
scipy>=1.0.0      # Delaunay triangulation
numpy>=1.15.0     # Numerical computing
pytest>=6.0.0     # Testing (optional)
```

Install:
```bash
pip3 install scipy numpy pytest
```

## Author

Built for geometric search in point cloud terrain models.

---

*Last updated: January 2026*
