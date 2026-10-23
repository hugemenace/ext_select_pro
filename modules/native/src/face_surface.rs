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

// A face whose normal has a squared length below this has no direction, and is skipped.
const MIN_NORMAL_LENGTH_SQUARED: f64 = 1e-8;
// Values may exceed a threshold by this much, to allow for floating-point error.
const THRESHOLD_SLACK: f64 = 1e-6;
// A gap face is filled if it shares at least this many edges with the selection.
const MIN_TOUCHING_EDGES: usize = 2;

#[pyclass]
pub struct FaceSurface {
    face_edges: Vec<Vec<usize>>,
    edge_faces: Vec<Vec<usize>>,
    face_normals: Vec<[f64; 3]>,
    face_areas: Vec<f64>,
    face_perimeters: Vec<f64>,
    face_average_corner_angles: Vec<f64>,
    edge_flags: Vec<u8>,
    face_hidden: Vec<bool>,
}

impl FaceSurface {
    // Each edge's marks are bit flags, and an edge with any of the boundary flags is a boundary.
    fn edge_is_boundary(&self, edge: usize, boundary_flags: u8) -> bool {
        self.edge_flags[edge] & boundary_flags != 0
    }

    fn normal_angle(first_normal: &[f64; 3], second_normal: &[f64; 3]) -> f64 {
        let dot = first_normal[0] * second_normal[0]
            + first_normal[1] * second_normal[1]
            + first_normal[2] * second_normal[2];
        let first_length =
            (first_normal[0] * first_normal[0] + first_normal[1] * first_normal[1] + first_normal[2] * first_normal[2])
                .sqrt();
        let second_length = (second_normal[0] * second_normal[0]
            + second_normal[1] * second_normal[1]
            + second_normal[2] * second_normal[2])
            .sqrt();
        let cosine = (dot / (first_length * second_length)).clamp(-1.0, 1.0);

        cosine.acos()
    }
}

#[pymethods]
impl FaceSurface {
    #[new]
    pub fn new(
        face_edges: Vec<Vec<usize>>,
        edge_faces: Vec<Vec<usize>>,
        face_normals: Vec<[f64; 3]>,
        face_areas: Vec<f64>,
        face_perimeters: Vec<f64>,
        face_average_corner_angles: Vec<f64>,
        edge_flags: Vec<u8>,
        face_hidden: Vec<bool>,
    ) -> Self {
        Self {
            face_edges,
            edge_faces,
            face_normals,
            face_areas,
            face_perimeters,
            face_average_corner_angles,
            edge_flags,
            face_hidden,
        }
    }

    pub fn flood_fill_boundary(&self, seed_faces: Vec<usize>, boundary_flags: u8) -> Vec<usize> {
        let face_count = self.face_edges.len();
        let mut visited = vec![false; face_count];
        let mut result = Vec::new();
        let mut queue = VecDeque::new();

        for seed in &seed_faces {
            if *seed < face_count && !visited[*seed] && !self.face_hidden[*seed] {
                visited[*seed] = true;
                queue.push_back(*seed);
            }
        }

        while let Some(face) = queue.pop_front() {
            result.push(face);

            for &edge in &self.face_edges[face] {
                if self.edge_is_boundary(edge, boundary_flags) {
                    continue;
                }
                for &neighbor in &self.edge_faces[edge] {
                    if !visited[neighbor] && !self.face_hidden[neighbor] {
                        visited[neighbor] = true;
                        queue.push_back(neighbor);
                    }
                }
            }
        }

        result
    }

    pub fn flood_fill_predictive(
        &self,
        seed_faces: Vec<usize>,
        angle_threshold: f64,
        area_range: f64,
        perimeter_range: f64,
        corner_angle_threshold: f64,
    ) -> Vec<usize> {
        let face_count = self.face_edges.len();
        let mut selected = vec![false; face_count];
        let mut processed = vec![false; face_count];
        let mut queue = VecDeque::new();

        for seed in &seed_faces {
            if *seed < face_count && !selected[*seed] && !self.face_hidden[*seed] {
                selected[*seed] = true;
                queue.push_back(*seed);
            }
        }

        while let Some(face) = queue.pop_front() {
            if processed[face] {
                continue;
            }
            processed[face] = true;

            let face_normal = &self.face_normals[face];
            let face_normal_length_squared =
                face_normal[0] * face_normal[0] + face_normal[1] * face_normal[1] + face_normal[2] * face_normal[2];

            if face_normal_length_squared < MIN_NORMAL_LENGTH_SQUARED {
                continue;
            }

            let face_area = self.face_areas[face];
            let face_perimeter = self.face_perimeters[face];
            let face_corner_angle = self.face_average_corner_angles[face];

            let mut neighbors: Vec<usize> = Vec::new();
            for &edge in &self.face_edges[face] {
                for &neighbor in &self.edge_faces[edge] {
                    if neighbor != face && !selected[neighbor] && !processed[neighbor] && !self.face_hidden[neighbor] {
                        neighbors.push(neighbor);
                    }
                }
            }
            neighbors.sort_unstable();
            neighbors.dedup();

            for neighbor in neighbors {
                let neighbor_normal = &self.face_normals[neighbor];
                let neighbor_normal_length_squared = neighbor_normal[0] * neighbor_normal[0]
                    + neighbor_normal[1] * neighbor_normal[1]
                    + neighbor_normal[2] * neighbor_normal[2];

                if neighbor_normal_length_squared < MIN_NORMAL_LENGTH_SQUARED {
                    continue;
                }

                if Self::normal_angle(face_normal, neighbor_normal) > angle_threshold + THRESHOLD_SLACK {
                    continue;
                }

                let neighbor_area = self.face_areas[neighbor];
                if face_area > 0.0 && neighbor_area > 0.0 {
                    let ratio = face_area.max(neighbor_area) / face_area.min(neighbor_area);
                    if ratio > area_range + THRESHOLD_SLACK {
                        continue;
                    }
                }

                let neighbor_perimeter = self.face_perimeters[neighbor];
                if face_perimeter > 0.0 && neighbor_perimeter > 0.0 {
                    let ratio = face_perimeter.max(neighbor_perimeter) / face_perimeter.min(neighbor_perimeter);
                    if ratio > perimeter_range + THRESHOLD_SLACK {
                        continue;
                    }
                }

                if (face_corner_angle - self.face_average_corner_angles[neighbor]).abs()
                    > corner_angle_threshold + THRESHOLD_SLACK
                {
                    continue;
                }

                selected[neighbor] = true;
                queue.push_back(neighbor);
            }
        }

        (0..face_count).filter(|&face| selected[face]).collect()
    }

    pub fn fill_gaps(&self, selected_faces: Vec<usize>, angle_threshold: f64) -> Vec<usize> {
        let face_count = self.face_edges.len();
        let mut selected = vec![false; face_count];

        for &face in &selected_faces {
            if face < face_count {
                selected[face] = true;
            }
        }

        loop {
            let mut changed = false;

            for face in 0..face_count {
                if selected[face] || self.face_hidden[face] {
                    continue;
                }

                let face_normal = &self.face_normals[face];
                let face_normal_length_squared =
                    face_normal[0] * face_normal[0] + face_normal[1] * face_normal[1] + face_normal[2] * face_normal[2];

                if face_normal_length_squared < MIN_NORMAL_LENGTH_SQUARED {
                    continue;
                }

                let touching_edges = self.face_edges[face]
                    .iter()
                    .filter(|&&edge| {
                        self.edge_faces[edge]
                            .iter()
                            .any(|&neighbor| neighbor != face && selected[neighbor])
                    })
                    .count();

                if touching_edges < MIN_TOUCHING_EDGES {
                    continue;
                }

                let angle_ok = self.face_edges[face]
                    .iter()
                    .flat_map(|&edge| self.edge_faces[edge].iter().copied())
                    .filter(|&neighbor| neighbor != face && selected[neighbor])
                    .any(|neighbor| {
                        let neighbor_normal = &self.face_normals[neighbor];
                        let neighbor_normal_length_squared = neighbor_normal[0] * neighbor_normal[0]
                            + neighbor_normal[1] * neighbor_normal[1]
                            + neighbor_normal[2] * neighbor_normal[2];

                        neighbor_normal_length_squared >= MIN_NORMAL_LENGTH_SQUARED
                            && Self::normal_angle(face_normal, neighbor_normal) <= angle_threshold + THRESHOLD_SLACK
                    });

                if angle_ok {
                    selected[face] = true;
                    changed = true;
                }
            }

            if !changed {
                break;
            }
        }

        (0..face_count).filter(|&face| selected[face]).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, none_hidden, sorted};

    const CREASE: u8 = 1;
    const BEVEL: u8 = 2;
    const SEAM: u8 = 4;
    const SHARP: u8 = 8;
    const ANY: u8 = CREASE | BEVEL | SEAM | SHARP;

    fn surface(mesh: &TestMesh, edge_flags: Vec<u8>, face_hidden: Vec<bool>) -> FaceSurface {
        FaceSurface::new(
            mesh.face_edges(),
            mesh.edge_faces(),
            mesh.face_normals(),
            mesh.face_areas(),
            mesh.face_perimeters(),
            mesh.face_average_corner_angles(),
            edge_flags,
            face_hidden,
        )
    }

    fn flagged(mesh: &TestMesh, edges: &[[usize; 2]], flag: u8) -> Vec<u8> {
        let mut flags = vec![0; mesh.edges.len()];

        for &[first, second] in edges {
            flags[mesh.edge(first, second)] |= flag;
        }

        flags
    }

    #[test]
    fn the_flood_fill_stops_at_edges_with_the_chosen_mark() {
        let grid = TestMesh::grid(3, 1);
        let surface = surface(&grid, flagged(&grid, &[[1, 5]], SEAM), none_hidden(3));

        assert_eq!(surface.flood_fill_boundary(vec![0], SEAM), vec![0]);
        assert_eq!(surface.flood_fill_boundary(vec![0], ANY), vec![0]);
        assert_eq!(sorted(surface.flood_fill_boundary(vec![0], CREASE)), vec![0, 1, 2]);
        assert_eq!(sorted(surface.flood_fill_boundary(vec![0], SHARP)), vec![0, 1, 2]);
    }

    #[test]
    fn the_flood_fill_does_not_enter_hidden_faces() {
        let grid = TestMesh::grid(3, 1);
        let surface = surface(&grid, vec![0; grid.edges.len()], vec![false, true, false]);

        assert_eq!(surface.flood_fill_boundary(vec![0], ANY), vec![0]);
        assert!(surface.flood_fill_boundary(vec![1], ANY).is_empty());
    }

    #[test]
    fn the_predictive_fill_stops_at_a_sharp_change_of_angle() {
        let cube = TestMesh::cube();
        let surface = surface(&cube, vec![0; 12], none_hidden(6));
        let wide_open = 100.0;

        assert_eq!(
            surface.flood_fill_predictive(vec![1], 1.0, wide_open, wide_open, wide_open),
            vec![1]
        );
        assert_eq!(
            surface.flood_fill_predictive(vec![1], 1.6, wide_open, wide_open, wide_open),
            (0..6).collect::<Vec<_>>()
        );
    }

    // The area and perimeter ranges are the largest ratio allowed between a face and its neighbour.
    #[test]
    fn the_predictive_fill_stops_at_a_face_of_a_different_size() {
        let positions = vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [2.0, 0.0, 0.0],
            [5.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [1.0, 1.0, 0.0],
            [2.0, 1.0, 0.0],
            [5.0, 1.0, 0.0],
        ];
        let strip = TestMesh::new(positions, vec![vec![0, 1, 5, 4], vec![1, 2, 6, 5], vec![2, 3, 7, 6]]);
        let surface = surface(&strip, vec![0; strip.edges.len()], none_hidden(3));

        assert_eq!(surface.flood_fill_predictive(vec![0], 0.1, 2.0, 100.0, 0.1), vec![0, 1]);
        assert_eq!(
            surface.flood_fill_predictive(vec![0], 0.1, 3.0, 100.0, 0.1),
            vec![0, 1, 2]
        );
        assert_eq!(surface.flood_fill_predictive(vec![0], 0.1, 3.0, 1.5, 0.1), vec![0, 1]);
    }

    #[test]
    fn the_predictive_fill_stops_at_a_face_with_different_corners() {
        let positions = vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
            [2.0, 0.5, 0.0],
        ];
        let mesh = TestMesh::new(positions, vec![vec![0, 1, 2, 3], vec![1, 4, 2]]);
        let surface = surface(&mesh, vec![0; mesh.edges.len()], none_hidden(2));

        assert_eq!(surface.flood_fill_predictive(vec![0], 0.1, 100.0, 100.0, 0.5), vec![0]);
        assert_eq!(
            surface.flood_fill_predictive(vec![0], 0.1, 100.0, 100.0, 0.6),
            vec![0, 1]
        );
    }

    #[test]
    fn a_gap_bordered_by_two_selected_faces_is_filled() {
        let grid = TestMesh::grid(3, 3);
        let surface = surface(&grid, vec![0; grid.edges.len()], none_hidden(9));

        assert_eq!(surface.fill_gaps(vec![1, 3, 5, 7], 0.1), (0..9).collect::<Vec<_>>());
        assert_eq!(surface.fill_gaps(vec![0, 2], 0.1), vec![0, 1, 2]);
        assert_eq!(surface.fill_gaps(vec![0], 0.1), vec![0]);
    }

    // Filling the first gaps can make new ones, so the fill repeats until nothing changes.
    #[test]
    fn filling_repeats_until_no_gaps_are_left() {
        let grid = TestMesh::grid(3, 3);
        let surface = surface(&grid, vec![0; grid.edges.len()], none_hidden(9));

        assert_eq!(surface.fill_gaps(vec![0, 1, 3], 0.1), vec![0, 1, 3, 4]);
        assert_eq!(surface.fill_gaps(vec![0, 1, 2, 3, 6], 0.1), (0..9).collect::<Vec<_>>());
    }

    #[test]
    fn a_gap_at_a_sharp_angle_to_its_neighbours_is_not_filled() {
        let cube = TestMesh::cube();
        let surface = surface(&cube, vec![0; 12], none_hidden(6));
        let sides = vec![2, 3, 4, 5];

        assert_eq!(surface.fill_gaps(sides.clone(), 1.0), sides);
        assert_eq!(surface.fill_gaps(sides, 1.6), (0..6).collect::<Vec<_>>());
    }
}
