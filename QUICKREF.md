# Quick Reference Guide

## Installation

```bash
pip3 install scipy numpy pytest
```

## 30-Second Quick Start

```python
from terrain_mesh import *
import numpy as np

# 1. Load and prepare
points = load_point_cloud("mountain.csv")
cleaned = clean_point_cloud(points, statistical_filter=True)
downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)

# 2. Build mesh
vertices, faces = build_tin(downsampled)
mesh = TerrainMesh(vertices, faces)

# 3. Query!
elev = mesh.elevation_at(np.array([0.5, 0.5]))
print(f"Height: {elev['z']:.3f}, Slope: {elev['slope']:.1f}°")
```

## Common Tasks

### Find elevation at a location
```python
result = mesh.elevation_at(np.array([x, y]))
if result:
    print(f"z={result['z']:.3f}, slope={result['slope']:.1f}°, aspect={result['aspect']:.1f}°")
```

### Check aircraft clearance
```python
result = mesh.nearest_surface_point(np.array([x, y, altitude]))
clearance = result['vertical_distance']
if clearance < 100:
    print("WARNING: Low clearance!")
```

### Plan a hiking trail
```python
path = mesh.shortest_path_dijkstra(start_vertex, end_vertex, max_slope=20)
if path:
    route = mesh.shortest_path_polyline(path)
    distance = sum(np.linalg.norm(np.diff(route, axis=0)))
    print(f"Route: {distance:.1f}m")
```

### Generate map contours
```python
z_levels = np.linspace(z_min, z_max, 20)
contours = mesh.contours(z_levels)
for z, segments in contours.items():
    print(f"Contour at {z:.0f}: {len(segments)} segments")
```

### Analyze terrain properties
```python
slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
aspects = np.array([mesh.face_aspect(i) for i in range(len(mesh.F))])
print(f"Mean slope: {slopes.mean():.1f}°")
print(f"Steep areas: {np.sum(slopes > 30)} faces")
```

## API Cheat Sheet

```python
# Mesh creation
mesh = TerrainMesh(vertices, faces, grid_size=0.05)

# Geometry
bary = mesh.barycentric_coords_xy(xy, face_id)          # [λ₀, λ₁, λ₂]
z = mesh.interpolate_height(xy, face_id, bary)         # Interpolate Z
val = mesh.interpolate_attribute(bary, face_id, attrs)  # Interpolate any attr

# Terrain properties  
slope = mesh.face_slope(face_id)                        # Degrees
aspect = mesh.face_aspect(face_id)                      # Degrees (0-360)

# Queries
elev_dict = mesh.elevation_at(xy)                       # {z, slope, aspect}
nearest = mesh.nearest_surface_point(xyz)               # {foot_point, distance}
face_id, bary = mesh.find_containing_triangle(xy)       # Find triangle

# Pathfinding
path = mesh.shortest_path_dijkstra(v1, v2, max_slope=20)
polyline = mesh.shortest_path_polyline(path)

# Contours
contours_dict = mesh.contours(z_levels)                 # z → segments

# Analysis
slopes = mesh.compute_vertex_slopes()                   # Per-vertex average slope
```

## Testing

```bash
# Run unit tests
python3 -m pytest test_terrain_mesh.py -v

# Expected: 15 tests PASSED
```

## Performance Tips

1. **Adjust downsampling**: Smaller grid → more detail but slower
   ```python
   downsampled = downsample_voxel_grid(cleaned, grid_size=0.01)  # Fine
   downsampled = downsample_voxel_grid(cleaned, grid_size=0.05)  # Coarse
   ```

2. **Grid size for queries**: Balance between memory and speed
   ```python
   mesh = TerrainMesh(vertices, faces, grid_size=0.02)  # Finer grid = faster lookup
   ```

3. **Batch queries**: Process many locations efficiently
   ```python
   results = [mesh.elevation_at(xy) for xy in locations]  # O(n) time
   ```

4. **Slope constraints**: Prune expensive paths
   ```python
   path = mesh.shortest_path_dijkstra(v1, v2, max_slope=15)  # Faster if constrained
   ```

## Data Formats Supported

### Input
- **CSV**: `x,y,z,r,g,b` (header in first row)
- **XYZ**: Space-separated `x y z` (no header)
- **PLY/OBJ**: Requires custom loader

### Coordinates
- Normalized: [-1, 1] range (your data)
- Real-world: Scale before/after processing
  ```python
  scale = 100  # meters per unit
  downsampled = downsampled * scale
  ```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Many points outside mesh | Lower downsampling threshold; check XY bounds |
| Slow queries | Increase mesh grid_size; reduce query volume |
| No path found with constraint | Loosen max_slope threshold |
| Numerical errors | Use double precision (default) |
| Memory issues | Downsample more aggressively |

## File Guide

| File | Purpose |
|------|---------|
| `terrain_mesh.py` | Core implementation |
| `demo.py` | Basic usage example |
| `examples.py` | Advanced practical examples |
| `test_terrain_mesh.py` | Unit tests |
| `README.md` | Full documentation |
| `QUICKREF.md` | This file |

## Key Formulas

**Slope (degrees)**:
$$\text{slope} = \arccos(|\mathbf{n} \cdot \mathbf{z}|) \times \frac{180}{\pi}$$

**Aspect (degrees from north)**:
$$\text{aspect} = \arctan2(n_x, n_y) \times \frac{180}{\pi}$$

**Barycentric interpolation**:
$$P = \lambda_0 V_0 + \lambda_1 V_1 + \lambda_2 V_2$$
where $\lambda_0 + \lambda_1 + \lambda_2 = 1$

**Contour intersection**:
For edge $e$ from $z_1$ to $z_2$, crossing level $z$:
$$t = \frac{z - z_1}{z_2 - z_1}, \quad P = P_1 + t(P_2 - P_1)$$

## Example Output

```
Input: 8,430 raw photogrammetry points
After cleaning: 8,430 points
After downsampling: 8,020 points

TIN mesh:
  Vertices: 8,020
  Triangles: 15,924
  Grid bins: 1,550 cells

Terrain:
  Min elevation: 0.0078
  Max elevation: 0.9451
  Mean slope: 83.91°
  Steep (>30°): 98.3% of surface

Queries:
  Elevation at (0.3, 0.3): z=0.2748, slope=15.7°
  Nearest surface from (0.3, 0.3, 1.0): distance=0.7252m
  Hiking path (unconstrained): 75 vertices, 3.357m
  Contours (8 levels): 21,441 segments
```

## Resources

- **Delaunay triangulation**: scipy.spatial.Delaunay
- **Barycentric coords**: Computing Gems I (Akenine-Möller et al.)
- **Shortest paths**: Dijkstra's algorithm (1959)
- **Terrain analysis**: DEM processing standards

---

*Quick reference for 2.5D terrain mesh geometric search*
