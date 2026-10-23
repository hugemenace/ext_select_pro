// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::vector::{vector_add, vector_angle, vector_length, vector_normalize, vector_zero};
use rayon::prelude::*;
use std::borrow::Cow;
use std::collections::{HashMap, HashSet, VecDeque};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

// Neighbours one step away are compared directly, and deep signatures cover the rings from this depth on.
pub const FIRST_DEEP_DEPTH: usize = 2;
const MAX_PRECOMPUTED_DEPTH: usize = 5;
const PER_CANDIDATE_OPERATIONS_LIMIT: usize = 5000;
const MIN_AVERAGE_DIRECTION_LENGTH: f64 = 1e-6;
// The search stops after finding this many matching patches.
const MAX_MATCHES: usize = 10_000;
// Lengths are only scaled by a total or maximum larger than this.
pub const MIN_SCALE_LENGTH: f64 = 1e-10;

pub fn sort_values(values: &mut [f64]) {
    values.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
}

pub fn values_match(seed: &[f64], candidate: &[f64], tolerance: f64) -> bool {
    seed.len() == candidate.len() && seed.iter().zip(candidate).all(|(a, b)| (a - b).abs() <= tolerance)
}

// The angle is divided by a half turn, so that it is on the same 0 to 1 scale as
// the tolerance. An unsigned direction is an axis, so it matches either way round.
pub fn directions_match(seed: Option<[f64; 3]>, candidate: Option<[f64; 3]>, unsigned: bool, tolerance: f64) -> bool {
    let Some(seed) = seed else {
        return true;
    };
    let Some(candidate) = candidate else {
        return false;
    };
    let angle = vector_angle(seed, candidate);
    let angle = if unsigned {
        angle.min(std::f64::consts::PI - angle)
    } else {
        angle
    };

    angle / std::f64::consts::PI <= tolerance
}

// The elements of a mesh as the similar element finders compare them: which elements neighbour each other,
// their directions, and the values each one adds to a signature of the rings of elements around another.
pub struct ElementGraph {
    adjacency: Vec<HashSet<usize>>,
    hidden: Vec<bool>,
    directions: Vec<Option<[f64; 3]>>,
    ring_values: Vec<Vec<f64>>,
    // The angle between each element and each of its neighbours, keyed by the neighbour,
    // so that backtracking can compare the angles between elements inside a patch.
    pair_angles: Vec<Vec<(usize, f64)>>,
    deep_signatures: Vec<Vec<Vec<f64>>>,
}

impl ElementGraph {
    pub fn new(
        adjacency: Vec<HashSet<usize>>,
        hidden: Vec<bool>,
        directions: Vec<Option<[f64; 3]>>,
        ring_values: Vec<Vec<f64>>,
        pair_angles: Vec<Vec<(usize, f64)>>,
    ) -> Self {
        let mut graph = Self {
            adjacency,
            hidden,
            directions,
            ring_values,
            pair_angles,
            deep_signatures: Vec::new(),
        };
        graph.deep_signatures = (0..graph.adjacency.len())
            .into_par_iter()
            .map(|element| {
                (FIRST_DEEP_DEPTH..=MAX_PRECOMPUTED_DEPTH)
                    .map(|depth| graph.ring_signature(&[element], HashSet::from([element]), depth))
                    .collect()
            })
            .collect();

        graph
    }

    pub fn direction(&self, element: usize) -> Option<[f64; 3]> {
        self.directions.get(element).copied().flatten()
    }

    // `None` means the directions cancel out, such as those of opposite faces, and the check is skipped.
    pub fn average_direction(&self, indices: &[usize], include: impl Fn(usize) -> bool) -> Option<[f64; 3]> {
        let sum = indices
            .iter()
            .filter(|&&element| include(element))
            .filter_map(|&element| self.direction(element))
            .fold(vector_zero(), vector_add);
        if vector_length(sum) < MIN_AVERAGE_DIRECTION_LENGTH {
            return None;
        }

        vector_normalize(sum)
    }

    // The seed comes first, then every visible element that `matches` accepts
    // and whose surroundings match the seed's to the depth of `check_connected`.
    pub fn similar(
        &self,
        seed: usize,
        tolerance: f64,
        check_connected: usize,
        matches: impl Fn(usize) -> bool,
    ) -> Vec<usize> {
        if seed >= self.adjacency.len() {
            return vec![];
        }

        let seed_deep = self.deep_signature(seed, check_connected);
        let mut result = vec![seed];

        for element in 0..self.adjacency.len() {
            if element == seed || self.hidden.get(element).is_some_and(|&hidden| hidden) || !matches(element) {
                continue;
            }
            if check_connected >= FIRST_DEEP_DEPTH
                && !values_match(&seed_deep, &self.deep_signature(element, check_connected), tolerance)
            {
                continue;
            }

            result.push(element);
        }

        result
    }

    // `similar` finds the elements like one element, with or without comparing orientation. A patch
    // is matched by elements that each match the patch's element in the same place and connect to
    // each other in the same way. Orientation is compared on the patch's average direction, not per
    // element. Returns `None` if the seeds are not connected, and whether the search stopped early.
    pub fn similar_patches(
        &self,
        seed_indices: Vec<usize>,
        tolerance: f64,
        check_connected: usize,
        use_orientation: bool,
        similar: impl Fn(usize, bool) -> Vec<usize> + Sync,
        average_direction: impl Fn(&[usize]) -> Option<[f64; 3]> + Sync,
    ) -> Option<(Vec<usize>, bool)> {
        if seed_indices.is_empty() {
            return Some((vec![], false));
        }
        if seed_indices.len() == 1 {
            return Some((similar(seed_indices[0], use_orientation), false));
        }

        let patch_set: HashSet<usize> = seed_indices.iter().cloned().collect();

        if !self.is_connected_patch(&seed_indices, &patch_set) {
            return None;
        }

        let (patch_order, adjacent_positions) = self.patch_order(&seed_indices, &patch_set);
        let candidates: Vec<HashSet<usize>> = patch_order
            .par_iter()
            .map(|&element| similar(element, false).into_iter().collect())
            .collect();
        let (matched_patches, capped) =
            self.find_patch_matches(&patch_order, &adjacent_positions, &candidates, tolerance);

        let seed_boundary = if check_connected > 0 {
            self.patch_boundary_signature(&patch_order, &patch_set, check_connected)
        } else {
            vec![]
        };
        let seed_direction = if use_orientation {
            average_direction(&patch_order)
        } else {
            None
        };

        let result: HashSet<usize> = matched_patches
            .into_par_iter()
            .filter(|matched| {
                if use_orientation && !directions_match(seed_direction, average_direction(matched), false, tolerance) {
                    return false;
                }
                if check_connected == 0 {
                    return true;
                }
                let matched_set: HashSet<usize> = matched.iter().cloned().collect();

                values_match(
                    &seed_boundary,
                    &self.patch_boundary_signature(matched, &matched_set, check_connected),
                    tolerance,
                )
            })
            .flatten()
            .collect();

        Some((result.into_iter().collect(), capped))
    }

    fn deep_signature(&self, element: usize, depth: usize) -> Cow<'_, [f64]> {
        if depth < FIRST_DEEP_DEPTH {
            Cow::Borrowed(&[])
        } else if depth <= MAX_PRECOMPUTED_DEPTH && element < self.deep_signatures.len() {
            Cow::Borrowed(&self.deep_signatures[element][depth - FIRST_DEEP_DEPTH])
        } else {
            Cow::Owned(self.ring_signature(&[element], HashSet::from([element]), depth))
        }
    }

    // The ring values of the elements up to `depth` steps out from `start`, leaving out those already visited.
    fn ring_signature(&self, start: &[usize], mut visited: HashSet<usize>, depth: usize) -> Vec<f64> {
        let mut frontier = start.to_vec();
        let mut result = Vec::new();

        for _ in 0..depth {
            let mut next = Vec::new();
            for &element in &frontier {
                let Some(neighbors) = self.adjacency.get(element) else {
                    continue;
                };
                for &neighbor in neighbors {
                    if visited.insert(neighbor) {
                        if let Some(values) = self.ring_values.get(neighbor) {
                            result.extend_from_slice(values);
                        }
                        next.push(neighbor);
                    }
                }
            }
            frontier = next;
            if frontier.is_empty() {
                break;
            }
        }

        sort_values(&mut result);
        result
    }

    fn patch_boundary_signature(&self, patch_indices: &[usize], patch_set: &HashSet<usize>, depth: usize) -> Vec<f64> {
        let boundary: Vec<usize> = patch_indices
            .iter()
            .cloned()
            .filter(|&element| {
                self.adjacency
                    .get(element)
                    .is_some_and(|neighbors| neighbors.iter().any(|neighbor| !patch_set.contains(neighbor)))
            })
            .collect();

        self.ring_signature(&boundary, patch_set.clone(), depth)
    }

    fn is_connected_patch(&self, indices: &[usize], patch_set: &HashSet<usize>) -> bool {
        if indices.len() <= 1 {
            return true;
        }

        let mut visited = HashSet::from([indices[0]]);
        let mut queue = VecDeque::from([indices[0]]);

        while let Some(element) = queue.pop_front() {
            let Some(neighbors) = self.adjacency.get(element) else {
                continue;
            };
            for &neighbor in neighbors {
                if patch_set.contains(&neighbor) && visited.insert(neighbor) {
                    queue.push_back(neighbor);
                }
            }
        }

        visited.len() == indices.len()
    }

    // The patch's elements in breadth-first order, and for each one, the earlier positions it neighbours.
    fn patch_order(&self, seed_indices: &[usize], patch_set: &HashSet<usize>) -> (Vec<usize>, Vec<Vec<usize>>) {
        let mut order: Vec<usize> = Vec::new();
        let mut positions: HashMap<usize, usize> = HashMap::new();
        let mut visited = HashSet::from([seed_indices[0]]);
        let mut queue = VecDeque::from([seed_indices[0]]);

        while let Some(element) = queue.pop_front() {
            positions.insert(element, order.len());
            order.push(element);
            if let Some(neighbors) = self.adjacency.get(element) {
                for &neighbor in neighbors {
                    if patch_set.contains(&neighbor) && visited.insert(neighbor) {
                        queue.push_back(neighbor);
                    }
                }
            }
        }

        let adjacent_positions: Vec<Vec<usize>> = order
            .iter()
            .enumerate()
            .map(|(position, &element)| {
                let Some(neighbors) = self.adjacency.get(element) else {
                    return vec![];
                };
                neighbors
                    .iter()
                    .filter_map(|neighbor| positions.get(neighbor).copied().filter(|&other| other < position))
                    .collect()
            })
            .collect();

        (order, adjacent_positions)
    }

    fn find_patch_matches(
        &self,
        patch_order: &[usize],
        adjacent_positions: &[Vec<usize>],
        candidates: &[HashSet<usize>],
        tolerance: f64,
    ) -> (Vec<Vec<usize>>, bool) {
        if candidates.is_empty() {
            return (vec![], false);
        }

        let total = AtomicUsize::new(0);
        let any_capped = AtomicBool::new(false);
        let search = PatchSearch {
            graph: self,
            patch_order,
            adjacent_positions,
            candidates,
            tolerance,
            total: &total,
        };

        let results: Vec<Vec<usize>> = candidates[0]
            .par_iter()
            .flat_map(|&first| {
                if total.load(Ordering::Relaxed) >= MAX_MATCHES || first >= self.adjacency.len() {
                    return vec![];
                }
                let mut state = PatchState {
                    mapping: vec![first],
                    used: HashSet::from([first]),
                    results: Vec::new(),
                    operations: 0,
                };
                search.backtrack(1, &mut state);
                if state.operations >= PER_CANDIDATE_OPERATIONS_LIMIT {
                    any_capped.store(true, Ordering::Relaxed);
                }
                state.results
            })
            .collect();

        let capped = total.load(Ordering::Relaxed) >= MAX_MATCHES || any_capped.load(Ordering::Relaxed);
        (results, capped)
    }

    fn pair_angle(&self, element: usize, neighbor: usize) -> Option<f64> {
        self.pair_angles
            .get(element)?
            .iter()
            .find(|(other, _)| *other == neighbor)
            .map(|(_, angle)| *angle)
    }
}

// What one search for patches like the seed patch shares between the tasks that run in parallel.
struct PatchSearch<'a> {
    graph: &'a ElementGraph,
    patch_order: &'a [usize],
    adjacent_positions: &'a [Vec<usize>],
    candidates: &'a [HashSet<usize>],
    tolerance: f64,
    total: &'a AtomicUsize,
}

// One task's search from one first element: the elements mapped to the
// patch so far, the patches found, and how many steps the task has taken.
struct PatchState {
    mapping: Vec<usize>,
    used: HashSet<usize>,
    results: Vec<Vec<usize>>,
    operations: usize,
}

impl PatchSearch<'_> {
    fn stopped(&self, state: &PatchState) -> bool {
        self.total.load(Ordering::Relaxed) >= MAX_MATCHES || state.operations >= PER_CANDIDATE_OPERATIONS_LIMIT
    }

    fn backtrack(&self, position: usize, state: &mut PatchState) {
        if self.stopped(state) {
            return;
        }

        if position == self.patch_order.len() {
            state.results.push(state.mapping.clone());
            self.total.fetch_add(1, Ordering::Relaxed);
            return;
        }

        let adjacency = &self.graph.adjacency;
        let adjacent = &self.adjacent_positions[position];
        let to_try: Vec<usize> = if adjacent.is_empty() {
            self.candidates[position].iter().cloned().collect()
        } else {
            let Some(first_neighbors) = adjacency.get(state.mapping[adjacent[0]]) else {
                return;
            };
            first_neighbors
                .iter()
                .filter(|&&candidate| {
                    self.candidates[position].contains(&candidate)
                        && adjacent[1..].iter().all(|&other| {
                            adjacency
                                .get(state.mapping[other])
                                .is_some_and(|neighbors| neighbors.contains(&candidate))
                        })
                })
                .cloned()
                .collect()
        };

        let seed = self.patch_order[position];
        for candidate in to_try {
            if self.stopped(state) {
                return;
            }
            if state.used.contains(&candidate) || !self.angles_match(seed, candidate, position, state) {
                continue;
            }

            state.mapping.push(candidate);
            state.used.insert(candidate);
            state.operations += 1;
            self.backtrack(position + 1, state);
            state.mapping.pop();
            state.used.remove(&candidate);
        }
    }

    // The angle between the candidate and each element it neighbours in the mapping must match the angle
    // between the seed and the patch's element in the same place. A pair without a known angle is not compared.
    fn angles_match(&self, seed: usize, candidate: usize, position: usize, state: &PatchState) -> bool {
        let pair_angles = &self.graph.pair_angles;
        if seed >= pair_angles.len() || candidate >= pair_angles.len() {
            return true;
        }

        self.adjacent_positions[position].iter().all(|&other| {
            match (
                self.graph.pair_angle(seed, self.patch_order[other]),
                self.graph.pair_angle(candidate, state.mapping[other]),
            ) {
                (Some(seed_angle), Some(candidate_angle)) => (seed_angle - candidate_angle).abs() <= self.tolerance,
                _ => true,
            }
        })
    }
}
