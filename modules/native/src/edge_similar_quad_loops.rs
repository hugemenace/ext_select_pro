// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::quad_loop::quad_loop_step;
use crate::vector::{
    vector_add, vector_cross, vector_dot, vector_length, vector_normalize, vector_scale, vector_subtract, vector_zero,
};
use pyo3::prelude::*;
use rayon::prelude::*;
use std::collections::HashSet;

const UNASSIGNED: usize = usize::MAX;
const SHAPE_SAMPLES: usize = 64;
// A path or radius shorter than this has no shape to compare.
const MIN_LENGTH: f64 = 1e-12;

struct QuadLoop {
    edges: Vec<usize>,
    closed: bool,
    shape: Vec<f64>,
}

struct Seed {
    angles: Vec<f64>,
    closed: bool,
    face_counts: Vec<usize>,
    shape: Vec<f64>,
}

#[pyclass]
pub struct EdgeSimilarQuadLoops {
    loops: Vec<QuadLoop>,
    edge_loop: Vec<usize>,
    edge_angles: Vec<f64>,
    edge_face_count: Vec<usize>,
    edge_hidden: Vec<bool>,
}

#[pymethods]
impl EdgeSimilarQuadLoops {
    #[new]
    pub fn new(
        vert_positions: Vec<[f64; 3]>,
        edge_verts: Vec<[usize; 2]>,
        edge_faces: Vec<Vec<usize>>,
        vert_edges: Vec<Vec<usize>>,
        edge_angles: Vec<f64>,
        edge_hidden: Vec<bool>,
    ) -> Self {
        let edge_count = edge_verts.len();
        let mut edge_loop = vec![UNASSIGNED; edge_count];
        let mut loops: Vec<QuadLoop> = Vec::new();

        for start in 0..edge_count {
            if edge_loop[start] != UNASSIGNED {
                continue;
            }

            let loop_index = loops.len();
            let mut edges = vec![start];
            let mut closed = false;
            // Vertices reached walking out of each end of the start edge, in walk order.
            let mut side_paths: [Vec<usize>; 2] = [Vec::new(), Vec::new()];
            edge_loop[start] = loop_index;

            for (side, &first_vert) in edge_verts[start].iter().enumerate() {
                let mut edge = start;
                let mut vert = first_vert;
                side_paths[side].push(vert);

                while let Some(next) = quad_loop_step(edge, vert, &edge_faces, &vert_edges) {
                    if next == start {
                        closed = true;
                        break;
                    }
                    if edge_loop[next] != UNASSIGNED {
                        break;
                    }
                    edge_loop[next] = loop_index;
                    edges.push(next);
                    let [vert0, vert1] = edge_verts[next];
                    vert = if vert0 == vert { vert1 } else { vert0 };
                    edge = next;
                    side_paths[side].push(vert);
                }

                if closed {
                    break;
                }
            }

            let [mut path, forward_path] = side_paths;
            path.reverse();
            path.extend(forward_path);
            let points: Vec<[f64; 3]> = path.iter().map(|&vert| vert_positions[vert]).collect();
            let shape = shape_profile(&points, closed);

            loops.push(QuadLoop { edges, closed, shape });
        }

        let edge_face_count = edge_faces.iter().map(|faces| faces.len()).collect();

        Self {
            loops,
            edge_loop,
            edge_angles,
            edge_face_count,
            edge_hidden,
        }
    }

    // `None` means that no quad loop is fully selected.
    pub fn compute(
        &self,
        selected_edges: Vec<usize>,
        angle_tolerance: f64,
        shape_tolerance: f64,
        use_signed_angle: bool,
        match_edge_count: bool,
    ) -> Option<Vec<usize>> {
        let selected: HashSet<usize> = selected_edges
            .into_iter()
            .filter(|&edge| edge < self.edge_loop.len())
            .collect();

        let mut seed_loops: Vec<usize> = selected.iter().map(|&edge| self.edge_loop[edge]).collect();
        seed_loops.sort_unstable();
        seed_loops.dedup();
        seed_loops.retain(|&loop_index| self.loops[loop_index].edges.iter().all(|edge| selected.contains(edge)));

        if seed_loops.is_empty() {
            return None;
        }

        let seeds: Vec<Seed> = seed_loops
            .iter()
            .map(|&loop_index| {
                let quad_loop = &self.loops[loop_index];
                let mut face_counts: Vec<usize> =
                    quad_loop.edges.iter().map(|&edge| self.edge_face_count[edge]).collect();
                face_counts.sort_unstable();
                face_counts.dedup();

                Seed {
                    angles: self._sorted_angles(quad_loop, use_signed_angle),
                    closed: quad_loop.closed,
                    face_counts,
                    shape: quad_loop.shape.clone(),
                }
            })
            .collect();

        // The shape tolerance is a factor from 0 to 1, but differences between shape profiles
        // have no upper limit. Mapping the factor through `t / (1 - t)` keeps a small factor
        // close to the difference it allows, and lets a factor of 1 accept any shape.
        let max_shape_distance = if shape_tolerance >= 1.0 {
            f64::INFINITY
        } else {
            shape_tolerance / (1.0 - shape_tolerance)
        };

        let matching: Vec<usize> = self
            .loops
            .par_iter()
            .filter(|quad_loop| {
                self._loop_matches(
                    quad_loop,
                    &seeds,
                    angle_tolerance,
                    max_shape_distance,
                    use_signed_angle,
                    match_edge_count,
                )
            })
            .flat_map_iter(|quad_loop| quad_loop.edges.iter().copied())
            .collect();

        Some(matching)
    }
}

impl EdgeSimilarQuadLoops {
    fn _angle(&self, edge: usize, use_signed_angle: bool) -> f64 {
        if use_signed_angle {
            self.edge_angles[edge]
        } else {
            self.edge_angles[edge].abs()
        }
    }

    fn _sorted_angles(&self, quad_loop: &QuadLoop, use_signed_angle: bool) -> Vec<f64> {
        let mut angles: Vec<f64> = quad_loop
            .edges
            .iter()
            .map(|&edge| self._angle(edge, use_signed_angle))
            .collect();
        angles.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));

        angles
    }

    fn _loop_matches(
        &self,
        quad_loop: &QuadLoop,
        seeds: &[Seed],
        angle_tolerance: f64,
        max_shape_distance: f64,
        use_signed_angle: bool,
        match_edge_count: bool,
    ) -> bool {
        if quad_loop.edges.iter().any(|&edge| self.edge_hidden[edge]) {
            return false;
        }

        let angles = self._sorted_angles(quad_loop, use_signed_angle);

        seeds.iter().any(|seed| {
            seed.closed == quad_loop.closed
                && (!match_edge_count || seed.angles.len() == angles.len())
                && quad_loop
                    .edges
                    .iter()
                    .all(|&edge| seed.face_counts.contains(&self.edge_face_count[edge]))
                && profiles_match(&seed.angles, &angles, angle_tolerance)
                && profiles_match(&seed.shape, &quad_loop.shape, max_shape_distance)
        })
    }
}

// A description of a loop's outline that does not change with scale, rotation, mirroring or the start point. The
// path is resampled at evenly spaced points along its length and flattened onto its best-fit plane, by Newell's
// method. Each point's distance from the centre is then divided by the mean distance, and the distances are
// sorted. A circle gives a flat profile of ones, and a stretched or pinched outline spreads it out.
fn shape_profile(points: &[[f64; 3]], closed: bool) -> Vec<f64> {
    let samples = resample_path(points, closed);
    let centroid = vector_scale(
        samples.iter().fold(vector_zero(), |sum, &point| vector_add(sum, point)),
        1.0 / samples.len() as f64,
    );

    let mut normal = vector_zero();
    for (index, &point) in samples.iter().enumerate() {
        let next = samples[(index + 1) % samples.len()];
        normal = vector_add(
            normal,
            vector_cross(vector_subtract(point, centroid), vector_subtract(next, centroid)),
        );
    }
    let normal = vector_normalize(normal);

    let mut radii: Vec<f64> = samples
        .iter()
        .map(|&point| {
            let offset = vector_subtract(point, centroid);
            match normal {
                Some(unit_normal) => vector_length(vector_subtract(
                    offset,
                    vector_scale(unit_normal, vector_dot(offset, unit_normal)),
                )),
                None => vector_length(offset),
            }
        })
        .collect();

    let mean_radius = radii.iter().sum::<f64>() / radii.len() as f64;
    if mean_radius > MIN_LENGTH {
        radii.iter_mut().for_each(|radius| *radius /= mean_radius);
    }
    radii.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));

    radii
}

// The points are spaced evenly along the path's length, so that dense and sparse parts of a loop count equally.
fn resample_path(points: &[[f64; 3]], closed: bool) -> Vec<[f64; 3]> {
    let mut path = points.to_vec();
    if closed {
        path.push(points[0]);
    }

    let segment_lengths: Vec<f64> = path
        .windows(2)
        .map(|pair| vector_length(vector_subtract(pair[1], pair[0])))
        .collect();
    let total_length: f64 = segment_lengths.iter().sum();

    if segment_lengths.is_empty() || total_length <= MIN_LENGTH {
        return vec![points[0]; SHAPE_SAMPLES];
    }

    let divisions = if closed { SHAPE_SAMPLES } else { SHAPE_SAMPLES - 1 };
    let mut samples = Vec::with_capacity(SHAPE_SAMPLES);
    let mut segment = 0;
    let mut segment_start = 0.0;

    for sample in 0..SHAPE_SAMPLES {
        let target = total_length * sample as f64 / divisions as f64;
        while segment < segment_lengths.len() - 1 && segment_start + segment_lengths[segment] < target {
            segment_start += segment_lengths[segment];
            segment += 1;
        }
        let length = segment_lengths[segment];
        let fraction = if length > 0.0 {
            ((target - segment_start) / length).clamp(0.0, 1.0)
        } else {
            0.0
        };
        samples.push(vector_add(
            path[segment],
            vector_scale(vector_subtract(path[segment + 1], path[segment]), fraction),
        ));
    }

    samples
}

// Both sorted profiles are resampled to the longer one's length and must agree point by point, so that the
// order and number of edges do not matter. Loops of the same length compare rank by rank, so a mirrored copy
// of the seed matches exactly, but a loop with the same mean and a different spread of angles does not.
fn profiles_match(a: &[f64], b: &[f64], tolerance: f64) -> bool {
    let count = a.len().max(b.len());

    (0..count).all(|sample| (sample_profile(a, sample, count) - sample_profile(b, sample, count)).abs() <= tolerance)
}

// The value of a sorted profile at sample `index` of `count` evenly spaced samples, interpolated linearly.
fn sample_profile(sorted: &[f64], index: usize, count: usize) -> f64 {
    if sorted.len() == 1 || count == 1 {
        return sorted[0];
    }

    let position = index as f64 * (sorted.len() - 1) as f64 / (count - 1) as f64;
    let low = position.floor() as usize;
    let high = (low + 1).min(sorted.len() - 1);

    sorted[low] + (sorted[high] - sorted[low]) * (position - low as f64)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};
    use std::f64::consts::PI;

    fn quad_loops(mesh: &TestMesh, edge_hidden: Vec<bool>) -> EdgeSimilarQuadLoops {
        EdgeSimilarQuadLoops::new(
            mesh.positions.clone(),
            mesh.edges.clone(),
            mesh.edge_faces(),
            mesh.vert_edges(),
            mesh.edge_angles(),
            edge_hidden,
        )
    }

    fn ring(mesh: &TestMesh, sides: usize, row: usize, offset: usize) -> Vec<usize> {
        let start = offset + row * sides;

        sorted(
            (0..sides)
                .map(|side| mesh.edge(start + side, start + (side + 1) % sides))
                .collect(),
        )
    }

    fn column(mesh: &TestMesh, sides: usize, rows: usize, side: usize) -> Vec<usize> {
        sorted(
            (0..rows)
                .map(|row| mesh.edge(row * sides + side, (row + 1) * sides + side))
                .collect(),
        )
    }

    fn matching(
        quad_loops: &EdgeSimilarQuadLoops,
        seed: Vec<usize>,
        shape_tolerance: f64,
        signed: bool,
        count: bool,
    ) -> Option<Vec<usize>> {
        quad_loops
            .compute(seed, 0.01, shape_tolerance, signed, count)
            .map(sorted)
    }

    #[test]
    fn a_quad_loop_runs_around_a_ring_and_up_a_column() {
        let tube = TestMesh::tube(6, 3);
        let quad_loops = quad_loops(&tube, none_hidden(tube.edges.len()));
        let loop_of = |edge: usize| sorted(quad_loops.loops[quad_loops.edge_loop[edge]].edges.clone());

        assert_eq!(loop_of(tube.edge(6, 7)), ring(&tube, 6, 1, 0));
        assert!(quad_loops.loops[quad_loops.edge_loop[tube.edge(6, 7)]].closed);
        assert_eq!(loop_of(tube.edge(6, 12)), column(&tube, 6, 3, 0));
        assert!(!quad_loops.loops[quad_loops.edge_loop[tube.edge(6, 12)]].closed);
    }

    // The rings at the ends of the tube have one face per edge, and the rings between them have two.
    #[test]
    fn a_ring_matches_the_rings_with_the_same_number_of_faces() {
        let tube = TestMesh::tube(6, 4);
        let quad_loops = quad_loops(&tube, none_hidden(tube.edges.len()));
        let inner_rings = sorted([1, 2, 3].iter().flat_map(|&row| ring(&tube, 6, row, 0)).collect());
        let end_rings = sorted([0, 4].iter().flat_map(|&row| ring(&tube, 6, row, 0)).collect());

        assert_eq!(
            matching(&quad_loops, ring(&tube, 6, 2, 0), 0.1, false, false),
            Some(inner_rings)
        );
        assert_eq!(
            matching(&quad_loops, ring(&tube, 6, 0, 0), 0.1, false, false),
            Some(end_rings)
        );
    }

    #[test]
    fn an_open_loop_matches_open_loops_only() {
        let tube = TestMesh::tube(6, 2);
        let quad_loops = quad_loops(&tube, none_hidden(tube.edges.len()));
        let columns = sorted((0..6).flat_map(|side| column(&tube, 6, 2, side)).collect());

        assert_eq!(
            matching(&quad_loops, column(&tube, 6, 2, 0), 1.0, false, false),
            Some(columns)
        );
    }

    #[test]
    fn a_loop_that_is_not_fully_selected_is_not_a_seed() {
        let tube = TestMesh::tube(6, 2);
        let quad_loops = quad_loops(&tube, none_hidden(tube.edges.len()));
        let mut partial = ring(&tube, 6, 1, 0);
        partial.pop();

        assert_eq!(quad_loops.compute(partial, 0.01, 0.1, false, false), None);
    }

    #[test]
    fn a_loop_with_a_hidden_edge_does_not_match() {
        let tube = TestMesh::tube(6, 4);
        let quad_loops = quad_loops(&tube, hidden(tube.edges.len(), &[tube.edge(12, 13)]));
        let rings_one_and_three = sorted([1, 3].iter().flat_map(|&row| ring(&tube, 6, row, 0)).collect());

        assert_eq!(
            matching(&quad_loops, ring(&tube, 6, 1, 0), 0.1, false, false),
            Some(rings_one_and_three)
        );
    }

    // The shape profile is each point's distance from the loop's centre, so a squashed ring differs from a round one.
    #[test]
    fn a_ring_of_a_different_shape_matches_only_at_a_high_shape_tolerance() {
        let mut tube = TestMesh::tube(16, 4);
        for position in &mut tube.positions[2 * 16..3 * 16] {
            position[1] *= 0.3;
        }
        let quad_loops = quad_loops(&tube, none_hidden(tube.edges.len()));
        let seed = ring(&tube, 16, 1, 0);
        let round = sorted([1, 3].iter().flat_map(|&row| ring(&tube, 16, row, 0)).collect());
        let all = sorted([1, 2, 3].iter().flat_map(|&row| ring(&tube, 16, row, 0)).collect());

        assert_eq!(
            quad_loops.compute(seed.clone(), PI, 0.1, false, false).map(sorted),
            Some(round)
        );
        assert_eq!(quad_loops.compute(seed, PI, 1.0, false, false).map(sorted), Some(all));
    }

    #[test]
    fn matching_the_edge_count_leaves_out_loops_of_another_length() {
        let small = TestMesh::tube(12, 2);
        let mesh = TestMesh::tube(12, 2).joined(TestMesh::tube(24, 2).translated([5.0, 0.0, 0.0]));
        let quad_loops = quad_loops(&mesh, none_hidden(mesh.edges.len()));
        let seed = ring(&mesh, 12, 1, 0);
        let both = sorted(
            ring(&mesh, 12, 1, 0)
                .into_iter()
                .chain(ring(&mesh, 24, 1, small.positions.len()))
                .collect(),
        );

        assert_eq!(
            quad_loops.compute(seed.clone(), 0.01, 0.1, false, false).map(sorted),
            Some(both)
        );
        assert_eq!(
            quad_loops.compute(seed, 0.01, 0.1, false, true).map(sorted),
            Some(ring(&mesh, 12, 1, 0))
        );
    }

    // Inside a tube with its faces pointing inwards, the edges along it are concave.
    #[test]
    fn a_signed_angle_tells_a_concave_loop_from_a_convex_one() {
        let outer = TestMesh::tube(6, 2);
        let mesh = TestMesh::tube(6, 2).joined(TestMesh::tube(6, 2).flipped().translated([5.0, 0.0, 0.0]));
        let quad_loops = quad_loops(&mesh, none_hidden(mesh.edges.len()));
        let seed = column(&mesh, 6, 2, 0);
        let outer_columns: Vec<usize> = sorted((0..6).flat_map(|side| column(&outer, 6, 2, side)).collect());

        assert_eq!(
            quad_loops.compute(seed.clone(), 0.01, 1.0, true, false).map(sorted),
            Some(outer_columns)
        );
        assert_eq!(
            quad_loops
                .compute(seed, 0.01, 1.0, false, false)
                .map(|edges| edges.len()),
            Some(24)
        );
    }

    #[test]
    fn profiles_of_different_lengths_compare_at_the_same_ranks() {
        assert!(profiles_match(&[0.0, 1.0], &[0.0, 0.5, 1.0], 1e-12));
        assert!(!profiles_match(&[0.0, 1.0], &[0.0, 0.9, 1.0], 0.1));
        assert_eq!(sample_profile(&[2.0], 3, 5), 2.0);
    }

    // A circle has every point at the mean distance from its centre.
    #[test]
    fn a_circle_has_a_flat_shape_profile() {
        let points: Vec<[f64; 3]> = (0..32)
            .map(|step| {
                let angle = std::f64::consts::TAU * step as f64 / 32.0;

                [angle.cos() * 3.0, angle.sin() * 3.0, 1.0]
            })
            .collect();
        let profile = shape_profile(&points, true);

        assert_eq!(profile.len(), SHAPE_SAMPLES);
        assert!(profile.iter().all(|radius| (radius - 1.0).abs() < 0.01));
    }
}
