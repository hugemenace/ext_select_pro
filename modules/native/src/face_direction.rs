// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::vector::{vector_dot, vector_normalize};
use pyo3::prelude::*;
use std::collections::{HashSet, VecDeque};

// Reference directions closer than this angle are the same direction.
const SAME_DIRECTION_ANGLE: f64 = 1e-6;

#[pyclass]
pub struct FaceDirection {
    face_normals: Vec<Option<[f64; 3]>>,
    face_adjacency: Vec<Vec<usize>>,
    face_hidden: Vec<bool>,
}

impl FaceDirection {
    fn angle_between(a: &[f64; 3], b: &[f64; 3]) -> f64 {
        vector_dot(*a, *b).clamp(-1.0, 1.0).acos()
    }

    fn build_references(normal: &[f64; 3], mirror_x: bool, mirror_y: bool, mirror_z: bool) -> Vec<[f64; 3]> {
        let x_multipliers: &[f64] = if mirror_x { &[-1.0, 1.0] } else { &[1.0] };
        let y_multipliers: &[f64] = if mirror_y { &[-1.0, 1.0] } else { &[1.0] };
        let z_multipliers: &[f64] = if mirror_z { &[-1.0, 1.0] } else { &[1.0] };

        let mut references = Vec::new();

        for &x in x_multipliers {
            for &y in y_multipliers {
                for &z in z_multipliers {
                    let candidate = [normal[0] * x, normal[1] * y, normal[2] * z];
                    if let Some(normalized) = vector_normalize(candidate) {
                        references.push(normalized);
                    }
                }
            }
        }

        references
    }

    fn matches_any(face_normal: &[f64; 3], references: &[[f64; 3]], tolerance: f64) -> bool {
        references
            .iter()
            .any(|reference| Self::angle_between(face_normal, reference) <= tolerance)
    }
}

#[pymethods]
impl FaceDirection {
    #[new]
    pub fn new(
        face_normals: Vec<[f64; 3]>,
        face_edges: Vec<Vec<usize>>,
        edge_faces: Vec<Vec<usize>>,
        face_hidden: Vec<bool>,
    ) -> Self {
        let face_count = face_normals.len();
        let normals = face_normals.into_iter().map(vector_normalize).collect();

        let mut face_adjacency = vec![Vec::new(); face_count];
        for (face, edges) in face_edges.iter().enumerate() {
            if face >= face_count {
                break;
            }
            for &edge in edges {
                if edge >= edge_faces.len() {
                    continue;
                }
                for &neighbor in &edge_faces[edge] {
                    if neighbor != face && neighbor < face_count && !face_adjacency[face].contains(&neighbor) {
                        face_adjacency[face].push(neighbor);
                    }
                }
            }
        }

        Self {
            face_normals: normals,
            face_adjacency,
            face_hidden,
        }
    }

    pub fn compute(
        &self,
        seed_indices: Vec<usize>,
        angle_tolerance: f64,
        mirror_x: bool,
        mirror_y: bool,
        mirror_z: bool,
        connected_only: bool,
    ) -> Vec<usize> {
        let mut all_references: Vec<[f64; 3]> = Vec::new();

        let effective_mirror_x = mirror_x && !connected_only;
        let effective_mirror_y = mirror_y && !connected_only;
        let effective_mirror_z = mirror_z && !connected_only;

        for seed in &seed_indices {
            if let Some(normal) = &self.face_normals[*seed] {
                let references =
                    Self::build_references(normal, effective_mirror_x, effective_mirror_y, effective_mirror_z);
                for reference in references {
                    if !all_references
                        .iter()
                        .any(|existing| Self::angle_between(existing, &reference) < SAME_DIRECTION_ANGLE)
                    {
                        all_references.push(reference);
                    }
                }
            }
        }

        if all_references.is_empty() {
            return vec![];
        }

        let matching: HashSet<usize> = self
            .face_normals
            .iter()
            .enumerate()
            .filter_map(|(face, face_normal)| {
                if self.face_hidden[face] {
                    return None;
                }
                face_normal.as_ref().and_then(|normal| {
                    if Self::matches_any(normal, &all_references, angle_tolerance) {
                        Some(face)
                    } else {
                        None
                    }
                })
            })
            .collect();

        if !connected_only {
            return matching.into_iter().collect();
        }

        let mut visited: HashSet<usize> = HashSet::new();
        let mut queue: VecDeque<usize> = VecDeque::new();

        for seed in seed_indices.iter().copied().filter(|face| matching.contains(face)) {
            if visited.insert(seed) {
                queue.push_back(seed);
            }
        }

        while let Some(face) = queue.pop_front() {
            if face >= self.face_adjacency.len() {
                continue;
            }
            for &neighbor in &self.face_adjacency[face] {
                if matching.contains(&neighbor) && !self.face_hidden[neighbor] && visited.insert(neighbor) {
                    queue.push_back(neighbor);
                }
            }
        }

        visited.into_iter().collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    const BOTTOM: usize = 0;
    const TOP: usize = 1;

    fn direction(mesh: &TestMesh, face_hidden: Vec<bool>) -> FaceDirection {
        FaceDirection::new(mesh.face_normals(), mesh.face_edges(), mesh.edge_faces(), face_hidden)
    }

    #[test]
    fn faces_facing_the_way_of_a_seed_face_are_selected() {
        let direction = direction(&TestMesh::cube(), none_hidden(6));

        assert_eq!(direction.compute(vec![TOP], 0.1, false, false, false, false), vec![TOP]);
        assert_eq!(
            sorted(direction.compute(vec![TOP], 0.1, false, false, true, false)),
            vec![BOTTOM, TOP]
        );
    }

    #[test]
    fn a_face_within_the_angle_tolerance_is_selected() {
        let tilt = 10.0_f64.to_radians();
        let positions = vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
            [1.0 + tilt.cos(), 0.0, -tilt.sin()],
            [1.0 + tilt.cos(), 1.0, -tilt.sin()],
        ];
        let mesh = TestMesh::new(positions, vec![vec![0, 1, 2, 3], vec![1, 4, 5, 2]]);
        let direction = direction(&mesh, none_hidden(2));

        assert_eq!(
            direction.compute(vec![0], 5.0_f64.to_radians(), false, false, false, false),
            vec![0]
        );
        assert_eq!(
            sorted(direction.compute(vec![0], 15.0_f64.to_radians(), false, false, false, false)),
            vec![0, 1]
        );
    }

    // Mirroring would match faces on the far side of the mesh, which a connected search cannot reach.
    #[test]
    fn connected_only_keeps_to_the_seed_faces_part_and_does_not_mirror() {
        let parts = TestMesh::grid(1, 1).joined(TestMesh::grid(1, 1).translated([3.0, 0.0, 0.0]));
        let direction = direction(&parts, none_hidden(2));
        let cube = self::direction(&TestMesh::cube(), none_hidden(6));

        assert_eq!(
            sorted(direction.compute(vec![0], 0.1, false, false, false, false)),
            vec![0, 1]
        );
        assert_eq!(direction.compute(vec![0], 0.1, false, false, false, true), vec![0]);
        assert_eq!(cube.compute(vec![TOP], 0.1, true, true, true, true), vec![TOP]);
    }

    #[test]
    fn hidden_faces_are_not_selected_and_are_not_walked_through() {
        let grid = TestMesh::grid(3, 2);
        let direction = direction(&grid, hidden(6, &[1, 4]));

        assert_eq!(
            sorted(direction.compute(vec![0], 0.1, false, false, false, false)),
            vec![0, 2, 3, 5]
        );
        assert_eq!(
            sorted(direction.compute(vec![0], 0.1, false, false, false, true)),
            vec![0, 3]
        );
    }

    #[test]
    fn a_seed_face_without_a_normal_selects_nothing() {
        let direction = FaceDirection::new(
            vec![[0.0; 3], [0.0, 0.0, 1.0]],
            vec![vec![], vec![]],
            vec![],
            none_hidden(2),
        );

        assert!(direction.compute(vec![0], 0.1, false, false, false, false).is_empty());
    }
}
