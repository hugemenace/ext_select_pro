// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::vector::*;
use pyo3::prelude::*;
use std::collections::HashSet;

const ANGLE_THRESHOLD: f64 = std::f64::consts::PI;
const DEGENERATE_LENGTH_FACTOR: f64 = 1e-4;
// A vector shorter than this has no direction.
const MIN_DIRECTION_LENGTH: f64 = 1e-4;
// If the recent edges average less than this length, the length of a candidate is not compared.
const MIN_AVERAGE_EDGE_LENGTH: f64 = 0.001;
// The weights of the parts of a candidate edge's score. The candidate with the lowest score is followed.
const DIRECTION_WEIGHT: f64 = 2.0;
const FACE_ANGLE_WEIGHT: f64 = 2.0;
const LENGTH_WEIGHT: f64 = 0.05;
const LEAVING_BOUNDARY_PENALTY: f64 = 2.0;
const SHARED_FACE_WEIGHT: f64 = 0.25;
const PLANARITY_WEIGHT: f64 = 0.25;
// If more than this share of the recent edges are on a boundary, the path is following that boundary.
const BOUNDARY_SHARE: f64 = 0.5;
const RECENT_BOUNDARY_EDGES: usize = 3;
// Scores are multiplied by this and rounded up before they are compared, to ignore differences in the last digits.
const SCORE_ROUNDING: f64 = 1e7;
// If the two best scores are this close, the path has no clear way forward and stops.
const TIE_TOLERANCE: f64 = 1e-3;

struct Mesh {
    vert_positions: Vec<[f64; 3]>,
    edge_verts: Vec<[usize; 2]>,
    edge_faces: Vec<Vec<usize>>,
    face_normals: Vec<[f64; 3]>,
    face_edges: Vec<Vec<usize>>,
    vert_edges: Vec<Vec<usize>>,
    vert_faces: Vec<Vec<usize>>,
    edge_has_marks: Vec<bool>,
    edge_hidden: Vec<bool>,
}

#[derive(Clone)]
struct EdgeHistoryEntry {
    edge: usize,
    direction: [f64; 3],
}

#[derive(Default)]
struct PathQuality {
    is_complete_loop: bool,
    fork_count: usize,
    dead_end_count: usize,
    length: usize,
}

fn edge_other_vert(mesh: &Mesh, edge: usize, vert: usize) -> usize {
    let [vert0, vert1] = mesh.edge_verts[edge];
    if vert0 == vert { vert1 } else { vert0 }
}

fn edge_length(mesh: &Mesh, edge: usize) -> f64 {
    let [vert0, vert1] = mesh.edge_verts[edge];
    vector_length(vector_subtract(mesh.vert_positions[vert0], mesh.vert_positions[vert1]))
}

fn edge_direction_from_vert(mesh: &Mesh, edge: usize, vert: usize) -> [f64; 3] {
    let other = edge_other_vert(mesh, edge, vert);
    vector_subtract(mesh.vert_positions[other], mesh.vert_positions[vert])
}

fn get_shared_face(mesh: &Mesh, edge1: usize, edge2: usize) -> Option<usize> {
    mesh.edge_faces[edge1]
        .iter()
        .find(|&&face| mesh.edge_faces[edge2].contains(&face))
        .copied()
}

fn get_shared_face_count(mesh: &Mesh, edge1: usize, edge2: usize) -> usize {
    mesh.edge_faces[edge1]
        .iter()
        .filter(|face| mesh.edge_faces[edge2].contains(face))
        .count()
}

// The signed angle between an edge's two faces, as Blender's `calc_face_angle_signed` gives it.
fn calc_face_angle_signed(mesh: &Mesh, edge: usize) -> Option<f64> {
    if mesh.edge_faces[edge].len() != 2 {
        return None;
    }

    let face0 = mesh.edge_faces[edge][0];
    let face1 = mesh.edge_faces[edge][1];
    let normal0 = mesh.face_normals[face0];
    let normal1 = mesh.face_normals[face1];

    if vector_length(normal0) < MIN_DIRECTION_LENGTH || vector_length(normal1) < MIN_DIRECTION_LENGTH {
        return None;
    }

    let dot = vector_dot(normal0, normal1).clamp(-1.0, 1.0);
    let angle = dot.acos();

    // The order of an edge's vertices does not follow the winding of its faces, so the edge's
    // direction is taken from its first face's winding instead, as Blender does. With that
    // direction, the cross product of the normals points along the edge where the edge is convex.
    let direction = winding_direction(mesh, edge, face0)?;
    let sign = if vector_dot(vector_cross(normal0, normal1), direction) > 0.0 {
        1.0
    } else {
        -1.0
    };

    Some(angle * sign)
}

// A face's edges are listed in its winding order, so the edge after this one shares the vertex the winding reaches.
fn winding_direction(mesh: &Mesh, edge: usize, face: usize) -> Option<[f64; 3]> {
    let edges = &mesh.face_edges[face];
    let index = edges.iter().position(|&face_edge| face_edge == edge)?;
    let next = edges[(index + 1) % edges.len()];
    let [vert0, vert1] = mesh.edge_verts[edge];
    let (start, end) = if mesh.edge_verts[next].contains(&vert1) {
        (vert0, vert1)
    } else {
        (vert1, vert0)
    };

    Some(vector_subtract(mesh.vert_positions[end], mesh.vert_positions[start]))
}

fn calc_face_angle(mesh: &Mesh, edge: usize) -> Option<f64> {
    calc_face_angle_signed(mesh, edge).map(|angle| angle.abs())
}

// The faces round `vert` from `start_face` onwards, each with the edge at `vert` that leads on to the next face.
fn walk_fan(mesh: &Mesh, vert: usize, start_edge: usize, start_face: usize) -> Vec<(usize, usize)> {
    let max_steps = mesh.vert_faces[vert].len() + 1;
    let mut visited_faces = HashSet::new();
    let mut current_face = start_face;
    let mut current_edge = start_edge;
    let mut result = Vec::new();

    for _ in 0..max_steps {
        if visited_faces.contains(&current_face) {
            break;
        }
        visited_faces.insert(current_face);

        let next_edge = mesh.face_edges[current_face]
            .iter()
            .find(|&&edge| edge != current_edge && mesh.edge_verts[edge].contains(&vert))
            .copied();

        let Some(next_edge) = next_edge else { break };

        result.push((current_face, next_edge));

        let next_face = mesh.edge_faces[next_edge]
            .iter()
            .find(|&&face| face != current_face)
            .copied();

        let Some(next_face) = next_face else { break };

        current_edge = next_edge;
        current_face = next_face;
    }

    result
}

fn walk_and_unfold(
    mesh: &Mesh,
    incoming_edge: usize,
    candidate_edge: usize,
    pivot_vert: usize,
    start_face: usize,
) -> Option<f64> {
    let mut accumulated_angle = 0.0;
    let mut previous_edge = incoming_edge;

    for (_face, next_edge) in walk_fan(mesh, pivot_vert, incoming_edge, start_face) {
        let previous_direction = edge_direction_from_vert(mesh, previous_edge, pivot_vert);
        let next_direction = edge_direction_from_vert(mesh, next_edge, pivot_vert);

        if vector_length(previous_direction) < MIN_DIRECTION_LENGTH
            || vector_length(next_direction) < MIN_DIRECTION_LENGTH
        {
            previous_edge = next_edge;
            continue;
        }

        let previous_direction = vector_normalize(previous_direction).unwrap();
        let next_direction = vector_normalize(next_direction).unwrap();
        accumulated_angle += vector_angle(previous_direction, next_direction);

        if next_edge == candidate_edge {
            return Some((accumulated_angle - std::f64::consts::PI).abs());
        }

        previous_edge = next_edge;
    }

    None
}

fn simple_angle_deviation(mesh: &Mesh, incoming_edge: usize, candidate_edge: usize, pivot_vert: usize) -> f64 {
    let incoming_direction = edge_direction_from_vert(mesh, incoming_edge, pivot_vert);
    let candidate_direction = edge_direction_from_vert(mesh, candidate_edge, pivot_vert);

    if vector_length(incoming_direction) < MIN_DIRECTION_LENGTH
        || vector_length(candidate_direction) < MIN_DIRECTION_LENGTH
    {
        return std::f64::consts::PI;
    }

    let straight_ahead = vector_scale(vector_normalize(incoming_direction).unwrap(), -1.0);
    let candidate_direction = vector_normalize(candidate_direction).unwrap();

    vector_angle(straight_ahead, candidate_direction)
}

fn unfold_angle_between_edges(mesh: &Mesh, incoming_edge: usize, candidate_edge: usize, pivot_vert: usize) -> f64 {
    if mesh.edge_faces[incoming_edge].len() > 2 || mesh.edge_faces[candidate_edge].len() > 2 {
        return simple_angle_deviation(mesh, incoming_edge, candidate_edge, pivot_vert);
    }

    if let Some(shared_face) = get_shared_face(mesh, incoming_edge, candidate_edge) {
        let face_normal = mesh.face_normals[shared_face];
        let face_normal = match vector_normalize(face_normal) {
            Some(normalized) => normalized,
            None => return simple_angle_deviation(mesh, incoming_edge, candidate_edge, pivot_vert),
        };

        let incoming_direction = edge_direction_from_vert(mesh, incoming_edge, pivot_vert);
        let candidate_direction = edge_direction_from_vert(mesh, candidate_edge, pivot_vert);

        let project = |vector: [f64; 3]| -> Option<[f64; 3]> {
            let projected = vector_subtract(vector, vector_scale(face_normal, vector_dot(vector, face_normal)));
            vector_normalize(projected)
        };

        if let (Some(incoming_projected), Some(candidate_projected)) =
            (project(incoming_direction), project(candidate_direction))
        {
            let straight_ahead = vector_scale(incoming_projected, -1.0);
            return vector_angle(straight_ahead, candidate_projected);
        }

        return simple_angle_deviation(mesh, incoming_edge, candidate_edge, pivot_vert);
    }

    for &face in &mesh.edge_faces[incoming_edge] {
        if let Some(result) = walk_and_unfold(mesh, incoming_edge, candidate_edge, pivot_vert, face) {
            return result;
        }
    }

    simple_angle_deviation(mesh, incoming_edge, candidate_edge, pivot_vert)
}

fn score_face_angle(mesh: &Mesh, current_edge: usize, edge: usize) -> f64 {
    if mesh.edge_faces[current_edge].len() != 2 || mesh.edge_faces[edge].len() != 2 {
        return 0.0;
    }

    let signed = match calc_face_angle_signed(mesh, current_edge) {
        Some(angle) => angle,
        None => return 0.0,
    };

    if signed <= 0.0 {
        return 0.0;
    }

    let current_face_angle = match calc_face_angle(mesh, current_edge) {
        Some(angle) => angle,
        None => return 0.0,
    };
    let edge_face_angle = match calc_face_angle(mesh, edge) {
        Some(angle) => angle,
        None => return 0.0,
    };

    (current_face_angle - edge_face_angle).abs() / std::f64::consts::PI
}

fn get_average_edge_length(mesh: &Mesh, edge_history: &[EdgeHistoryEntry]) -> Option<f64> {
    if edge_history.is_empty() {
        return None;
    }

    const WINDOW_SIZE: usize = 3;
    let recent = &edge_history[edge_history.len().saturating_sub(WINDOW_SIZE)..];
    let lengths: Vec<f64> = recent.iter().map(|entry| edge_length(mesh, entry.edge)).collect();

    if lengths.is_empty() {
        return None;
    }

    Some(lengths.iter().sum::<f64>() / lengths.len() as f64)
}

fn compute_path_normal(mesh: &Mesh, edge_history: &[EdgeHistoryEntry]) -> Option<[f64; 3]> {
    if edge_history.is_empty() {
        return None;
    }

    const WINDOW_SIZE: usize = 5;
    let window = &edge_history[edge_history.len().saturating_sub(WINDOW_SIZE)..];

    let mut accumulated = vector_zero();
    for entry in window {
        for &face in &mesh.edge_faces[entry.edge] {
            let normal = mesh.face_normals[face];
            if vector_length(normal) > MIN_DIRECTION_LENGTH {
                let normal = vector_normalize(normal).unwrap();
                accumulated = vector_add(accumulated, normal);
            }
        }
    }

    if vector_length(accumulated) > MIN_DIRECTION_LENGTH {
        return vector_normalize(accumulated);
    }

    if window.len() < 2 {
        return None;
    }

    accumulated = vector_zero();
    for index in 0..window.len() - 1 {
        let cross = vector_cross(window[index].direction, window[index + 1].direction);
        if vector_length(cross) > MIN_DIRECTION_LENGTH {
            accumulated = vector_add(accumulated, vector_normalize(cross).unwrap());
        }
    }

    if vector_length(accumulated) < MIN_DIRECTION_LENGTH {
        return None;
    }

    vector_normalize(accumulated)
}

fn score_planarity(mesh: &Mesh, edge: usize, pivot_vert: usize, path_normal: Option<[f64; 3]>) -> f64 {
    let Some(path_normal) = path_normal else {
        return 0.0;
    };

    let edge_direction = edge_direction_from_vert(mesh, edge, pivot_vert);
    if vector_length(edge_direction) < MIN_DIRECTION_LENGTH {
        return 0.0;
    }

    vector_dot(vector_normalize(edge_direction).unwrap(), path_normal).abs()
}

fn score_visual_continuity(
    mesh: &Mesh,
    edge: usize,
    head: usize,
    tail: usize,
    current_edge: usize,
    edge_history: &[EdgeHistoryEntry],
    use_length_similarity: bool,
    direction_angle: f64,
) -> f64 {
    let direction_score = direction_angle / ANGLE_THRESHOLD;
    let face_angle_score = score_face_angle(mesh, current_edge, edge);

    let current_direction = vector_subtract(mesh.vert_positions[head], mesh.vert_positions[tail]);
    let other_vert = edge_other_vert(mesh, edge, head);
    let edge_direction = vector_subtract(mesh.vert_positions[other_vert], mesh.vert_positions[head]);

    let angle_score = if vector_length(current_direction) > MIN_DIRECTION_LENGTH
        && vector_length(edge_direction) > MIN_DIRECTION_LENGTH
    {
        let current_direction = vector_normalize(current_direction).unwrap();
        let edge_direction = vector_normalize(edge_direction).unwrap();
        vector_angle(current_direction, edge_direction) / ANGLE_THRESHOLD
    } else {
        1.0
    };

    let combined_direction_score = direction_score.min(angle_score) * DIRECTION_WEIGHT;

    let average_length = get_average_edge_length(mesh, edge_history);
    let length_score = if let Some(average) = average_length {
        if average > MIN_AVERAGE_EDGE_LENGTH {
            let ratio = edge_length(mesh, edge) / average;
            (1.0 - ratio).abs().min(1.0)
        } else {
            0.0
        }
    } else {
        0.0
    };

    let boundary_score = if !edge_history.is_empty() {
        let recent_boundary_count = edge_history[edge_history.len().saturating_sub(RECENT_BOUNDARY_EDGES)..]
            .iter()
            .filter(|entry| mesh.edge_faces[entry.edge].len() <= 1)
            .count();
        let on_boundary_ratio = recent_boundary_count as f64 / edge_history.len().min(RECENT_BOUNDARY_EDGES) as f64;

        if on_boundary_ratio > BOUNDARY_SHARE {
            if mesh.edge_faces[edge].len() <= 1 {
                0.0
            } else {
                LEAVING_BOUNDARY_PENALTY
            }
        } else {
            0.0
        }
    } else {
        0.0
    };

    let shared_faces = get_shared_face_count(mesh, current_edge, edge);
    let length_score_multiplier = if use_length_similarity { LENGTH_WEIGHT } else { 0.0 };

    let path_normal = compute_path_normal(mesh, edge_history);
    let planarity_score = score_planarity(mesh, edge, head, path_normal);

    combined_direction_score
        + face_angle_score * FACE_ANGLE_WEIGHT
        + length_score * length_score_multiplier
        + boundary_score
        + shared_faces as f64 * SHARED_FACE_WEIGHT
        + planarity_score * PLANARITY_WEIGHT
}

fn apply_cluster_penalties(candidates: Vec<(f64, usize, [f64; 3])>) -> Vec<(f64, usize, [f64; 3])> {
    let cluster_threshold = 5_f64.to_radians();
    let mut clusters: Vec<Vec<(f64, usize, [f64; 3])>> = Vec::new();

    'outer: for item in candidates {
        let (_, _, edge_direction) = item;
        for cluster in &mut clusters {
            let cluster_average_direction: [f64; 3] = cluster
                .iter()
                .fold(vector_zero(), |total, (_, _, direction)| vector_add(total, *direction));
            let Some(cluster_average_direction) = vector_normalize(cluster_average_direction) else {
                continue;
            };
            if vector_length(edge_direction) < MIN_DIRECTION_LENGTH {
                continue;
            }
            if vector_angle(edge_direction, cluster_average_direction) <= cluster_threshold {
                cluster.push(item);
                continue 'outer;
            }
        }
        clusters.push(vec![item]);
    }

    let mut updated = Vec::new();
    for cluster in clusters {
        if cluster.len() <= 1 {
            updated.extend(cluster);
            continue;
        }

        let cluster_average_direction: [f64; 3] = cluster
            .iter()
            .fold(vector_zero(), |total, (_, _, direction)| vector_add(total, *direction));
        let Some(cluster_average_direction) = vector_normalize(cluster_average_direction) else {
            updated.extend(cluster);
            continue;
        };

        for (visual_score, edge, edge_direction) in cluster {
            let deviation = if vector_length(edge_direction) > MIN_DIRECTION_LENGTH {
                vector_angle(edge_direction, cluster_average_direction)
            } else {
                0.0
            };
            let penalty = deviation / ANGLE_THRESHOLD;
            updated.push((visual_score + penalty, edge, edge_direction));
        }
    }

    updated
}

#[derive(Clone, Copy)]
struct PathSettings {
    use_length_similarity: bool,
    boundary_angle: f64,
    ignore_marks: bool,
}

fn run_path_search(
    mesh: &Mesh,
    base_edge: usize,
    start_head: usize,
    start_tail: usize,
    newly_selected: &mut HashSet<usize>,
    settings: PathSettings,
) -> (HashSet<usize>, usize) {
    let PathSettings {
        use_length_similarity,
        boundary_angle,
        ignore_marks,
    } = settings;
    let is_manifold = mesh.edge_faces[base_edge].len() >= 2;
    let mut matching_edges = HashSet::new();
    let mut edge_history = Vec::new();

    let initial_direction = vector_subtract(mesh.vert_positions[start_head], mesh.vert_positions[start_tail]);
    let initial_direction = vector_normalize(initial_direction).unwrap_or(vector_zero());
    edge_history.push(EdgeHistoryEntry {
        edge: base_edge,
        direction: initial_direction,
    });

    let degenerate_length = edge_length(mesh, base_edge) * DEGENERATE_LENGTH_FACTOR;

    let mut current_edge = base_edge;
    let mut head = start_head;
    let mut tail = start_tail;
    let mut final_vertex = head;

    for _ in 0..mesh.edge_verts.len() {
        let connected_edges: Vec<usize> = mesh.vert_edges[head]
            .iter()
            .copied()
            .filter(|&edge| edge != current_edge)
            .collect();

        if !ignore_marks {
            let marked = connected_edges.iter().any(|&edge| mesh.edge_has_marks[edge]);
            if marked {
                break;
            }
        }

        if is_manifold && connected_edges.iter().any(|&edge| mesh.edge_faces[edge].len() <= 1) {
            break;
        }

        let connected_edges: Vec<usize> = if is_manifold {
            connected_edges
                .into_iter()
                .filter(|&edge| mesh.edge_faces[edge].len() >= 2)
                .collect()
        } else {
            connected_edges
                .into_iter()
                .filter(|&edge| mesh.edge_faces[edge].len() <= 1)
                .collect()
        };

        if connected_edges.is_empty() {
            break;
        }

        let newly_selected_connected: Vec<usize> = connected_edges
            .iter()
            .copied()
            .filter(|edge| newly_selected.contains(edge))
            .collect();
        if !newly_selected_connected.is_empty() {
            break;
        }

        let mut candidates: Vec<(f64, usize, [f64; 3])> = Vec::new();
        for edge in connected_edges {
            let raw_edge_direction = edge_direction_from_vert(mesh, edge, head);
            if vector_length(raw_edge_direction) < degenerate_length {
                continue;
            }
            let edge_direction = vector_normalize(raw_edge_direction).unwrap();

            let unfolded_deviation = unfold_angle_between_edges(mesh, current_edge, edge, head);
            if unfolded_deviation <= ANGLE_THRESHOLD {
                let score = score_visual_continuity(
                    mesh,
                    edge,
                    head,
                    tail,
                    current_edge,
                    &edge_history,
                    use_length_similarity,
                    unfolded_deviation,
                );
                candidates.push((score, edge, edge_direction));
            }
        }

        if candidates.is_empty() {
            break;
        }

        if candidates.len() > 1 {
            candidates = apply_cluster_penalties(candidates);
        }

        candidates.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap_or(std::cmp::Ordering::Equal));

        let rounded: Vec<f64> = candidates
            .iter()
            .map(|(score, _, _)| (score * SCORE_ROUNDING).ceil() / SCORE_ROUNDING)
            .collect();

        if rounded.len() >= 2 {
            if rounded[0] == rounded[1] {
                break;
            }
            if (rounded[0] - rounded[1]).abs() <= TIE_TOLERANCE {
                break;
            }
        }

        let best_edge = candidates[0].1;
        let best_direction = candidates[0].2;

        // Only a boundary angle of 180° does not bound the path. Python rounds an angle close to 180° up to it.
        if boundary_angle < std::f64::consts::PI {
            let deviation = simple_angle_deviation(mesh, current_edge, best_edge, head);
            if deviation > boundary_angle {
                break;
            }
        }

        if mesh.edge_hidden[best_edge] {
            break;
        }

        matching_edges.insert(best_edge);
        newly_selected.insert(best_edge);
        edge_history.push(EdgeHistoryEntry {
            edge: best_edge,
            direction: best_direction,
        });

        tail = head;
        head = edge_other_vert(mesh, best_edge, head);
        final_vertex = head;
        current_edge = best_edge;
    }

    (matching_edges, final_vertex)
}

fn run_contiguous_path_detection(mesh: &Mesh, base_edge: usize, settings: PathSettings) -> HashSet<usize> {
    let [vert0, vert1] = mesh.edge_verts[base_edge];
    let head = vert1;
    let tail = vert0;

    let mut first_pass_selected = HashSet::new();
    let (first_pass_edges, first_pass_end) =
        run_path_search(mesh, base_edge, head, tail, &mut first_pass_selected, settings);

    if !first_pass_edges.is_empty() && first_pass_end == tail {
        return first_pass_edges;
    }

    let mut second_pass_selected = first_pass_edges.clone();
    let (second_pass_edges, second_pass_end) =
        run_path_search(mesh, base_edge, tail, head, &mut second_pass_selected, settings);

    if !second_pass_edges.is_empty() && second_pass_end == head {
        return second_pass_edges;
    }

    first_pass_edges.union(&second_pass_edges).copied().collect()
}

fn evaluate_path_quality(mesh: &Mesh, base_edge: usize, selected_edges: &HashSet<usize>) -> PathQuality {
    let mut fork_count = 0;
    let mut dead_end_count = 0;
    let [base_vert0, base_vert1] = mesh.edge_verts[base_edge];

    let mut current_edge = base_edge;
    let mut head = base_vert1;
    let mut visited_edges = HashSet::new();
    visited_edges.insert(base_edge);

    let length_forward = loop {
        let connected: Vec<usize> = mesh.vert_edges[head]
            .iter()
            .copied()
            .filter(|&edge| selected_edges.contains(&edge) && edge != current_edge && !visited_edges.contains(&edge))
            .collect();

        match connected.len() {
            0 => {
                if head == base_vert0 {
                    return PathQuality {
                        is_complete_loop: true,
                        fork_count: 0,
                        dead_end_count: 0,
                        length: visited_edges.len(),
                    };
                }
                dead_end_count += 1;
                break visited_edges.len();
            }
            1 => {
                current_edge = connected[0];
                visited_edges.insert(current_edge);
                head = edge_other_vert(mesh, current_edge, head);
                if current_edge == base_edge {
                    return PathQuality {
                        is_complete_loop: true,
                        fork_count: 0,
                        dead_end_count: 0,
                        length: visited_edges.len(),
                    };
                }
            }
            _ => {
                fork_count += 1;
                break visited_edges.len();
            }
        }
    };

    let mut current_edge = base_edge;
    let mut head = base_vert0;
    let mut visited_backward: HashSet<usize> = HashSet::new();

    loop {
        let connected: Vec<usize> = mesh.vert_edges[head]
            .iter()
            .copied()
            .filter(|&edge| {
                selected_edges.contains(&edge)
                    && edge != current_edge
                    && !visited_edges.contains(&edge)
                    && !visited_backward.contains(&edge)
            })
            .collect();

        match connected.len() {
            0 => {
                if head != base_vert1 {
                    dead_end_count += 1;
                }
                break;
            }
            1 => {
                current_edge = connected[0];
                visited_backward.insert(current_edge);
                head = edge_other_vert(mesh, current_edge, head);
                if current_edge == base_edge {
                    return PathQuality {
                        is_complete_loop: true,
                        fork_count: 0,
                        dead_end_count: 0,
                        length: length_forward + visited_backward.len(),
                    };
                }
            }
            _ => {
                fork_count += 1;
                break;
            }
        }
    }

    PathQuality {
        is_complete_loop: false,
        fork_count,
        dead_end_count,
        length: length_forward + visited_backward.len(),
    }
}

fn is_better_quality(a: &PathQuality, b: &PathQuality) -> bool {
    if a.is_complete_loop != b.is_complete_loop {
        return a.is_complete_loop;
    }
    if a.fork_count != b.fork_count {
        return a.fork_count < b.fork_count;
    }
    if a.dead_end_count != b.dead_end_count {
        return a.dead_end_count < b.dead_end_count;
    }

    a.length >= b.length
}

fn find_best_path(mesh: &Mesh, base_edge: usize, boundary_angle: f64, ignore_marks: bool) -> HashSet<usize> {
    let settings = PathSettings {
        use_length_similarity: true,
        boundary_angle,
        ignore_marks,
    };
    let with_length = run_contiguous_path_detection(mesh, base_edge, settings);
    let mut full_with = with_length.clone();
    full_with.insert(base_edge);
    let quality = evaluate_path_quality(mesh, base_edge, &full_with);

    if quality.is_complete_loop || (quality.fork_count == 0 && quality.dead_end_count == 0) {
        return with_length;
    }

    let without_length = run_contiguous_path_detection(
        mesh,
        base_edge,
        PathSettings {
            use_length_similarity: false,
            ..settings
        },
    );
    let mut full_without = without_length.clone();
    full_without.insert(base_edge);
    let quality_without_length = evaluate_path_quality(mesh, base_edge, &full_without);

    if is_better_quality(&quality_without_length, &quality) {
        return without_length;
    }

    with_length
}

fn isolate_loop(edges: HashSet<usize>, base_edge: usize, mesh: &Mesh) -> HashSet<usize> {
    if edges.is_empty() {
        return edges;
    }

    let [base_vert0, base_vert1] = mesh.edge_verts[base_edge];
    let edges_set = edges.clone();
    let mut all_loops: Vec<Vec<usize>> = Vec::new();

    fn walk_from(
        mesh: &Mesh,
        edges_set: &HashSet<usize>,
        start_edge: usize,
        start_vert: usize,
        target_vert: usize,
        visited: HashSet<usize>,
        path: Vec<usize>,
        all_loops: &mut Vec<Vec<usize>>,
    ) {
        let mut current_edge = start_edge;
        let mut current_vert = start_vert;
        let mut current_path = path;
        let mut visited = visited;

        loop {
            if current_vert == target_vert {
                all_loops.push(current_path);
                return;
            }

            let connected: Vec<usize> = mesh.vert_edges[current_vert]
                .iter()
                .copied()
                .filter(|&edge| edges_set.contains(&edge) && edge != current_edge && !visited.contains(&edge))
                .collect();

            match connected.len() {
                0 => return,
                1 => {
                    let next_edge = connected[0];
                    current_path.push(next_edge);
                    visited.insert(next_edge);
                    current_vert = edge_other_vert(mesh, next_edge, current_vert);
                    current_edge = next_edge;
                }
                _ => {
                    for branch_edge in connected {
                        let mut new_visited = visited.clone();
                        new_visited.insert(branch_edge);
                        let next_vert = edge_other_vert(mesh, branch_edge, current_vert);
                        let mut new_path = current_path.clone();
                        new_path.push(branch_edge);
                        walk_from(
                            mesh,
                            edges_set,
                            branch_edge,
                            next_vert,
                            target_vert,
                            new_visited,
                            new_path,
                            all_loops,
                        );
                    }
                    return;
                }
            }
        }
    }

    let mut start_visited = HashSet::new();
    start_visited.insert(base_edge);
    walk_from(
        mesh,
        &edges_set,
        base_edge,
        base_vert0,
        base_vert1,
        start_visited,
        Vec::new(),
        &mut all_loops,
    );

    if let Some(shortest) = all_loops.into_iter().min_by_key(|path| path.len()) {
        return shortest.into_iter().collect();
    }

    edges
}

#[pyclass]
pub struct ContiguousEdgeMesh {
    mesh: Mesh,
}

#[pymethods]
impl ContiguousEdgeMesh {
    #[new]
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        vert_positions: Vec<[f64; 3]>,
        edge_verts: Vec<[usize; 2]>,
        edge_faces: Vec<Vec<usize>>,
        face_normals: Vec<[f64; 3]>,
        face_edges: Vec<Vec<usize>>,
        vert_edges: Vec<Vec<usize>>,
        vert_faces: Vec<Vec<usize>>,
        edge_has_marks: Vec<bool>,
        edge_hidden: Vec<bool>,
    ) -> Self {
        Self {
            mesh: Mesh {
                vert_positions,
                edge_verts,
                edge_faces,
                face_normals,
                face_edges,
                vert_edges,
                vert_faces,
                edge_has_marks,
                edge_hidden,
            },
        }
    }

    pub fn find_paths(&self, base_edge_indices: Vec<usize>, boundary_angle: f64, ignore_marks: bool) -> Vec<usize> {
        let mut all_final_edges: HashSet<usize> = HashSet::new();

        for base_edge in base_edge_indices {
            let newly_selected = find_best_path(&self.mesh, base_edge, boundary_angle, ignore_marks);
            let newly_selected = isolate_loop(newly_selected, base_edge, &self.mesh);
            all_final_edges.insert(base_edge);
            all_final_edges.extend(newly_selected);
        }

        all_final_edges.into_iter().collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, sorted};

    const NO_LIMIT: f64 = std::f64::consts::PI;

    fn paths(mesh: &TestMesh, marked: &[usize], hidden_edges: &[usize]) -> ContiguousEdgeMesh {
        ContiguousEdgeMesh::new(
            mesh.positions.clone(),
            mesh.edges.clone(),
            mesh.edge_faces(),
            mesh.face_normals(),
            mesh.face_edges(),
            mesh.vert_edges(),
            mesh.vert_faces(),
            hidden(mesh.edges.len(), marked),
            hidden(mesh.edges.len(), hidden_edges),
        )
    }

    fn ring(tube: &TestMesh, sides: usize, row: usize) -> Vec<usize> {
        sorted(
            (0..sides)
                .map(|side| tube.edge(row * sides + side, row * sides + (side + 1) % sides))
                .collect(),
        )
    }

    // The strip folds up and down, so its inner edges are convex and concave in turn. A test mesh
    // lists each edge's vertices in the order of its first face, but Blender does not, so the strip
    // is also tested with each edge's vertices swapped, and with each face's winding reversed.
    #[test]
    fn the_signed_face_angle_is_negative_exactly_where_an_edge_is_concave() {
        let strip = || {
            let mut strip = TestMesh::grid(4, 1);
            for (index, position) in strip.positions.iter_mut().enumerate() {
                position[2] = (index % 5 % 2) as f64;
            }

            strip
        };

        for (mesh, swapped) in [(strip(), false), (strip(), true), (strip().flipped(), false)] {
            let mut paths = paths(&mesh, &[], &[]);
            if swapped {
                for verts in &mut paths.mesh.edge_verts {
                    verts.reverse();
                }
            }
            let signed: Vec<f64> = (0..mesh.edges.len())
                .map(|edge| calc_face_angle_signed(&paths.mesh, edge).unwrap_or(0.0))
                .collect();

            for (angle, expected) in signed.iter().zip(mesh.edge_angles()) {
                assert!(
                    (angle - expected).abs() < 1e-9,
                    "{signed:?} != {:?}",
                    mesh.edge_angles()
                );
            }
            assert!(signed.iter().any(|&angle| angle > 0.0) && signed.iter().any(|&angle| angle < 0.0));
        }
    }

    #[test]
    fn a_path_around_a_tube_is_a_closed_ring() {
        let tube = TestMesh::tube(8, 3);
        let paths = paths(&tube, &[], &[]);

        assert_eq!(
            sorted(paths.find_paths(vec![tube.edge(8, 9)], NO_LIMIT, false)),
            ring(&tube, 8, 1)
        );
    }

    // A path across a surface stops at a vertex on the boundary of the mesh.
    #[test]
    fn a_path_across_a_surface_runs_straight_to_its_boundary() {
        let tube = TestMesh::tube(8, 3);
        let grid = TestMesh::grid(4, 4);
        let column = sorted((0..3).map(|row| tube.edge(row * 8, (row + 1) * 8)).collect());
        let row_two = sorted((10..14).map(|vert| grid.edge(vert, vert + 1)).collect());

        assert_eq!(
            sorted(self::paths(&tube, &[], &[]).find_paths(vec![tube.edge(8, 16)], NO_LIMIT, false)),
            column
        );
        assert_eq!(
            sorted(self::paths(&grid, &[], &[]).find_paths(vec![grid.edge(11, 12)], NO_LIMIT, false)),
            row_two
        );
    }

    #[test]
    fn a_path_from_a_boundary_edge_follows_the_boundary() {
        let grid = TestMesh::grid(2, 2);
        let paths = paths(&grid, &[], &[]);
        let boundary: Vec<usize> = (0..grid.edges.len())
            .filter(|&edge| grid.edge_faces()[edge].len() == 1)
            .collect();

        assert_eq!(
            sorted(paths.find_paths(vec![grid.edge(0, 1)], NO_LIMIT, false)),
            boundary
        );
    }

    #[test]
    fn a_path_stops_at_a_turn_sharper_than_the_boundary_angle() {
        let grid = TestMesh::grid(2, 2);
        let paths = paths(&grid, &[], &[]);
        let bottom = sorted(vec![grid.edge(0, 1), grid.edge(1, 2)]);

        assert_eq!(
            sorted(paths.find_paths(vec![grid.edge(0, 1)], 45.0_f64.to_radians(), false)),
            bottom
        );
    }

    // A mark on any edge at a vertex stops the path there, not only a mark on the edge the path would
    // take. The path runs both ways from the base edge, so the edges between two marks are left out.
    #[test]
    fn a_path_stops_at_marked_edges_unless_marks_are_ignored() {
        let tube = TestMesh::tube(8, 3);
        let paths = paths(&tube, &[tube.edge(4, 12), tube.edge(6, 14)], &[]);
        let base = tube.edge(8, 9);
        let between = [tube.edge(12, 13), tube.edge(13, 14)];
        let stopped: Vec<usize> = ring(&tube, 8, 1)
            .into_iter()
            .filter(|edge| !between.contains(edge))
            .collect();

        assert_eq!(sorted(paths.find_paths(vec![base], NO_LIMIT, false)), stopped);
        assert_eq!(sorted(paths.find_paths(vec![base], NO_LIMIT, true)), ring(&tube, 8, 1));
    }

    #[test]
    fn a_path_stops_before_a_hidden_edge() {
        let tube = TestMesh::tube(8, 3);
        let paths = paths(&tube, &[], &[tube.edge(12, 13)]);
        let hidden_edge = tube.edge(12, 13);
        let visible: Vec<usize> = ring(&tube, 8, 1)
            .into_iter()
            .filter(|&edge| edge != hidden_edge)
            .collect();

        assert_eq!(
            sorted(paths.find_paths(vec![tube.edge(8, 9)], NO_LIMIT, false)),
            visible
        );
    }

    #[test]
    fn each_base_edge_adds_its_own_path() {
        let tube = TestMesh::tube(8, 3);
        let paths = paths(&tube, &[], &[]);
        let both: Vec<usize> = sorted(ring(&tube, 8, 1).into_iter().chain(ring(&tube, 8, 2)).collect());

        assert_eq!(
            sorted(paths.find_paths(vec![tube.edge(8, 9), tube.edge(16, 17)], NO_LIMIT, false)),
            both
        );
    }

    // Of the ways back round to the base edge, the shortest is kept. The base edge is not part of the result.
    #[test]
    fn isolating_a_loop_keeps_the_shortest_way_round() {
        let grid = TestMesh::grid(2, 1);
        let paths = paths(&grid, &[], &[]);
        let all: HashSet<usize> = (0..grid.edges.len()).collect();
        let shortest: HashSet<usize> = [grid.edge(0, 3), grid.edge(3, 4), grid.edge(1, 4)]
            .into_iter()
            .collect();

        assert_eq!(isolate_loop(all, grid.edge(0, 1), &paths.mesh), shortest);
    }

    #[test]
    fn path_quality_counts_loops_forks_and_dead_ends() {
        let tube = TestMesh::tube(8, 3);
        let paths = paths(&tube, &[], &[]);
        let base = tube.edge(8, 9);
        let full_ring: HashSet<usize> = ring(&tube, 8, 1).into_iter().collect();
        let mut forked = full_ring.clone();
        forked.insert(tube.edge(11, 19));
        let open: HashSet<usize> = [base, tube.edge(9, 10)].into_iter().collect();

        assert!(evaluate_path_quality(&paths.mesh, base, &full_ring).is_complete_loop);
        let fork = evaluate_path_quality(&paths.mesh, base, &forked);
        assert_eq!((fork.is_complete_loop, fork.fork_count), (false, 1));
        let ends = evaluate_path_quality(&paths.mesh, base, &open);
        assert_eq!((ends.dead_end_count, ends.length), (2, 2));
    }

    // A complete loop is better than any other path, then fewer forks, then fewer dead ends,
    // and only then length. If the two paths are equal, the first one counts as better.
    #[test]
    fn a_path_with_fewer_forks_is_better_whatever_its_length() {
        let quality = |is_complete_loop, fork_count, dead_end_count, length| PathQuality {
            is_complete_loop,
            fork_count,
            dead_end_count,
            length,
        };

        assert!(is_better_quality(&quality(true, 3, 3, 1), &quality(false, 0, 0, 9)));
        assert!(!is_better_quality(&quality(false, 0, 0, 9), &quality(true, 3, 3, 1)));
        assert!(!is_better_quality(&quality(false, 2, 0, 9), &quality(false, 1, 0, 3)));
        assert!(is_better_quality(&quality(false, 1, 0, 3), &quality(false, 2, 0, 9)));
        assert!(!is_better_quality(&quality(false, 1, 2, 9), &quality(false, 1, 1, 3)));
        assert!(is_better_quality(&quality(false, 1, 1, 3), &quality(false, 1, 1, 3)));
        assert!(!is_better_quality(&quality(false, 1, 1, 2), &quality(false, 1, 1, 3)));
    }
}
