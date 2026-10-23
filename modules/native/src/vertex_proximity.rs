// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use pyo3::prelude::*;
use std::collections::VecDeque;

#[pyclass]
pub struct VertexProximity {
    vert_coords: Vec<[f64; 3]>,
    vert_neighbors: Vec<Vec<usize>>,
    vert_hidden: Vec<bool>,
}

impl VertexProximity {
    fn distance_squared(a: &[f64; 3], b: &[f64; 3]) -> f64 {
        let delta_x = a[0] - b[0];
        let delta_y = a[1] - b[1];
        let delta_z = a[2] - b[2];
        delta_x * delta_x + delta_y * delta_y + delta_z * delta_z
    }

    fn select_all(&self, base_coords: &[[f64; 3]], radius_squared: f64) -> Vec<usize> {
        self.vert_coords
            .iter()
            .enumerate()
            .filter(|(vert, co)| {
                !self.vert_hidden[*vert]
                    && base_coords
                        .iter()
                        .any(|base_co| Self::distance_squared(co, base_co) <= radius_squared)
            })
            .map(|(vert, _)| vert)
            .collect()
    }

    fn select_connected(&self, base_indices: &[usize], base_coords: &[[f64; 3]], radius_squared: f64) -> Vec<usize> {
        let vert_count = self.vert_coords.len();
        let mut selected = vec![false; vert_count];

        for (&start, origin_co) in base_indices.iter().zip(base_coords.iter()) {
            let mut visited = vec![false; vert_count];
            let mut queue = VecDeque::new();

            visited[start] = true;
            queue.push_back(start);

            while let Some(vert) = queue.pop_front() {
                if !self.vert_hidden[vert]
                    && Self::distance_squared(&self.vert_coords[vert], origin_co) <= radius_squared
                {
                    selected[vert] = true;

                    for &neighbor in &self.vert_neighbors[vert] {
                        if !visited[neighbor] && !self.vert_hidden[neighbor] {
                            visited[neighbor] = true;
                            queue.push_back(neighbor);
                        }
                    }
                }
            }
        }

        selected
            .iter()
            .enumerate()
            .filter_map(|(vert, &is_selected)| if is_selected { Some(vert) } else { None })
            .collect()
    }
}

#[pymethods]
impl VertexProximity {
    #[new]
    pub fn new(vert_coords: Vec<[f64; 3]>, vert_neighbors: Vec<Vec<usize>>, vert_hidden: Vec<bool>) -> Self {
        Self {
            vert_coords,
            vert_neighbors,
            vert_hidden,
        }
    }

    pub fn compute(
        &self,
        base_indices: Vec<usize>,
        base_coords: Vec<[f64; 3]>,
        radius: f64,
        connected_only: bool,
    ) -> Vec<usize> {
        let radius_squared = radius * radius;

        if connected_only {
            self.select_connected(&base_indices, &base_coords, radius_squared)
        } else {
            self.select_all(&base_coords, radius_squared)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    fn proximity(mesh: &TestMesh, vert_hidden: Vec<bool>) -> VertexProximity {
        VertexProximity::new(mesh.positions.clone(), mesh.vert_neighbors(), vert_hidden)
    }

    #[test]
    fn vertices_within_the_radius_of_a_base_vertex_are_selected() {
        let grid = TestMesh::grid(4, 1);
        let proximity = proximity(&grid, none_hidden(10));

        assert_eq!(
            proximity.compute(vec![0], vec![grid.positions[0]], 1.0, false),
            vec![0, 1, 5]
        );
        assert_eq!(
            sorted(proximity.compute(vec![0], vec![grid.positions[0]], 1.5, false)),
            vec![0, 1, 5, 6]
        );
    }

    #[test]
    fn each_base_vertex_has_its_own_radius() {
        let grid = TestMesh::grid(4, 1);
        let proximity = proximity(&grid, none_hidden(10));
        let bases = vec![grid.positions[0], grid.positions[4]];

        assert_eq!(proximity.compute(vec![0, 4], bases, 1.0, false), vec![0, 1, 3, 4, 5, 9]);
    }

    #[test]
    fn connected_only_leaves_out_a_nearby_vertex_on_another_part() {
        let parts = TestMesh::grid(1, 1).joined(TestMesh::grid(1, 1).translated([1.5, 0.0, 0.0]));
        let proximity = proximity(&parts, none_hidden(8));
        let base = vec![parts.positions[0]];

        assert_eq!(
            proximity.compute(vec![0], base.clone(), 2.0, false),
            vec![0, 1, 2, 3, 4, 6]
        );
        assert_eq!(proximity.compute(vec![0], base, 2.0, true), vec![0, 1, 2, 3]);
    }

    // The connected search walks only through vertices inside the radius. A vertex inside
    // the radius that can only be reached through a vertex outside the radius is left out.
    #[test]
    fn connected_only_stops_at_vertices_outside_the_radius() {
        let positions = vec![[0.0, 0.0, 0.0], [5.0, 0.0, 0.0], [0.5, 0.0, 0.0], [0.0, 2.0, 0.0]];
        let mesh = TestMesh::new(positions, vec![vec![0, 1, 2, 3]]);
        let proximity = proximity(&mesh, none_hidden(4));

        assert_eq!(proximity.compute(vec![0], vec![[0.0; 3]], 1.0, false), vec![0, 2]);
        assert_eq!(proximity.compute(vec![0], vec![[0.0; 3]], 1.0, true), vec![0]);
    }

    #[test]
    fn hidden_vertices_are_not_selected_and_are_not_walked_through() {
        let grid = TestMesh::grid(3, 1);
        let proximity = proximity(&grid, hidden(8, &[1, 5]));
        let base = vec![grid.positions[0]];

        assert_eq!(proximity.compute(vec![0], base.clone(), 2.5, false), vec![0, 2, 4, 6]);
        assert_eq!(proximity.compute(vec![0], base, 2.5, true), vec![0, 4]);
    }
}
