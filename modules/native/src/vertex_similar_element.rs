// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::similar_element::{ElementGraph, MIN_SCALE_LENGTH, directions_match, sort_values, values_match};
use crate::vector::{vector_cross, vector_dot, vector_length, vector_normalize, vector_subtract};
use pyo3::prelude::*;
use std::collections::HashSet;

#[pyclass]
pub struct VertexSimilarElement {
    vert_valence: Vec<usize>,
    vert_edge_lengths: Vec<Vec<f64>>,
    vert_edge_dihedrals: Vec<Vec<f64>>,
    vert_corner_angles: Vec<Vec<f64>>,
    graph: ElementGraph,
}

#[pymethods]
impl VertexSimilarElement {
    #[new]
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        vert_positions: Vec<[f64; 3]>,
        vert_normals: Vec<[f64; 3]>,
        vert_edges: Vec<Vec<usize>>,
        edge_verts: Vec<[usize; 2]>,
        edge_dihedrals: Vec<f64>,
        face_verts: Vec<Vec<usize>>,
        face_normals: Vec<[f64; 3]>,
        vert_faces: Vec<Vec<usize>>,
        vert_hidden: Vec<bool>,
    ) -> Self {
        let vert_count = vert_positions.len();

        let raw_lengths: Vec<f64> = edge_verts
            .iter()
            .map(|&[vert0, vert1]| {
                if vert0 < vert_positions.len() && vert1 < vert_positions.len() {
                    vector_length(vector_subtract(vert_positions[vert1], vert_positions[vert0]))
                } else {
                    0.0
                }
            })
            .collect();

        let vert_valence: Vec<usize> = vert_edges.iter().map(|edges| edges.len()).collect();

        // The signed angles of each vertex's edges, divided by a full turn and sorted. They
        // tell a convex vertex from a concave one, which the corner angles alone cannot.
        let vert_edge_dihedrals: Vec<Vec<f64>> = (0..vert_count)
            .map(|vert| {
                if vert >= vert_edges.len() {
                    return vec![];
                }
                let mut dihedrals: Vec<f64> = vert_edges[vert]
                    .iter()
                    .filter_map(|&edge| {
                        edge_dihedrals
                            .get(edge)
                            .map(|&dihedral| dihedral / std::f64::consts::TAU)
                    })
                    .collect();
                sort_values(&mut dihedrals);
                dihedrals
            })
            .collect();

        // The lengths of each vertex's edges, divided by their sum so that they do not depend on scale, and sorted.
        let vert_edge_lengths: Vec<Vec<f64>> = (0..vert_count)
            .map(|vert| {
                if vert >= vert_edges.len() {
                    return vec![];
                }
                let mut lengths: Vec<f64> = vert_edges[vert]
                    .iter()
                    .filter_map(|&edge| raw_lengths.get(edge).copied())
                    .collect();
                let sum: f64 = lengths.iter().sum();
                if sum > MIN_SCALE_LENGTH {
                    for length in &mut lengths {
                        *length /= sum;
                    }
                }
                sort_values(&mut lengths);
                lengths
            })
            .collect();

        // The corner angle at the vertex in each of its faces, signed about the face's
        // normal so that a reflex corner compares correctly, and divided by a full turn.
        let vert_corner_angles: Vec<Vec<f64>> = (0..vert_count)
            .map(|vert| {
                if vert >= vert_faces.len() {
                    return vec![];
                }
                let mut angles: Vec<f64> = vert_faces[vert]
                    .iter()
                    .filter_map(|&face| {
                        if face >= face_verts.len() || face >= face_normals.len() {
                            return None;
                        }
                        let corner_verts = &face_verts[face];
                        let corner = corner_verts.iter().position(|&candidate| candidate == vert)?;
                        let count = corner_verts.len();
                        let previous_vert = corner_verts[(corner + count - 1) % count];
                        let next_vert = corner_verts[(corner + 1) % count];
                        if previous_vert >= vert_positions.len() || next_vert >= vert_positions.len() {
                            return None;
                        }
                        let to_previous =
                            vector_normalize(vector_subtract(vert_positions[previous_vert], vert_positions[vert]))?;
                        let to_next =
                            vector_normalize(vector_subtract(vert_positions[next_vert], vert_positions[vert]))?;
                        let normal = face_normals[face];
                        let cross = vector_cross(to_previous, to_next);
                        let angle =
                            vector_dot(cross, normal).atan2(vector_dot(to_previous, to_next)) / std::f64::consts::TAU;
                        Some(angle)
                    })
                    .collect();
                sort_values(&mut angles);
                angles
            })
            .collect();

        // The angle at the edge to each neighbouring vertex, by the neighbour, so
        // that backtracking can compare the angles at the edges inside a patch.
        let vert_pair_dihedrals: Vec<Vec<(usize, f64)>> = (0..vert_count)
            .map(|vert| {
                if vert >= vert_edges.len() {
                    return vec![];
                }
                vert_edges[vert]
                    .iter()
                    .filter_map(|&edge| {
                        if edge >= edge_verts.len() {
                            return None;
                        }
                        let [vert0, vert1] = edge_verts[edge];
                        let neighbor = if vert0 == vert { vert1 } else { vert0 };
                        let dihedral = edge_dihedrals.get(edge).copied().unwrap_or(0.0) / std::f64::consts::TAU;
                        Some((neighbor, dihedral))
                    })
                    .collect()
            })
            .collect();

        let vert_adjacency: Vec<HashSet<usize>> = (0..vert_count)
            .map(|vert| {
                if vert >= vert_edges.len() {
                    return HashSet::new();
                }
                let mut neighbors = HashSet::new();
                for &edge in &vert_edges[vert] {
                    if edge >= edge_verts.len() {
                        continue;
                    }
                    let [vert0, vert1] = edge_verts[edge];
                    let neighbor = if vert0 == vert { vert1 } else { vert0 };
                    neighbors.insert(neighbor);
                }
                neighbors
            })
            .collect();

        let vert_directions: Vec<Option<[f64; 3]>> =
            vert_normals.iter().map(|&normal| vector_normalize(normal)).collect();

        // A neighbouring vertex adds both its edges' dihedral angles and its corner angles to a deep signature.
        let ring_values: Vec<Vec<f64>> = (0..vert_count)
            .map(|vert| {
                let mut values = vert_edge_dihedrals.get(vert).cloned().unwrap_or_default();
                values.extend(vert_corner_angles.get(vert).into_iter().flatten());
                values
            })
            .collect();
        let graph = ElementGraph::new(
            vert_adjacency,
            vert_hidden,
            vert_directions,
            ring_values,
            vert_pair_dihedrals,
        );

        Self {
            vert_valence,
            vert_edge_lengths,
            vert_edge_dihedrals,
            vert_corner_angles,
            graph,
        }
    }

    pub fn compute(
        &self,
        seed_index: usize,
        tolerance: f64,
        check_connected: usize,
        use_orientation: bool,
    ) -> Vec<usize> {
        if seed_index >= self.vert_valence.len() {
            return vec![];
        }

        let seed_direction = self.graph.direction(seed_index);

        self.graph.similar(seed_index, tolerance, check_connected, |vert| {
            self.vert_valence[vert] == self.vert_valence[seed_index]
                && (!use_orientation || directions_match(seed_direction, self.graph.direction(vert), false, tolerance))
                && values_match(
                    &self.vert_edge_lengths[seed_index],
                    &self.vert_edge_lengths[vert],
                    tolerance,
                )
                && (check_connected == 0
                    || values_match(
                        &self.vert_edge_dihedrals[seed_index],
                        &self.vert_edge_dihedrals[vert],
                        tolerance,
                    ) && values_match(
                        &self.vert_corner_angles[seed_index],
                        &self.vert_corner_angles[vert],
                        tolerance,
                    ))
        })
    }

    pub fn compute_patch(
        &self,
        seed_indices: Vec<usize>,
        tolerance: f64,
        check_connected: usize,
        use_orientation: bool,
    ) -> Option<(Vec<usize>, bool)> {
        self.graph.similar_patches(
            seed_indices,
            tolerance,
            check_connected,
            use_orientation,
            |seed, use_orientation| self.compute(seed, tolerance, check_connected, use_orientation),
            |verts| self.graph.average_direction(verts, |_| true),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    fn similar(mesh: &TestMesh, vert_hidden: Vec<bool>) -> VertexSimilarElement {
        VertexSimilarElement::new(
            mesh.positions.clone(),
            mesh.vert_normals(),
            mesh.vert_edges(),
            mesh.edges.clone(),
            mesh.edge_angles(),
            mesh.faces.clone(),
            mesh.face_normals(),
            mesh.vert_faces(),
            vert_hidden,
        )
    }

    fn matching(similar: &VertexSimilarElement, seed: usize, tolerance: f64, check_connected: usize) -> Vec<usize> {
        sorted(similar.compute(seed, tolerance, check_connected, false))
    }

    #[test]
    fn vertices_with_the_same_number_of_edges_match() {
        let similar = similar(&TestMesh::grid(2, 2), none_hidden(9));

        assert_eq!(matching(&similar, 0, 0.01, 0), vec![0, 2, 6, 8]);
        assert_eq!(matching(&similar, 1, 0.01, 0), vec![1, 3, 5, 7]);
        assert_eq!(matching(&similar, 4, 0.01, 0), vec![4]);
    }

    // Edge lengths are compared as fractions of their sum. Beside the wide quad, a vertex
    // has edges of 1/4, 1/4 and 1/2 of their sum, against 1/3 each between the squares.
    #[test]
    fn vertices_with_edges_of_the_same_proportions_match() {
        let similar = similar(&TestMesh::strip(&[1.0, 1.0, 2.0]), none_hidden(8));

        assert_eq!(matching(&similar, 1, 0.05, 0), vec![1, 5]);
        assert_eq!(matching(&similar, 1, 0.2, 0), vec![1, 2, 5, 6]);
    }

    #[test]
    fn hidden_vertices_do_not_match() {
        let similar = similar(&TestMesh::grid(2, 2), hidden(9, &[2, 6]));

        assert_eq!(matching(&similar, 0, 0.01, 0), vec![0, 8]);
    }

    // The folds are signed, so a corner of a box seen from inside does not match one seen from outside.
    #[test]
    fn checking_connected_elements_tells_a_concave_corner_from_a_convex_one() {
        let mesh = TestMesh::cube().joined(TestMesh::cube().flipped().translated([10.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(16));

        assert_eq!(matching(&similar, 0, 0.01, 0), (0..16).collect::<Vec<_>>());
        assert_eq!(matching(&similar, 0, 0.01, 1), (0..8).collect::<Vec<_>>());
    }

    // Two levels out, the vertices near the middle of a strip of five quads have no corner of the strip.
    #[test]
    fn checking_further_out_compares_more_of_the_surroundings() {
        let similar = similar(&TestMesh::grid(5, 1), none_hidden(12));

        assert_eq!(matching(&similar, 2, 0.01, 1), vec![1, 2, 3, 4, 7, 8, 9, 10]);
        assert_eq!(matching(&similar, 2, 0.01, 2), vec![2, 3, 8, 9]);
    }

    #[test]
    fn orientation_leaves_out_vertices_pointing_another_way() {
        let similar = similar(&TestMesh::cube(), none_hidden(8));

        assert_eq!(similar.compute(0, 0.1, 0, true), vec![0]);
        assert_eq!(matching(&similar, 0, 0.1, 0), (0..8).collect::<Vec<_>>());
    }

    #[test]
    fn a_patch_matches_connected_vertices_of_the_same_kinds() {
        let grid = TestMesh::grid(2, 2);
        let similar = similar(&grid, none_hidden(9));
        let (verts, capped) = similar
            .compute_patch(vec![0, 1], 0.01, 0, false)
            .expect("a connected patch");

        assert_eq!((sorted(verts), capped), (vec![0, 1, 2, 3, 5, 6, 7, 8], false));
        assert_eq!(similar.compute_patch(vec![0, 2], 0.01, 0, false), None);
    }
}
