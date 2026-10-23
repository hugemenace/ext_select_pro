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
pub struct FaceSimilarElement {
    face_vert_count: Vec<usize>,
    face_edge_lengths: Vec<Vec<f64>>,
    face_neighbor_dihedrals: Vec<Vec<f64>>,
    graph: ElementGraph,
}

#[pymethods]
impl FaceSimilarElement {
    #[new]
    pub fn new(
        vert_positions: Vec<[f64; 3]>,
        face_verts: Vec<Vec<usize>>,
        face_edges: Vec<Vec<usize>>,
        edge_faces: Vec<Vec<usize>>,
        face_normals: Vec<[f64; 3]>,
        face_hidden: Vec<bool>,
    ) -> Self {
        let face_count = face_verts.len();

        // Edge lengths are divided by the perimeter, so that they do not depend
        // on scale. Each is between 0 and 1, the same scale as the tolerance.
        let face_edge_lengths: Vec<Vec<f64>> = face_verts
            .iter()
            .map(|verts| {
                let count = verts.len();
                let mut lengths: Vec<f64> = (0..count)
                    .filter_map(|corner| {
                        let vert0 = verts[corner];
                        let vert1 = verts[(corner + 1) % count];
                        if vert0 < vert_positions.len() && vert1 < vert_positions.len() {
                            Some(vector_length(vector_subtract(
                                vert_positions[vert0],
                                vert_positions[vert1],
                            )))
                        } else {
                            None
                        }
                    })
                    .collect();
                let perimeter: f64 = lengths.iter().sum();
                if perimeter > MIN_SCALE_LENGTH {
                    for length in &mut lengths {
                        *length /= perimeter;
                    }
                }
                sort_values(&mut lengths);
                lengths
            })
            .collect();

        // The signed angle at each edge of a face, by the neighbouring face. The edge's direction follows
        // the face's winding, so the sign tells a convex fold from a concave one. The angle is divided by
        // a full turn, to between -0.5 and 0.5, so that it is on the same scale as the tolerance.
        let face_pair_dihedrals: Vec<Vec<(usize, f64)>> = (0..face_count)
            .map(|face| {
                if face >= face_edges.len() || face >= face_normals.len() {
                    return vec![];
                }
                let verts = &face_verts[face];
                let vert_count = verts.len();
                let face_normal = face_normals[face];

                face_edges[face]
                    .iter()
                    .enumerate()
                    .filter_map(|(corner, &edge)| {
                        if edge >= edge_faces.len() {
                            return None;
                        }
                        let &neighbor = edge_faces[edge]
                            .iter()
                            .find(|&&candidate| candidate != face && candidate < face_normals.len())?;

                        let vert0 = verts[corner];
                        let vert1 = verts[(corner + 1) % vert_count];
                        if vert0 >= vert_positions.len() || vert1 >= vert_positions.len() {
                            return None;
                        }
                        let edge_hat = vector_normalize(vector_subtract(vert_positions[vert1], vert_positions[vert0]))?;

                        let neighbor_normal = face_normals[neighbor];
                        let cross = vector_cross(face_normal, neighbor_normal);
                        let sin_theta = vector_dot(cross, edge_hat);
                        let cos_theta = vector_dot(face_normal, neighbor_normal).clamp(-1.0, 1.0);

                        Some((neighbor, sin_theta.atan2(cos_theta) / std::f64::consts::TAU))
                    })
                    .collect()
            })
            .collect();

        // The same angles, sorted, so that faces compare whichever edge they start from.
        let face_neighbor_dihedrals: Vec<Vec<f64>> = face_pair_dihedrals
            .iter()
            .map(|pairs| {
                let mut angles: Vec<f64> = pairs.iter().map(|&(_, angle)| angle).collect();
                sort_values(&mut angles);
                angles
            })
            .collect();

        let face_vert_count: Vec<usize> = face_verts.iter().map(|verts| verts.len()).collect();

        let face_adjacency: Vec<HashSet<usize>> = (0..face_count)
            .map(|face| {
                if face >= face_edges.len() {
                    return HashSet::new();
                }
                let mut neighbors = HashSet::new();
                for &edge in &face_edges[face] {
                    if edge >= edge_faces.len() {
                        continue;
                    }
                    for &neighbor in &edge_faces[edge] {
                        if neighbor != face {
                            neighbors.insert(neighbor);
                        }
                    }
                }
                neighbors
            })
            .collect();

        let face_directions: Vec<Option<[f64; 3]>> =
            face_normals.iter().map(|&normal| vector_normalize(normal)).collect();

        let graph = ElementGraph::new(
            face_adjacency,
            face_hidden,
            face_directions,
            face_neighbor_dihedrals.clone(),
            face_pair_dihedrals,
        );

        Self {
            face_vert_count,
            face_edge_lengths,
            face_neighbor_dihedrals,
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
        if seed_index >= self.face_vert_count.len() {
            return vec![];
        }

        let seed_direction = self.graph.direction(seed_index);

        self.graph.similar(seed_index, tolerance, check_connected, |face| {
            self.face_vert_count[face] == self.face_vert_count[seed_index]
                && (!use_orientation || directions_match(seed_direction, self.graph.direction(face), false, tolerance))
                && values_match(
                    &self.face_edge_lengths[seed_index],
                    &self.face_edge_lengths[face],
                    tolerance,
                )
                && (check_connected == 0
                    || values_match(
                        &self.face_neighbor_dihedrals[seed_index],
                        &self.face_neighbor_dihedrals[face],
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
            |faces| self.graph.average_direction(faces, |_| true),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    const TOP: usize = 1;

    fn similar(mesh: &TestMesh, face_hidden: Vec<bool>) -> FaceSimilarElement {
        FaceSimilarElement::new(
            mesh.positions.clone(),
            mesh.faces.clone(),
            mesh.face_edges(),
            mesh.edge_faces(),
            mesh.face_normals(),
            face_hidden,
        )
    }

    fn matching(similar: &FaceSimilarElement, seed: usize, tolerance: f64, check_connected: usize) -> Vec<usize> {
        sorted(similar.compute(seed, tolerance, check_connected, false))
    }

    fn patch(
        similar: &FaceSimilarElement,
        seeds: Vec<usize>,
        check_connected: usize,
        use_orientation: bool,
    ) -> Option<(Vec<usize>, bool)> {
        similar
            .compute_patch(seeds, 0.01, check_connected, use_orientation)
            .map(|(faces, capped)| (sorted(faces), capped))
    }

    // Edge lengths are compared as fractions of the perimeter. A 2 by 1 rectangle has sides
    // of 1/3 and 1/6 of its perimeter, against 1/4 for a square, so they differ by 1/12.
    #[test]
    fn faces_with_the_same_proportions_match() {
        let mesh =
            TestMesh::strip(&[1.0, 1.0, 2.0]).joined(TestMesh::grid(1, 1).scaled(3.0).translated([10.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(4));

        assert_eq!(matching(&similar, 0, 0.05, 0), vec![0, 1, 3]);
        assert_eq!(matching(&similar, 0, 0.1, 0), vec![0, 1, 2, 3]);
    }

    #[test]
    fn faces_with_another_number_of_corners_never_match() {
        let triangle = TestMesh::new(
            vec![[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            vec![vec![0, 1, 2]],
        );
        let mesh = TestMesh::grid(1, 1).joined(triangle.translated([5.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(2));

        assert_eq!(matching(&similar, 0, 1.0, 0), vec![0]);
    }

    #[test]
    fn hidden_faces_do_not_match() {
        let similar = similar(&TestMesh::grid(3, 1), hidden(3, &[1]));

        assert_eq!(matching(&similar, 0, 0.01, 0), vec![0, 2]);
    }

    #[test]
    fn checking_connected_faces_compares_the_folds_to_their_neighbours() {
        let mesh = TestMesh::cube().joined(TestMesh::cube().scaled(2.0).translated([10.0, 0.0, 0.0]));
        let with_flat = TestMesh::cube().joined(TestMesh::grid(1, 1).translated([10.0, 0.0, 0.0]));

        assert_eq!(
            matching(&similar(&mesh, none_hidden(12)), 0, 0.01, 1),
            (0..12).collect::<Vec<_>>()
        );
        assert_eq!(
            matching(&similar(&with_flat, none_hidden(7)), 0, 0.01, 0),
            (0..7).collect::<Vec<_>>()
        );
        assert_eq!(
            matching(&similar(&with_flat, none_hidden(7)), 0, 0.01, 1),
            (0..6).collect::<Vec<_>>()
        );
    }

    // The folds are signed, so a face of a box seen from inside does not match one seen from outside.
    #[test]
    fn a_concave_fold_does_not_match_a_convex_one() {
        let mesh = TestMesh::cube().joined(TestMesh::cube().flipped().translated([10.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(12));

        assert_eq!(matching(&similar, 0, 0.01, 0), (0..12).collect::<Vec<_>>());
        assert_eq!(matching(&similar, 0, 0.01, 1), (0..6).collect::<Vec<_>>());
    }

    // Two levels out, a face in the middle of a strip of five has no face at the end of the strip.
    #[test]
    fn checking_further_out_compares_more_of_the_surroundings() {
        let similar = similar(&TestMesh::grid(5, 1), none_hidden(5));

        assert_eq!(matching(&similar, 2, 0.01, 1), vec![1, 2, 3]);
        assert_eq!(matching(&similar, 2, 0.01, 2), vec![2]);
        assert_eq!(matching(&similar, 1, 0.01, 2), vec![1, 3]);
    }

    #[test]
    fn orientation_leaves_out_faces_pointing_another_way() {
        let similar = similar(&TestMesh::cube(), none_hidden(6));

        assert_eq!(similar.compute(TOP, 0.1, 0, true), vec![TOP]);
        assert_eq!(matching(&similar, TOP, 0.1, 0), (0..6).collect::<Vec<_>>());
    }

    // A square beside a rectangle matches with the square on either side.
    #[test]
    fn a_patch_matches_connected_faces_of_the_same_shapes() {
        let similar = similar(&TestMesh::strip(&[1.0, 1.0, 2.0, 1.0, 1.0, 2.0]), none_hidden(6));

        assert_eq!(patch(&similar, vec![0, 1], 0, false), Some((vec![0, 1, 3, 4], false)));
        assert_eq!(
            patch(&similar, vec![1, 2], 0, false),
            Some((vec![1, 2, 3, 4, 5], false))
        );
    }

    #[test]
    fn a_patch_matches_with_the_folds_inside_it() {
        let mesh = TestMesh::cube().joined(TestMesh::grid(2, 1).translated([10.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(8));
        let (faces, capped) = patch(&similar, vec![6, 7], 0, false).expect("a connected patch");

        assert_eq!((faces, capped), (vec![6, 7], false));
    }

    #[test]
    fn a_patch_with_orientation_matches_patches_facing_the_same_way() {
        let mesh = TestMesh::grid(2, 1).joined(TestMesh::grid(2, 1).translated([5.0, 0.0, 0.0]).flipped());
        let similar = similar(&mesh, none_hidden(4));

        assert_eq!(patch(&similar, vec![0, 1], 0, false), Some((vec![0, 1, 2, 3], false)));
        assert_eq!(patch(&similar, vec![0, 1], 0, true), Some((vec![0, 1], false)));
    }

    #[test]
    fn a_patch_must_be_connected() {
        let similar = similar(&TestMesh::grid(3, 1), none_hidden(3));

        assert_eq!(similar.compute_patch(vec![0, 2], 0.01, 0, false), None);
        assert_eq!(similar.compute_patch(vec![], 0.01, 0, false), Some((vec![], false)));
        assert_eq!(patch(&similar, vec![1], 0, false), Some((vec![0, 1, 2], false)));
    }
}
