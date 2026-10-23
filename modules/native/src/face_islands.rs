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
use std::collections::{HashSet, VecDeque};

// An island with less volume than this, such as a flat one, is given a share of the smallest real volume.
const MIN_VOLUME: f64 = 1e-8;
const FLAT_VOLUME_SHARE: f64 = 0.5;
// If every value is within this of the reference value, every candidate matches.
const MIN_DIFFERENCE: f64 = 1e-12;
const VOLUME_FACTOR_SLACK: f64 = 0.1;

struct IslandData {
    face_indices: Vec<usize>,
    vert_indices: Vec<usize>,
    edge_indices: Vec<usize>,
    volume: f64,
    complexity: f64,
}

#[pyclass]
pub struct FaceIslands {
    islands: Vec<IslandData>,
    face_to_island: Vec<usize>,
}

impl FaceIslands {
    fn build(
        face_edges: &[Vec<usize>],
        edge_faces: &[Vec<usize>],
        face_verts: &[Vec<usize>],
        vert_positions: &[[f64; 3]],
        face_hidden: &[bool],
        vert_hidden: &[bool],
        edge_hidden: &[bool],
    ) -> (Vec<IslandData>, Vec<usize>) {
        let face_count = face_edges.len();
        let edge_count = edge_faces.len();
        let vert_count = vert_positions.len();
        let mut visited = vec![false; face_count];
        let mut face_to_island = vec![0usize; face_count];
        let mut islands: Vec<IslandData> = Vec::new();
        let mut vert_scratch = vec![false; vert_count];
        let mut edge_scratch = vec![false; edge_count];

        for start in 0..face_count {
            if visited[start] || face_hidden[start] {
                continue;
            }

            let mut face_indices: Vec<usize> = Vec::new();
            let mut vert_indices: Vec<usize> = Vec::new();
            let mut edge_indices: Vec<usize> = Vec::new();

            let mut queue = VecDeque::new();
            queue.push_back(start);
            visited[start] = true;

            while let Some(face) = queue.pop_front() {
                face_indices.push(face);

                for &vert in &face_verts[face] {
                    if !vert_scratch[vert] && !vert_hidden[vert] {
                        vert_scratch[vert] = true;
                        vert_indices.push(vert);
                    }
                }

                for &edge in &face_edges[face] {
                    if !edge_scratch[edge] && !edge_hidden[edge] {
                        edge_scratch[edge] = true;
                        edge_indices.push(edge);
                    }
                    for &neighbor in &edge_faces[edge] {
                        if !visited[neighbor] && !face_hidden[neighbor] {
                            visited[neighbor] = true;
                            queue.push_back(neighbor);
                        }
                    }
                }
            }

            for &vert in &vert_indices {
                vert_scratch[vert] = false;
            }
            for &edge in &edge_indices {
                edge_scratch[edge] = false;
            }

            let volume = if vert_indices.is_empty() {
                0.0
            } else {
                let first = vert_positions[vert_indices[0]];
                let (mut minimum, mut maximum) = (first, first);
                for &vert in &vert_indices[1..] {
                    let position = vert_positions[vert];
                    for axis in 0..3 {
                        if position[axis] < minimum[axis] {
                            minimum[axis] = position[axis];
                        }
                        if position[axis] > maximum[axis] {
                            maximum[axis] = position[axis];
                        }
                    }
                }
                let size = [
                    maximum[0] - minimum[0],
                    maximum[1] - minimum[1],
                    maximum[2] - minimum[2],
                ];
                size[0] * size[1] * size[2]
            };

            let island_vert_count = vert_indices.len() as f64;
            let island_edge_count = edge_indices.len() as f64;
            let island_face_count = face_indices.len() as f64;
            let complexity = if island_vert_count + island_edge_count + island_face_count > 0.0 {
                (island_vert_count * island_edge_count * island_face_count)
                    / (island_vert_count + island_edge_count + island_face_count)
            } else {
                0.0
            };

            let island_index = islands.len();
            for &face in &face_indices {
                face_to_island[face] = island_index;
            }

            islands.push(IslandData {
                face_indices,
                vert_indices,
                edge_indices,
                volume,
                complexity,
            });
        }

        let smallest = islands
            .iter()
            .filter_map(|island| {
                if island.volume > MIN_VOLUME {
                    Some(island.volume)
                } else {
                    None
                }
            })
            .fold(f64::INFINITY, f64::min);

        if smallest.is_finite() {
            let replacement = smallest * FLAT_VOLUME_SHARE;
            for island in &mut islands {
                if island.volume < MIN_VOLUME {
                    island.volume = replacement;
                }
            }
        }

        (islands, face_to_island)
    }

    fn interpolate_sorted(position: f64, sorted_values: &[f64]) -> f64 {
        let count = sorted_values.len();
        if count == 0 {
            return 0.0;
        }
        if count == 1 {
            return sorted_values[0];
        }
        let scaled_position = position.clamp(0.0, 1.0) * (count - 1) as f64;
        let low = scaled_position.floor() as usize;
        let high = (low + 1).min(count - 1);
        let fraction = scaled_position - low as f64;
        sorted_values[low] * (1.0 - fraction) + sorted_values[high] * fraction
    }

    fn filter_by_metric(
        candidates: &[usize],
        reference_value: f64,
        values: &[f64],
        similarity_percent: f64,
    ) -> Vec<usize> {
        let differences: Vec<f64> = values.iter().map(|&value| (value - reference_value).abs()).collect();
        let max_difference = differences.iter().cloned().fold(0.0_f64, f64::max);

        if max_difference < MIN_DIFFERENCE {
            return candidates.to_vec();
        }

        let mut sorted_normalized: Vec<f64> = differences
            .iter()
            .map(|&difference| difference / max_difference)
            .collect();
        sorted_normalized.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));

        let position = (1.0 - (similarity_percent / 100.0)).clamp(0.0, 1.0);
        let allowed_difference = Self::interpolate_sorted(position, &sorted_normalized) * max_difference;

        candidates
            .iter()
            .copied()
            .zip(differences.iter())
            .filter(|&(_, &difference)| difference <= allowed_difference)
            .map(|(candidate, _)| candidate)
            .collect()
    }

    fn apply_volume_filter(
        &self,
        reference: usize,
        candidates: &[usize],
        volume_similarity: f64,
        max_volume_factor: i32,
    ) -> Vec<usize> {
        let reference_volume = self.islands[reference].volume;

        let filtered: Vec<usize> = if max_volume_factor > 0 {
            let max_allowed = reference_volume * (max_volume_factor as f64 + VOLUME_FACTOR_SLACK);
            candidates
                .iter()
                .copied()
                .filter(|&candidate| {
                    let difference = (self.islands[candidate].volume - reference_volume).abs();
                    (reference_volume + difference) <= max_allowed
                })
                .collect()
        } else {
            candidates.to_vec()
        };

        if filtered.is_empty() {
            return vec![];
        }

        let values: Vec<f64> = filtered
            .iter()
            .map(|&candidate| self.islands[candidate].volume)
            .collect();
        Self::filter_by_metric(&filtered, reference_volume, &values, volume_similarity)
    }

    fn apply_complexity_filter(
        &self,
        reference: usize,
        candidates: &[usize],
        complexity_similarity: f64,
    ) -> Vec<usize> {
        let reference_complexity = self.islands[reference].complexity;
        let values: Vec<f64> = candidates
            .iter()
            .map(|&candidate| self.islands[candidate].complexity)
            .collect();
        Self::filter_by_metric(candidates, reference_complexity, &values, complexity_similarity)
    }
}

#[pymethods]
impl FaceIslands {
    #[new]
    pub fn new(
        face_edges: Vec<Vec<usize>>,
        edge_faces: Vec<Vec<usize>>,
        face_verts: Vec<Vec<usize>>,
        vert_positions: Vec<[f64; 3]>,
        face_hidden: Vec<bool>,
        vert_hidden: Vec<bool>,
        edge_hidden: Vec<bool>,
    ) -> Self {
        let (islands, face_to_island) = Self::build(
            &face_edges,
            &edge_faces,
            &face_verts,
            &vert_positions,
            &face_hidden,
            &vert_hidden,
            &edge_hidden,
        );
        Self {
            islands,
            face_to_island,
        }
    }

    pub fn find_matching(
        &self,
        seed_face_indices: Vec<usize>,
        only_exact_islands: bool,
        volume_similarity: f64,
        max_volume_factor: i32,
        complexity_similarity: f64,
    ) -> (Vec<usize>, Vec<usize>, Vec<usize>) {
        let mut references: Vec<usize> = Vec::new();
        let mut seen: HashSet<usize> = HashSet::new();
        for face in &seed_face_indices {
            if *face < self.face_to_island.len() {
                let island = self.face_to_island[*face];
                if seen.insert(island) {
                    references.push(island);
                }
            }
        }

        if references.is_empty() {
            return (vec![], vec![], vec![]);
        }

        let all_indices: Vec<usize> = (0..self.islands.len()).collect();
        let mut matching: Vec<usize> = Vec::new();
        let mut seen_matching: HashSet<usize> = HashSet::new();

        for reference in references {
            let island_indices = if only_exact_islands {
                vec![reference]
            } else {
                let filters = [(volume_similarity, 0u8), (complexity_similarity, 1u8)];
                let mut sorted_filters = filters;
                sorted_filters.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));

                let mut candidates = all_indices.clone();
                for (_, filter_id) in sorted_filters {
                    if candidates.is_empty() {
                        break;
                    }
                    candidates = match filter_id {
                        0 => self.apply_volume_filter(reference, &candidates, volume_similarity, max_volume_factor),
                        1 => self.apply_complexity_filter(reference, &candidates, complexity_similarity),
                        _ => candidates,
                    };
                }
                candidates
            };

            for island in island_indices {
                if seen_matching.insert(island) {
                    matching.push(island);
                }
            }
        }

        let mut faces = Vec::new();
        let mut edges = Vec::new();
        let mut verts = Vec::new();

        for island_index in matching {
            let island = &self.islands[island_index];
            faces.extend_from_slice(&island.face_indices);
            edges.extend_from_slice(&island.edge_indices);
            verts.extend_from_slice(&island.vert_indices);
        }

        (faces, edges, verts)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    fn islands(mesh: &TestMesh, face_hidden: Vec<bool>) -> FaceIslands {
        FaceIslands::new(
            mesh.face_edges(),
            mesh.edge_faces(),
            mesh.faces.clone(),
            mesh.positions.clone(),
            face_hidden,
            none_hidden(mesh.positions.len()),
            none_hidden(mesh.edges.len()),
        )
    }

    fn matching_faces(
        islands: &FaceIslands,
        seeds: Vec<usize>,
        volume_similarity: f64,
        max_volume_factor: i32,
        complexity_similarity: f64,
    ) -> Vec<usize> {
        let (faces, _edges, _verts) = islands.find_matching(
            seeds,
            false,
            volume_similarity,
            max_volume_factor,
            complexity_similarity,
        );

        sorted(faces)
    }

    fn cubes(sizes: &[f64]) -> TestMesh {
        sizes
            .iter()
            .enumerate()
            .map(|(index, &size)| TestMesh::cuboid([0.0; 3], [size; 3]).translated([index as f64 * 10.0, 0.0, 0.0]))
            .reduce(TestMesh::joined)
            .expect("at least one cube")
    }

    #[test]
    fn the_seed_faces_island_is_returned_with_its_edges_and_vertices() {
        let islands = islands(&cubes(&[1.0, 1.0]), none_hidden(12));
        let (faces, edges, verts) = islands.find_matching(vec![7, 8], true, 100.0, 0, 100.0);

        assert_eq!(sorted(faces), (6..12).collect::<Vec<_>>());
        assert_eq!(sorted(edges), (12..24).collect::<Vec<_>>());
        assert_eq!(sorted(verts), (8..16).collect::<Vec<_>>());
    }

    #[test]
    fn islands_of_the_same_volume_and_complexity_match() {
        let islands = islands(&cubes(&[1.0, 2.0, 1.0]), none_hidden(18));
        let first_and_last: Vec<usize> = (0..6).chain(12..18).collect();

        assert_eq!(matching_faces(&islands, vec![0], 100.0, 0, 100.0), first_and_last);
        assert_eq!(
            matching_faces(&islands, vec![0], 0.0, 0, 100.0),
            (0..18).collect::<Vec<_>>()
        );
    }

    // The volume factor is the largest volume allowed, as a multiple of the seed island's volume.
    #[test]
    fn the_volume_factor_leaves_out_islands_that_are_too_large() {
        let islands = islands(&cubes(&[1.0, 2.0]), none_hidden(12));

        assert_eq!(
            matching_faces(&islands, vec![0], 0.0, 7, 0.0),
            (0..6).collect::<Vec<_>>()
        );
        assert_eq!(
            matching_faces(&islands, vec![0], 0.0, 8, 0.0),
            (0..12).collect::<Vec<_>>()
        );
    }

    #[test]
    fn islands_with_a_different_number_of_elements_differ_in_complexity() {
        let small = TestMesh::grid(1, 1);
        let mesh = small
            .joined(TestMesh::grid(2, 2).translated([5.0, 0.0, 0.0]))
            .joined(TestMesh::grid(1, 1).translated([10.0, 0.0, 0.0]));
        let islands = islands(&mesh, none_hidden(6));

        assert_eq!(matching_faces(&islands, vec![0], 0.0, 0, 100.0), vec![0, 5]);
        assert_eq!(
            matching_faces(&islands, vec![0], 0.0, 0, 0.0),
            (0..6).collect::<Vec<_>>()
        );
    }

    // A flat island has no volume, so it is given half the volume of the smallest island that has one.
    #[test]
    fn a_flat_island_is_compared_by_half_the_smallest_volume() {
        let mesh = TestMesh::grid(1, 1).joined(TestMesh::cuboid([0.0; 3], [2.0; 3]).translated([5.0, 0.0, 0.0]));
        let islands = islands(&mesh, none_hidden(7));

        assert_eq!(matching_faces(&islands, vec![0], 0.0, 1, 0.0), vec![0]);
        assert_eq!(
            matching_faces(&islands, vec![0], 0.0, 2, 0.0),
            (0..7).collect::<Vec<_>>()
        );
    }

    #[test]
    fn hidden_faces_split_an_island() {
        let islands = islands(&TestMesh::grid(3, 1), hidden(3, &[1]));
        let (faces, _edges, verts) = islands.find_matching(vec![0], true, 100.0, 0, 100.0);

        assert_eq!(faces, vec![0]);
        assert_eq!(sorted(verts), vec![0, 1, 4, 5]);
        assert_eq!(matching_faces(&islands, vec![2], 100.0, 0, 100.0), vec![0, 2]);
    }

    #[test]
    fn a_seed_outside_the_mesh_matches_nothing() {
        let islands = islands(&TestMesh::grid(1, 1), none_hidden(1));

        assert_eq!(
            islands.find_matching(vec![5], false, 0.0, 0, 0.0),
            (vec![], vec![], vec![])
        );
    }
}
