"""
2.5D Terrain Mesh (TIN) system for geometric search queries.
Handles point cloud processing, mesh generation, and spatial queries.
"""

import numpy as np
from scipy.spatial import Delaunay, distance
from typing import Tuple, List, Dict, Optional, Set
import heapq


class TerrainMesh:
    """
    2.5D Triangulated Irregular Network (TIN) for terrain representation.
    
    Attributes:
        V (np.ndarray): Vertices (N x 3) - x, y, z coordinates
        F (np.ndarray): Faces (M x 3) - triangle vertex indices
        adjacency (List[List[int]]): Per-face neighbor list (3 neighbors per face)
        vertex_to_faces (List[List[int]]): Per-vertex one-ring (incident triangles)
        grid_bins (Dict): Uniform grid for fast XY point-in-triangle lookup
        grid_size (float): Grid cell size for binning
    """
    
    def __init__(self, vertices: np.ndarray, faces: np.ndarray, grid_size: float = 0.05):
        """
        Initialize terrain mesh.
        
        Args:
            vertices: (N x 3) array of vertex coordinates
            faces: (M x 3) array of triangle indices
            grid_size: Grid cell size for spatial binning
        """
        self.V = vertices.astype(np.float64)
        self.F = faces.astype(np.int32)
        self.grid_size = grid_size
        
        # Build per-face adjacency (3 neighbors per triangle)
        self._build_adjacency()
        
        # Build per-vertex one-ring
        self._build_vertex_to_faces()
        
        # Build uniform grid for fast lookups
        self._build_grid()
    
    def _build_adjacency(self):
        """Build per-face neighbor adjacency list."""
        n_faces = len(self.F)
        self.adjacency = [[-1, -1, -1] for _ in range(n_faces)]
        
        # Map edges to faces
        edge_to_faces = {}
        for face_id, (v0, v1, v2) in enumerate(self.F):
            edges = [
                (min(v0, v1), max(v0, v1)),  # edge 0
                (min(v1, v2), max(v1, v2)),  # edge 1
                (min(v2, v0), max(v2, v0)),  # edge 2
            ]
            for edge_idx, edge in enumerate(edges):
                if edge not in edge_to_faces:
                    edge_to_faces[edge] = []
                edge_to_faces[edge].append((face_id, edge_idx))
        
        # Link adjacent faces
        for edge, face_list in edge_to_faces.items():
            if len(face_list) == 2:
                (f1, e1), (f2, e2) = face_list
                self.adjacency[f1][e1] = f2
                self.adjacency[f2][e2] = f1
    
    def _build_vertex_to_faces(self):
        """Build per-vertex one-ring (list of incident triangles)."""
        n_verts = len(self.V)
        self.vertex_to_faces = [[] for _ in range(n_verts)]
        for face_id, (v0, v1, v2) in enumerate(self.F):
            self.vertex_to_faces[v0].append(face_id)
            self.vertex_to_faces[v1].append(face_id)
            self.vertex_to_faces[v2].append(face_id)
    
    def _build_grid(self):
        """Build uniform grid binning for fast point-in-triangle queries."""
        # Get XY bounds
        xy = self.V[:, :2]
        min_xy = xy.min(axis=0)
        max_xy = xy.max(axis=0)
        
        # Create grid
        self.grid_min = min_xy
        self.grid_shape = np.ceil((max_xy - min_xy) / self.grid_size).astype(int) + 1
        self.grid_bins = {}  # (grid_x, grid_y) -> list of face ids
        
        # Bin faces by their centroid
        for face_id, (v0, v1, v2) in enumerate(self.F):
            centroid = (self.V[v0, :2] + self.V[v1, :2] + self.V[v2, :2]) / 3.0
            grid_idx = self._xy_to_grid(centroid)
            key = tuple(grid_idx)
            if key not in self.grid_bins:
                self.grid_bins[key] = []
            self.grid_bins[key].append(face_id)
    
    def _xy_to_grid(self, xy: np.ndarray) -> np.ndarray:
        """Convert XY coordinate to grid index."""
        return ((xy - self.grid_min) / self.grid_size).astype(int)
    
    def _get_candidate_faces(self, xy: np.ndarray) -> List[int]:
        """Get candidate faces near XY coordinate using grid."""
        grid_idx = self._xy_to_grid(xy)
        candidates = set()
        
        # Check neighboring grid cells
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                key = tuple(grid_idx + np.array([dx, dy]))
                if key in self.grid_bins:
                    candidates.update(self.grid_bins[key])
        
        return list(candidates)
    
    def barycentric_coords_xy(self, xy: np.ndarray, face_id: int) -> Optional[np.ndarray]:
        """
        Compute barycentric coordinates for a point in XY plane of a triangle.
        
        Args:
            xy: 2D point (x, y)
            face_id: Triangle index
        
        Returns:
            Barycentric coordinates (lambda0, lambda1, lambda2) or None if outside triangle
        """
        v0, v1, v2 = self.F[face_id]
        p0 = self.V[v0, :2]
        p1 = self.V[v1, :2]
        p2 = self.V[v2, :2]
        
        # Compute vectors
        v0_v1 = p1 - p0
        v0_v2 = p2 - p0
        v0_p = xy - p0
        
        # Compute dot products
        dot00 = np.dot(v0_v1, v0_v1)
        dot01 = np.dot(v0_v1, v0_v2)
        dot02 = np.dot(v0_v1, v0_p)
        dot11 = np.dot(v0_v2, v0_v2)
        dot12 = np.dot(v0_v2, v0_p)
        
        # Compute barycentric coordinates
        inv_denom = 1.0 / (dot00 * dot11 - dot01 * dot01 + 1e-10)
        lambda1 = (dot11 * dot02 - dot01 * dot12) * inv_denom
        lambda2 = (dot00 * dot12 - dot01 * dot02) * inv_denom
        lambda0 = 1.0 - lambda1 - lambda2
        
        # Check if inside triangle
        if lambda0 >= -1e-9 and lambda1 >= -1e-9 and lambda2 >= -1e-9:
            return np.array([lambda0, lambda1, lambda2])
        
        return None
    
    def interpolate_height(self, xy: np.ndarray, face_id: int, bary: np.ndarray) -> float:
        """Interpolate height using barycentric coordinates."""
        v0, v1, v2 = self.F[face_id]
        z0, z1, z2 = self.V[v0, 2], self.V[v1, 2], self.V[v2, 2]
        return bary[0] * z0 + bary[1] * z1 + bary[2] * z2
    
    def interpolate_attribute(self, bary: np.ndarray, face_id: int, 
                             attr_array: np.ndarray) -> float:
        """Interpolate arbitrary attribute on triangle using barycentric coords."""
        v0, v1, v2 = self.F[face_id]
        return bary[0] * attr_array[v0] + bary[1] * attr_array[v1] + bary[2] * attr_array[v2]
    
    def triangle_normal(self, face_id: int) -> np.ndarray:
        """Compute normal vector of a triangle."""
        v0, v1, v2 = self.F[face_id]
        p0 = self.V[v0]
        p1 = self.V[v1]
        p2 = self.V[v2]
        
        edge1 = p1 - p0
        edge2 = p2 - p0
        normal = np.cross(edge1, edge2)
        
        norm = np.linalg.norm(normal)
        if norm > 1e-10:
            return normal / norm
        return np.array([0, 0, 1])
    
    def face_slope(self, face_id: int) -> float:
        """
        Compute slope of a triangle face.
        
        Returns:
            Slope in degrees (0-90)
        """
        normal = self.triangle_normal(face_id)
        # Slope = angle from vertical (z-axis)
        cos_angle = abs(normal[2])
        angle_rad = np.arccos(np.clip(cos_angle, 0, 1))
        return np.degrees(angle_rad)
    
    def face_aspect(self, face_id: int) -> float:
        """
        Compute aspect of a triangle face.
        
        Returns:
            Aspect in degrees (0-360), measured from north (positive Y)
            0° = North, 90° = East, 180° = South, 270° = West
        """
        normal = self.triangle_normal(face_id)
        # Aspect = azimuth of projection onto XY plane
        aspect_rad = np.arctan2(normal[0], normal[1])  # from +Y axis
        aspect_deg = np.degrees(aspect_rad)
        if aspect_deg < 0:
            aspect_deg += 360
        return aspect_deg
    
    def find_containing_triangle(self, xy: np.ndarray) -> Optional[Tuple[int, np.ndarray]]:
        """
        Find triangle whose XY projection contains the query point.
        
        Args:
            xy: 2D query point (x, y)
        
        Returns:
            (face_id, barycentric_coords) or None if not found
        """
        candidates = self._get_candidate_faces(xy)
        
        for face_id in candidates:
            bary = self.barycentric_coords_xy(xy, face_id)
            if bary is not None:
                return (face_id, bary)
        
        return None
    
    def elevation_at(self, xy: np.ndarray) -> Optional[Tuple[float, Dict]]:
        """
        Query elevation at XY coordinate.
        
        Args:
            xy: 2D query point (x, y)
        
        Returns:
            Dict with 'z', 'slope', 'aspect' or None if outside mesh
        """
        result = self.find_containing_triangle(xy)
        if result is None:
            return None
        
        face_id, bary = result
        z = self.interpolate_height(xy, face_id, bary)
        slope = self.face_slope(face_id)
        aspect = self.face_aspect(face_id)
        
        return {
            'z': z,
            'slope': slope,
            'aspect': aspect,
            'face_id': face_id
        }
    
    def nearest_surface_point(self, query_3d: np.ndarray) -> Optional[Dict]:
        """
        Find nearest point on mesh surface to a 3D query point.
        
        Args:
            query_3d: 3D query point (x, y, z)
        
        Returns:
            Dict with 'foot_point' (3D), 'vertical_distance', 'face_id' or None
        """
        xy = query_3d[:2]
        
        result = self.find_containing_triangle(xy)
        if result is None:
            return None
        
        face_id, bary = result
        foot_z = self.interpolate_height(xy, face_id, bary)
        foot_point = np.array([xy[0], xy[1], foot_z])
        vertical_distance = query_3d[2] - foot_z
        
        return {
            'foot_point': foot_point,
            'vertical_distance': vertical_distance,
            'face_id': face_id
        }
    
    def compute_vertex_slopes(self) -> np.ndarray:
        """Compute average slope at each vertex."""
        n_verts = len(self.V)
        slopes = np.zeros(n_verts)
        
        for v in range(n_verts):
            incident_faces = self.vertex_to_faces[v]
            if incident_faces:
                face_slopes = [self.face_slope(f) for f in incident_faces]
                slopes[v] = np.mean(face_slopes)
            else:
                slopes[v] = 0
        
        return slopes
    
    def shortest_path_dijkstra(self, start_vertex: int, end_vertex: int,
                              max_slope: Optional[float] = None) -> Optional[List[int]]:
        """
        Find shortest path between vertices using Dijkstra's algorithm.
        
        Args:
            start_vertex: Starting vertex index
            end_vertex: Ending vertex index
            max_slope: Maximum allowed slope between adjacent vertices (degrees).
                      If None, all edges are allowed.
        
        Returns:
            List of vertex indices forming the path, or None if no path exists
        """
        if max_slope is not None:
            vertex_slopes = self.compute_vertex_slopes()
        
        # Build adjacency list for vertices
        n_verts = len(self.V)
        
        # Dijkstra's algorithm
        dist = [float('inf')] * n_verts
        dist[start_vertex] = 0
        parent = [-1] * n_verts
        pq = [(0, start_vertex)]  # (distance, vertex)
        visited = set()
        
        while pq:
            d, u = heapq.heappop(pq)
            
            if u in visited:
                continue
            visited.add(u)
            
            if u == end_vertex:
                break
            
            # Get neighbors from incident faces
            neighbors = set()
            for face_id in self.vertex_to_faces[u]:
                v0, v1, v2 = self.F[face_id]
                for v in [v0, v1, v2]:
                    if v != u:
                        neighbors.add(v)
            
            for v in neighbors:
                if v in visited:
                    continue
                
                # Check slope constraint
                if max_slope is not None:
                    slope = (vertex_slopes[u] + vertex_slopes[v]) / 2.0
                    if slope > max_slope:
                        continue
                
                # Compute 3D edge length
                edge_cost = np.linalg.norm(self.V[v] - self.V[u])
                new_dist = dist[u] + edge_cost
                
                if new_dist < dist[v]:
                    dist[v] = new_dist
                    parent[v] = u
                    heapq.heappush(pq, (new_dist, v))
        
        # Reconstruct path
        if dist[end_vertex] == float('inf'):
            return None
        
        path = []
        current = end_vertex
        while current != -1:
            path.append(current)
            current = parent[current]
        path.reverse()
        
        return path
    
    def shortest_path_polyline(self, path_vertices: List[int]) -> np.ndarray:
        """Convert vertex path to 3D polyline."""
        return np.array([self.V[v] for v in path_vertices])
    
    def contours(self, z_levels: np.ndarray) -> Dict[float, List[np.ndarray]]:
        """
        Generate contour lines for given elevation levels.
        
        Args:
            z_levels: Array of elevation values
        
        Returns:
            Dict mapping elevation -> list of polylines (each polyline is Nx2 in XY)
        """
        contours_dict = {}
        
        for z_level in z_levels:
            segments = []
            
            for face_id, (v0, v1, v2) in enumerate(self.F):
                z_vals = np.array([self.V[v0, 2], self.V[v1, 2], self.V[v2, 2]])
                
                # Find edges that cross the contour level
                edge_intersections = []
                
                for i in range(3):
                    vi = [v0, v1, v2][i]
                    vj = [v0, v1, v2][(i + 1) % 3]
                    zi = z_vals[i]
                    zj = z_vals[(i + 1) % 3]
                    
                    # Check if edge crosses level
                    if (zi - z_level) * (zj - z_level) <= 0 and zi != zj:
                        # Interpolate position
                        t = (z_level - zi) / (zj - zi)
                        xi = self.V[vi, :2]
                        xj = self.V[vj, :2]
                        intersection = xi + t * (xj - xi)
                        edge_intersections.append(intersection)
                
                # Triangle intersects contour at edge (or vertex coincidence)
                if len(edge_intersections) == 2:
                    segments.append(np.array(edge_intersections))
            
            # Connect segments into polylines (simplified)
            if segments:
                contours_dict[z_level] = segments
        
        return contours_dict


def load_point_cloud(filename: str) -> np.ndarray:
    """Load point cloud from CSV or XYZ file."""
    if filename.endswith('.csv'):
        # Skip header, load x, y, z columns
        data = np.loadtxt(filename, delimiter=',', skiprows=1, usecols=(0, 1, 2))
    else:
        # XYZ format: space-separated
        data = np.loadtxt(filename)
    
    return data


def clean_point_cloud(points: np.ndarray, z_clip: Tuple[float, float] = None,
                      statistical_filter: bool = True,
                      stat_threshold: float = 3.0) -> np.ndarray:
    """
    Clean point cloud by removing outliers.
    
    Args:
        points: (N x 3) array of points
        z_clip: (min, max) tuple to clip z values, or None
        statistical_filter: Use statistical outlier filter
        stat_threshold: Number of standard deviations for statistical filter
    
    Returns:
        Cleaned points
    """
    mask = np.ones(len(points), dtype=bool)
    
    # Z-clipping
    if z_clip is not None:
        z_min, z_max = z_clip
        mask &= (points[:, 2] >= z_min) & (points[:, 2] <= z_max)
    
    # Statistical filter on Z
    if statistical_filter:
        z = points[:, 2]
        z_mean = np.mean(z)
        z_std = np.std(z)
        mask &= np.abs(z - z_mean) <= stat_threshold * z_std
    
    return points[mask]


def downsample_voxel_grid(points: np.ndarray, grid_size: float) -> np.ndarray:
    """
    Downsample points using voxel grid (keep centroid of each cell).
    
    Args:
        points: (N x 3) array of points
        grid_size: Voxel size
    
    Returns:
        Downsampled points
    """
    # Get grid indices
    indices = (points / grid_size).astype(np.int32)
    
    # Group by grid cell
    unique_indices, inverse_indices = np.unique(indices, axis=0, return_inverse=True)
    
    # Compute centroids
    downsampled = []
    for i in range(len(unique_indices)):
        mask = inverse_indices == i
        downsampled.append(np.mean(points[mask], axis=0))
    
    return np.array(downsampled)


def build_tin(points: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Build 2.5D TIN using Delaunay triangulation.
    
    Args:
        points: (N x 3) cleaned and downsampled points
    
    Returns:
        (vertices, faces) where vertices is (N x 3) and faces is (M x 3)
    """
    # Delaunay triangulation on XY plane
    xy = points[:, :2]
    tri = Delaunay(xy)
    
    # Vertices already in 3D from input
    vertices = points
    faces = tri.simplices
    
    return vertices, faces
