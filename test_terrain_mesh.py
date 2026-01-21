"""
Unit tests for terrain mesh system.
"""

import numpy as np
import pytest
from terrain_mesh import (
    TerrainMesh, load_point_cloud, clean_point_cloud,
    downsample_voxel_grid, build_tin
)


class TestPointCloudProcessing:
    """Tests for point cloud loading and cleaning."""
    
    def test_load_csv(self):
        """Test loading CSV point cloud."""
        points = load_point_cloud("point_cloud.csv")
        assert points.shape[1] == 3
        assert len(points) > 0
    
    def test_clean_z_clip(self):
        """Test Z-clipping."""
        points = np.array([
            [0, 0, 0.1],
            [1, 1, 0.5],
            [2, 2, 0.9],
            [3, 3, 1.5],  # outlier
        ])
        cleaned = clean_point_cloud(points, z_clip=(0, 1.0), statistical_filter=False)
        assert len(cleaned) == 3
    
    def test_clean_statistical(self):
        """Test statistical outlier filter."""
        points = np.array([
            [0, 0, 0.1],
            [1, 1, 0.2],
            [2, 2, 0.15],
            [3, 3, 5.0],  # outlier
        ])
        cleaned = clean_point_cloud(points, z_clip=None, statistical_filter=True, 
                                   stat_threshold=1.0)
        assert len(cleaned) == 3
    
    def test_downsample(self):
        """Test voxel grid downsampling (gridding in 3D)."""
        points = np.array([
            [0.001, 0.001, 0.001],
            [0.009, 0.009, 0.009],  # same 3D grid cell as [0.001, 0.001, 0.001]
            [0.1, 0.1, 0.1],        # different 3D grid cell
        ])
        downsampled = downsample_voxel_grid(points, grid_size=0.02)
        # Two 3D voxels, so 2 centroids
        assert len(downsampled) == 2


class TestBarycentricCoords:
    """Tests for barycentric coordinate computation."""
    
    def test_barycentric_inside_triangle(self):
        """Test barycentric coords for point inside triangle."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 0],
            [0, 1, 0],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        # Point at centroid
        xy = np.array([1/3, 1/3])
        bary = mesh.barycentric_coords_xy(xy, 0)
        assert bary is not None
        assert np.allclose(bary, [1/3, 1/3, 1/3], atol=1e-6)
    
    def test_barycentric_outside_triangle(self):
        """Test barycentric coords for point outside triangle."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 0],
            [0, 1, 0],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        # Point outside
        xy = np.array([2.0, 2.0])
        bary = mesh.barycentric_coords_xy(xy, 0)
        assert bary is None
    
    def test_barycentric_vertex(self):
        """Test barycentric coords at vertices."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 0],
            [0, 1, 0],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        # At vertex 0
        xy = np.array([0, 0])
        bary = mesh.barycentric_coords_xy(xy, 0)
        assert bary is not None
        assert np.allclose(bary, [1, 0, 0], atol=1e-6)


class TestInterpolation:
    """Tests for height and attribute interpolation."""
    
    def test_height_interpolation(self):
        """Test height interpolation on triangle."""
        vertices = np.array([
            [0, 0, 0.0],
            [1, 0, 1.0],
            [0, 1, 2.0],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        # Centroid should interpolate
        xy = np.array([1/3, 1/3])
        bary = mesh.barycentric_coords_xy(xy, 0)
        z = mesh.interpolate_height(xy, 0, bary)
        expected_z = 1/3 * (0.0 + 1.0 + 2.0)
        assert np.isclose(z, expected_z)
    
    def test_attribute_interpolation(self):
        """Test attribute interpolation."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 0],
            [0, 1, 0],
        ])
        faces = np.array([[0, 1, 2]])
        attributes = np.array([0.0, 10.0, 20.0])
        mesh = TerrainMesh(vertices, faces)
        
        xy = np.array([1/3, 1/3])
        bary = mesh.barycentric_coords_xy(xy, 0)
        attr = mesh.interpolate_attribute(bary, 0, attributes)
        expected = 1/3 * (0.0 + 10.0 + 20.0)
        assert np.isclose(attr, expected)


class TestSlopeAspect:
    """Tests for slope and aspect computation."""
    
    def test_flat_triangle_slope(self):
        """Test slope of flat triangle."""
        vertices = np.array([
            [0, 0, 0.5],
            [1, 0, 0.5],
            [0, 1, 0.5],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        slope = mesh.face_slope(0)
        assert np.isclose(slope, 0, atol=1e-6)
    
    def test_vertical_triangle_slope(self):
        """Test slope of vertical triangle."""
        vertices = np.array([
            [0, 0, 0],
            [0, 0, 1],
            [1, 0, 0],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces)
        
        slope = mesh.face_slope(0)
        assert slope > 45  # Should be steep


class TestQueries:
    """Tests for elevation and nearest point queries."""
    
    def test_elevation_lookup(self):
        """Test elevation at XY coordinate."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 1],
            [0, 1, 2],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces, grid_size=0.1)
        
        xy = np.array([0.3, 0.3])
        result = mesh.elevation_at(xy)
        assert result is not None
        assert 'z' in result
        assert 'slope' in result
        assert 'aspect' in result
    
    def test_nearest_surface_point(self):
        """Test nearest surface point query."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 1],
            [0, 1, 2],
        ])
        faces = np.array([[0, 1, 2]])
        mesh = TerrainMesh(vertices, faces, grid_size=0.1)
        
        xyz = np.array([0.3, 0.3, 1.0])
        result = mesh.nearest_surface_point(xyz)
        assert result is not None
        assert 'foot_point' in result
        assert 'vertical_distance' in result
        assert result['foot_point'][0] == 0.3
        assert result['foot_point'][1] == 0.3
        assert result['vertical_distance'] > 0


class TestShortestPath:
    """Tests for Dijkstra shortest path."""
    
    def test_path_exists(self):
        """Test shortest path between adjacent vertices."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 1],
            [2, 0, 2],
            [0, 1, 0.5],
        ])
        faces = np.array([
            [0, 1, 3],
            [1, 2, 3],
        ])
        mesh = TerrainMesh(vertices, faces)
        
        path = mesh.shortest_path_dijkstra(0, 2)
        assert path is not None
        assert path[0] == 0
        assert path[-1] == 2


class TestContours:
    """Tests for contour line generation."""
    
    def test_contour_generation(self):
        """Test contour line generation."""
        vertices = np.array([
            [0, 0, 0],
            [1, 0, 1],
            [0, 1, 2],
            [1, 1, 1.5],
        ])
        faces = np.array([
            [0, 1, 2],
            [1, 2, 3],
        ])
        mesh = TerrainMesh(vertices, faces)
        
        z_levels = np.array([0.5, 1.0, 1.5])
        contours = mesh.contours(z_levels)
        
        for z_level in z_levels:
            assert z_level in contours


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
