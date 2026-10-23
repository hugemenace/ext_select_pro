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
use crate::vector::{
    vector_add, vector_cross, vector_dot, vector_length, vector_normalize, vector_subtract, vector_zero,
};
use pyo3::prelude::*;
use std::collections::HashSet;

#[pyclass]
pub struct EdgeSimilarElement {
    normalized_edge_lengths: Vec<f64>,
    edge_face_count: Vec<usize>,
    edge_vert_valences: Vec<[usize; 2]>,
    edge_dihedral: Vec<f64>,
    edge_neighbor_angles: Vec<Vec<f64>>,
    graph: ElementGraph,
}

#[pymethods]
impl EdgeSimilarElement {
    #[new]
    pub fn new(
        vert_positions: Vec<[f64; 3]>,
        edge_verts: Vec<[usize; 2]>,
        edge_faces: Vec<Vec<usize>>,
        vert_edges: Vec<Vec<usize>>,
        edge_dihedrals: Vec<f64>,
        face_normals: Vec<[f64; 3]>,
        edge_hidden: Vec<bool>,
    ) -> Self {
        let edge_count = edge_verts.len();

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

        // Lengths are divided by the longest edge's length, so that they are on the same 0 to 1 scale as the tolerance.
        let max_length = raw_lengths.iter().cloned().fold(0.0_f64, f64::max);
        let normalized_lengths: Vec<f64> = raw_lengths
            .iter()
            .map(|&length| {
                if max_length > MIN_SCALE_LENGTH {
                    length / max_length
                } else {
                    0.0
                }
            })
            .collect();

        let edge_face_count: Vec<usize> = edge_faces.iter().map(|faces| faces.len()).collect();

        // The number of other edges at each end, sorted so that the edge's direction does not matter.
        let edge_vert_valences: Vec<[usize; 2]> = edge_verts
            .iter()
            .map(|&[vert0, vert1]| {
                let valence0 = if vert0 < vert_edges.len() {
                    vert_edges[vert0].len().saturating_sub(1)
                } else {
                    0
                };
                let valence1 = if vert1 < vert_edges.len() {
                    vert_edges[vert1].len().saturating_sub(1)
                } else {
                    0
                };
                if valence0 <= valence1 {
                    [valence0, valence1]
                } else {
                    [valence1, valence0]
                }
            })
            .collect();

        // The angles come from Blender's `calc_face_angle_signed`, since the order of `link_faces`
        // is not consistent. They are divided by a full turn, to between -0.5 and 0.5.
        let edge_dihedral: Vec<f64> = edge_dihedrals
            .iter()
            .map(|&angle| angle / std::f64::consts::TAU)
            .collect();

        // The angle that each connected edge makes with this edge, by the connected edge. It is signed
        // about the normal of a face that the two edges share, and unsigned if they share none.
        let edge_pair_angles: Vec<Vec<(usize, f64)>> = (0..edge_count)
            .map(|edge| {
                if edge >= edge_verts.len() {
                    return vec![];
                }
                let &[vert0, vert1] = &edge_verts[edge];
                let mut pairs: Vec<(usize, f64)> = Vec::new();

                for (vert, other_vert) in [(vert0, vert1), (vert1, vert0)] {
                    if vert >= vert_positions.len() || other_vert >= vert_positions.len() {
                        continue;
                    }
                    let edge_hat =
                        match vector_normalize(vector_subtract(vert_positions[other_vert], vert_positions[vert])) {
                            Some(direction) => direction,
                            None => continue,
                        };
                    if vert >= vert_edges.len() {
                        continue;
                    }
                    for &other_edge in &vert_edges[vert] {
                        if other_edge == edge || other_edge >= edge_verts.len() {
                            continue;
                        }
                        let &[end0, end1] = &edge_verts[other_edge];
                        let far_vert = if end0 == vert {
                            end1
                        } else if end1 == vert {
                            end0
                        } else {
                            continue;
                        };
                        if far_vert >= vert_positions.len() {
                            continue;
                        }
                        let neighbor_hat =
                            match vector_normalize(vector_subtract(vert_positions[far_vert], vert_positions[vert])) {
                                Some(direction) => direction,
                                None => continue,
                            };
                        let shared_face = if edge < edge_faces.len() && other_edge < edge_faces.len() {
                            edge_faces[edge]
                                .iter()
                                .find(|&&face| edge_faces[other_edge].contains(&face))
                                .copied()
                        } else {
                            None
                        };
                        let angle = if let Some(face) = shared_face.filter(|&candidate| candidate < face_normals.len())
                        {
                            let normal = face_normals[face];
                            let cross = vector_cross(edge_hat, neighbor_hat);
                            vector_dot(cross, normal).atan2(vector_dot(edge_hat, neighbor_hat)) / std::f64::consts::TAU
                        } else {
                            vector_dot(edge_hat, neighbor_hat).clamp(-1.0, 1.0).acos() / std::f64::consts::TAU
                        };
                        pairs.push((other_edge, angle));
                    }
                }

                pairs
            })
            .collect();

        // The same angles, sorted, so that edges compare whichever way round they are.
        let edge_neighbor_angles: Vec<Vec<f64>> = edge_pair_angles
            .iter()
            .map(|pairs| {
                let mut angles: Vec<f64> = pairs.iter().map(|&(_, angle)| angle).collect();
                sort_values(&mut angles);
                angles
            })
            .collect();

        let edge_adjacency: Vec<HashSet<usize>> = (0..edge_count)
            .map(|edge| {
                if edge >= edge_verts.len() {
                    return HashSet::new();
                }
                let mut neighbors = HashSet::new();
                for &vert in &edge_verts[edge] {
                    if vert >= vert_edges.len() {
                        continue;
                    }
                    for &other_edge in &vert_edges[vert] {
                        if other_edge != edge {
                            neighbors.insert(other_edge);
                        }
                    }
                }
                neighbors
            })
            .collect();

        // An edge's normal is the mean of its faces' normals, as in Blender. A loose edge
        // has no normal, so its axis is used instead, and compared without its sign.
        let edge_directions: Vec<Option<[f64; 3]>> = edge_verts
            .iter()
            .enumerate()
            .map(|(edge, &[vert0, vert1])| {
                let faces = edge_faces.get(edge).map(|faces| faces.as_slice()).unwrap_or(&[]);
                if faces.is_empty() {
                    if vert0 >= vert_positions.len() || vert1 >= vert_positions.len() {
                        return None;
                    }
                    return vector_normalize(vector_subtract(vert_positions[vert1], vert_positions[vert0]));
                }
                let sum = faces
                    .iter()
                    .filter_map(|&face| face_normals.get(face).copied())
                    .fold(vector_zero(), vector_add);

                vector_normalize(sum)
            })
            .collect();

        // A neighbouring edge adds both its dihedral angle and the angles to its own neighbours to a deep signature.
        let ring_values: Vec<Vec<f64>> = (0..edge_count)
            .map(|edge| {
                let mut values: Vec<f64> = edge_dihedral.get(edge).copied().into_iter().collect();
                values.extend(edge_neighbor_angles.get(edge).into_iter().flatten());
                values
            })
            .collect();
        let graph = ElementGraph::new(
            edge_adjacency,
            edge_hidden,
            edge_directions,
            ring_values,
            edge_pair_angles,
        );

        Self {
            normalized_edge_lengths: normalized_lengths,
            edge_face_count,
            edge_vert_valences,
            edge_dihedral,
            edge_neighbor_angles,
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
        if seed_index >= self.normalized_edge_lengths.len() {
            return vec![];
        }

        let seed_direction = self.graph.direction(seed_index);
        let seed_face_count = self.edge_face_count[seed_index];

        self.graph.similar(seed_index, tolerance, check_connected, |edge| {
            (self.normalized_edge_lengths[edge] - self.normalized_edge_lengths[seed_index]).abs() <= tolerance
                && self.edge_face_count[edge] == seed_face_count
                && self.edge_vert_valences[edge] == self.edge_vert_valences[seed_index]
                && (!use_orientation
                    || directions_match(
                        seed_direction,
                        self.graph.direction(edge),
                        seed_face_count == 0,
                        tolerance,
                    ))
                && (check_connected == 0
                    || (seed_face_count != 2
                        || (self.edge_dihedral[edge] - self.edge_dihedral[seed_index]).abs() <= tolerance)
                        && values_match(
                            &self.edge_neighbor_angles[seed_index],
                            &self.edge_neighbor_angles[edge],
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
        // A loose edge's direction is an axis with no reliable sign, so it is left out of the average.
        self.graph.similar_patches(
            seed_indices,
            tolerance,
            check_connected,
            use_orientation,
            |seed, use_orientation| self.compute(seed, tolerance, check_connected, use_orientation),
            |edges| {
                self.graph.average_direction(edges, |edge| {
                    self.edge_face_count.get(edge).is_some_and(|&count| count > 0)
                })
            },
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    fn similar(mesh: &TestMesh, edge_hidden: Vec<bool>) -> EdgeSimilarElement {
        EdgeSimilarElement::new(
            mesh.positions.clone(),
            mesh.edges.clone(),
            mesh.edge_faces(),
            mesh.vert_edges(),
            mesh.edge_angles(),
            mesh.face_normals(),
            edge_hidden,
        )
    }

    fn matching(similar: &EdgeSimilarElement, seed: usize, tolerance: f64, check_connected: usize) -> Vec<usize> {
        sorted(similar.compute(seed, tolerance, check_connected, false))
    }

    // Edge lengths are compared as fractions of the longest edge in the mesh.
    #[test]
    fn edges_of_the_same_length_match() {
        let cuboid = TestMesh::cuboid([0.0; 3], [2.0, 1.0, 1.0]);
        let similar = similar(&cuboid, none_hidden(12));
        let along_x = sorted(vec![
            cuboid.edge(0, 1),
            cuboid.edge(2, 3),
            cuboid.edge(4, 5),
            cuboid.edge(6, 7),
        ]);
        let others: Vec<usize> = (0..12).filter(|edge| !along_x.contains(edge)).collect();

        assert_eq!(matching(&similar, along_x[0], 0.01, 1), along_x);
        assert_eq!(matching(&similar, others[0], 0.01, 1), others);
        assert_eq!(matching(&similar, others[0], 0.5, 1).len(), 12);
    }

    // On the boundary, the edges at the ends of the mesh have one other
    // edge at each end, and the edges along its sides have two at one end.
    #[test]
    fn edges_with_the_same_faces_and_edges_at_their_ends_match() {
        let grid = TestMesh::grid(2, 1);
        let similar = similar(&grid, none_hidden(7));

        assert_eq!(
            matching(&similar, grid.edge(0, 3), 0.01, 0),
            sorted(vec![grid.edge(0, 3), grid.edge(2, 5)])
        );
        assert_eq!(matching(&similar, grid.edge(1, 4), 0.01, 0), vec![grid.edge(1, 4)]);
        assert_eq!(matching(&similar, grid.edge(0, 1), 0.01, 0).len(), 4);
    }

    #[test]
    fn hidden_edges_do_not_match() {
        let cube = TestMesh::cube();
        let similar = similar(&cube, hidden(12, &[1, 2, 3]));

        assert_eq!(
            matching(&similar, 0, 0.01, 0),
            (0..12).filter(|edge| ![1, 2, 3].contains(edge)).collect::<Vec<_>>()
        );
    }

    #[test]
    fn checking_connected_elements_tells_a_concave_edge_from_a_convex_one() {
        let mesh = TestMesh::cube().joined(TestMesh::cube().flipped().translated([10.0, 0.0, 0.0]));
        let similar = similar(&mesh, none_hidden(24));

        assert_eq!(matching(&similar, 0, 0.01, 0), (0..24).collect::<Vec<_>>());
        assert_eq!(matching(&similar, 0, 0.01, 1), (0..12).collect::<Vec<_>>());
    }

    #[test]
    fn orientation_compares_the_average_normal_of_an_edges_faces() {
        let cube = TestMesh::cube();
        let similar = similar(&cube, none_hidden(12));

        assert_eq!(similar.compute(0, 0.1, 0, true), vec![0]);
        assert_eq!(matching(&similar, 0, 0.1, 0).len(), 12);
    }

    // A loose edge has no faces, so its axis is its direction, and an edge either way along the axis matches.
    #[test]
    fn a_loose_edge_compares_its_axis_either_way() {
        let positions = vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [5.0, 0.0, 0.0],
            [4.0, 0.0, 0.0],
            [0.0, 3.0, 0.0],
            [0.0, 4.0, 0.0],
        ];
        let edges = vec![[0, 1], [2, 3], [4, 5]];
        let vert_edges = vec![vec![0], vec![0], vec![1], vec![1], vec![2], vec![2]];
        let similar = EdgeSimilarElement::new(
            positions,
            edges,
            vec![vec![]; 3],
            vert_edges,
            vec![0.0; 3],
            vec![],
            none_hidden(3),
        );

        assert_eq!(sorted(similar.compute(0, 0.1, 0, true)), vec![0, 1]);
        assert_eq!(sorted(similar.compute(0, 0.1, 0, false)), vec![0, 1, 2]);
    }

    #[test]
    fn a_patch_with_orientation_matches_only_patches_facing_the_same_way() {
        let cube = TestMesh::cube();
        let similar = similar(&cube, none_hidden(12));
        let seeds = vec![cube.edge(4, 5), cube.edge(5, 7)];
        let (all, _capped) = similar
            .compute_patch(seeds.clone(), 0.01, 0, false)
            .expect("a connected patch");
        let (facing, capped) = similar
            .compute_patch(seeds.clone(), 0.01, 0, true)
            .expect("a connected patch");

        assert_eq!(sorted(all), (0..12).collect::<Vec<_>>());
        assert_eq!((sorted(facing), capped), (sorted(seeds), false));
        assert_eq!(
            similar.compute_patch(vec![cube.edge(0, 1), cube.edge(6, 7)], 0.01, 0, false),
            None
        );
    }
}
