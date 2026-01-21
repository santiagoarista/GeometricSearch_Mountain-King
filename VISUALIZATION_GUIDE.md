# Visualization Guide

Complete guide to visualizing your terrain mesh results.

## Quick Start

Generate all visualizations:
```bash
python3 visualize.py
```

This creates a `visualizations/` folder with 10 publication-quality PNG images.

## Individual Visualization Functions

### 1. Elevation Heatmap
```python
from visualize import plot_elevation_heatmap
fig, ax = plot_elevation_heatmap(mesh)
plt.show()  # or fig.savefig('elevation.png')
```
Shows terrain elevation as a color gradient:
- **Viridis colormap**: Purple (low) → Yellow (high)
- **Use case**: Quickly identify peaks and valleys

### 2. Slope Heatmap
```python
from visualize import plot_slope_heatmap
fig, ax = plot_slope_heatmap(mesh)
plt.show()
```
Visualizes terrain steepness:
- **Red** = Steep (>45°)
- **Yellow** = Moderate (15-30°)
- **Green** = Gentle (<5°)
- **Use case**: Identify hazardous or easy-to-traverse areas

### 3. Aspect Heatmap
```python
from visualize import plot_aspect_heatmap
fig, ax = plot_aspect_heatmap(mesh)
plt.show()
```
Shows which direction slopes face:
- **Red** = East (90°)
- **Green** = North (0°)
- **Blue** = West (270°)
- **Use case**: Sun exposure, wind exposure analysis

### 4. Contour Map
```python
from visualize import plot_contours
fig, ax = plot_contours(mesh, num_levels=12)
plt.show()
```
Traditional topographic contours:
- Each line is an elevation level
- Tighter lines = steeper terrain
- **Use case**: Classic map style, easy navigation planning

### 5. 3D Mesh
```python
from visualize import plot_mesh_3d
fig, ax = plot_mesh_3d(mesh)
plt.show()
```
Full 3D terrain visualization:
- Triangles rendered in 3D
- Colors by elevation
- **Use case**: Understanding overall terrain shape

### 6. 2D Mesh Projection
```python
from visualize import plot_mesh_2d
fig, ax = plot_mesh_2d(mesh)
plt.show()
```
XY projection of all triangles:
- Shows mesh structure
- Colors by elevation
- **Use case**: Inspecting triangulation quality

### 7. Elevation Profile
```python
from visualize import plot_elevation_profile
start = np.array([-0.8, 0.1])
end = np.array([0.8, 0.8])
fig, axes = plot_elevation_profile(mesh, start, end, num_samples=100)
plt.show()
```
Cross-section along a path:
- **Top plot**: Elevation changes along path
- **Bottom plot**: Slope steepness
- **Use case**: Trail analysis, hiking difficulty

### 8. Shortest Path
```python
from visualize import plot_shortest_path
start_v = np.argmin(mesh.V[:, 2])  # lowest vertex
end_v = np.argmax(mesh.V[:, 2])    # highest vertex
fig, ax = plot_shortest_path(mesh, start_v, end_v, max_slope=20)
plt.show()
```
Route visualization:
- **Red line**: Optimal path
- **Green marker**: Start point
- **Red star**: End point
- **Use case**: Route planning, hiking trails

### 9. Slope Distribution
```python
from visualize import plot_slope_distribution
fig, ax = plot_slope_distribution(mesh)
plt.show()
```
Histogram of slope values:
- Mean and median marked
- **Use case**: Terrain difficulty assessment

### 10. Aspect Rose Diagram
```python
from visualize import plot_aspect_distribution
fig, ax = plot_aspect_distribution(mesh)
plt.show()
```
Polar histogram of aspect directions:
- N/S/E/W labeled
- **Use case**: Exposure analysis, shelter assessment

### 11. Comprehensive Summary
```python
from visualize import plot_terrain_summary
fig = plot_terrain_summary(mesh)
plt.show()
```
All-in-one view:
- 6 subplots covering all major visualizations
- Statistics summary panel
- **Use case**: Quick overview, presentations

## Generated Files

After running `python3 visualize.py`, you'll get:

```
visualizations/
├── 01_terrain_summary.png         (6-panel overview)
├── 02_elevation_heatmap.png       (Elevation colors)
├── 03_slope_heatmap.png           (Slope colors)
├── 04_aspect_heatmap.png          (Aspect directions)
├── 05_contours.png                (Topographic lines)
├── 06_slope_distribution.png      (Slope histogram)
├── 07_aspect_rose.png             (Polar histogram)
├── 08_mesh_2d.png                 (XY projection)
├── 09_elevation_profile.png       (Cross-section)
└── 10_shortest_path.png           (Route visualization)
```

## Custom Visualizations

### Create your own elevation profile
```python
import numpy as np
from visualize import plot_elevation_profile

# Define your own path
start = np.array([0.0, 0.0])
end = np.array([0.5, 0.5])

fig, axes = plot_elevation_profile(mesh, start, end, num_samples=200)
fig.savefig('my_profile.png', dpi=200)
```

### Customize contour levels
```python
import numpy as np
from terrain_mesh import TerrainMesh

# Create specific elevation levels
z_min = mesh.V[:, 2].min()
z_max = mesh.V[:, 2].max()

# Custom levels: e.g., every 0.05 units
z_levels = np.arange(z_min, z_max, 0.05)
contours = mesh.contours(z_levels)
```

### Combine multiple visualizations
```python
import matplotlib.pyplot as plt
from visualize import plot_elevation_heatmap, plot_slope_heatmap

fig, axes = plt.subplots(1, 2, figsize=(16, 7))

# Elevation
triangles = mesh.V[mesh.F]
# ... plot elevation on axes[0]

# Slope
# ... plot slope on axes[1]

plt.tight_layout()
plt.savefig('comparison.png', dpi=200)
```

## Usage Examples

### Find steepest areas
```python
slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
steep_faces = np.where(slopes > 60)[0]
steep_triangles = mesh.V[mesh.F[steep_faces]]
# Highlight these in visualization
```

### Identify sunny slopes (south-facing)
```python
aspects = np.array([mesh.face_aspect(i) for i in range(len(mesh.F))])
sunny = np.where((aspects > 135) & (aspects < 225))[0]  # South-facing
```

### Find flattest areas (good campsites)
```python
slopes = np.array([mesh.face_slope(i) for i in range(len(mesh.F))])
flat_areas = np.where(slopes < 10)[0]
```

## Interactive Visualization

For interactive exploration, you can use Jupyter notebooks:

```python
# In Jupyter cell:
from visualize import plot_elevation_heatmap
import matplotlib.pyplot as plt

fig, ax = plot_elevation_heatmap(mesh)
plt.show()
```

Then interact with the plot directly in the notebook.

## Export for GIS

To export contours as shapefiles (requires additional libraries):

```python
# Pseudo-code for exporting to GIS format
import fiona
from shapely.geometry import LineString

contours = mesh.contours(z_levels)

features = []
for z, segments in contours.items():
    for segment in segments:
        geom = LineString(segment)
        features.append({
            'geometry': mapping(geom),
            'properties': {'elevation': z}
        })

# Write to shapefile
with fiona.open('contours.shp', 'w', driver='ESRI Shapefile',
                crs=fiona.crs.from_epsg(4326),
                schema={'geometry': 'LineString', 
                        'properties': [('elevation', 'float')]}) as dst:
    for f in features:
        dst.write(f)
```

## 3D Visualization with Plotly

For interactive 3D plots in browser:

```bash
pip3 install plotly
```

```python
import plotly.graph_objects as go

# Create 3D surface
x = mesh.V[:, 0]
y = mesh.V[:, 1]
z = mesh.V[:, 2]

fig = go.Figure(data=[go.Scatter3d(x=x, y=y, z=z, mode='markers')])
fig.show()

# Or with triangulation:
fig = go.Figure(data=[go.Mesh3d(x=x, y=y, z=z, opacity=0.7)])
fig.show()
```

## Tips for Publication

1. **High DPI**: Use `dpi=300` for print
   ```python
   fig.savefig('terrain.png', dpi=300, bbox_inches='tight')
   ```

2. **Vector format**: Save as PDF/SVG for scaling
   ```python
   fig.savefig('terrain.pdf')  # Vector format
   ```

3. **Colorblind-friendly**: Use perceptually uniform colormaps
   ```python
   # Instead of 'viridis' (good default)
   # Use 'cividis' or 'turbo' for publication
   ```

4. **Add legends and scale bars** in custom plots

5. **Consistent styling**:
   ```python
   plt.style.use('seaborn-v0_8-darkgrid')
   # or
   plt.style.use('ggplot')
   ```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Empty plots | Check mesh has vertices/faces |
| Slow rendering | Reduce num_levels in contours |
| Memory error | Process smaller meshes first |
| Colors too dark/bright | Adjust colormap normalization |

## Next Steps

1. **Generate visualizations**: `python3 visualize.py`
2. **Explore images** in `visualizations/` folder
3. **Customize** for your analysis
4. **Export** for reports/presentations
5. **Share** with colleagues/stakeholders

---

See [visualize.py](visualize.py) for complete function reference.
