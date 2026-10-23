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
use rayon::prelude::*;
use std::collections::{HashMap, HashSet};
use std::ops::Range;

// Outline turns with a smaller sine than this are treated as collinear, not as corners.
const COLLINEAR_SINE: f64 = 1e-5;
const MIN_LENGTH: f64 = 1e-10;
// Outlines whose direct and mirrored errors differ by less than this are treated as symmetric.
const SYMMETRY_EPSILON: f64 = 1e-5;

// The corners of an island's outer boundary, walked anticlockwise. Lengths are divided by the
// perimeter and turns by a full turn, so that both are on the same 0 to 1 scale as the tolerance.
struct Outline {
    lengths: Vec<f64>,
    turns: Vec<f64>,
    hole_count: usize,
    area: f64,
}

// The signatures are sorted, so they do not change with position, rotation or mirroring. Edge
// lengths and vertex distances are divided by the island's radius, and face areas by its area,
// so that they do not change with scale and are on the same 0 to 1 scale as the tolerance.
struct IslandShape {
    faces: Vec<usize>,
    uv_vertex_count: usize,
    uv_edge_count: usize,
    area: f64,
    edge_lengths: Vec<f64>,
    vertex_distances: Vec<f64>,
    face_areas: Vec<f64>,
    outline: Option<Outline>,
}

#[pyclass]
pub struct UvIslandShape {
    face_island: Vec<usize>,
    islands: Vec<IslandShape>,
}

#[pymethods]
impl UvIslandShape {
    #[new]
    pub fn new(loop_verts: Vec<usize>, loop_uvs: Vec<[f64; 2]>, face_loop_offsets: Vec<usize>) -> Self {
        let loop_count = loop_verts.len().min(loop_uvs.len());
        let face_count = face_loop_offsets.len().saturating_sub(1);

        let face_loops: Vec<Range<usize>> = (0..face_count)
            .map(|face| face_loop_offsets[face].min(loop_count)..face_loop_offsets[face + 1].min(loop_count))
            .collect();

        // Loops sharing a mesh vertex and exact UV coordinate form one UV vertex. Adding 0.0 folds -0.0 into 0.0.
        let mut uv_vertex_ids: HashMap<(usize, u64, u64), usize> = HashMap::new();
        let mut uv_vertex_positions: Vec<[f64; 2]> = Vec::new();
        let loop_uv_vertex: Vec<usize> = (0..loop_count)
            .map(|loop_index| {
                let uv = [loop_uvs[loop_index][0] + 0.0, loop_uvs[loop_index][1] + 0.0];
                let key = (loop_verts[loop_index], uv[0].to_bits(), uv[1].to_bits());
                *uv_vertex_ids.entry(key).or_insert_with(|| {
                    uv_vertex_positions.push(uv);
                    uv_vertex_positions.len() - 1
                })
            })
            .collect();

        // Islands are groups of faces connected through shared UV vertices.
        let mut parent: Vec<usize> = (0..face_count).collect();
        let mut vertex_first_face: Vec<Option<usize>> = vec![None; uv_vertex_positions.len()];
        for (face, loops) in face_loops.iter().enumerate() {
            for loop_index in loops.clone() {
                let vertex = loop_uv_vertex[loop_index];
                match vertex_first_face[vertex] {
                    Some(first_face) => union(&mut parent, first_face, face),
                    None => vertex_first_face[vertex] = Some(face),
                }
            }
        }

        let mut root_island = vec![usize::MAX; face_count];
        let mut face_island = vec![0; face_count];
        let mut island_faces: Vec<Vec<usize>> = Vec::new();
        for (face, island) in face_island.iter_mut().enumerate() {
            let root = find(&mut parent, face);
            if root_island[root] == usize::MAX {
                root_island[root] = island_faces.len();
                island_faces.push(Vec::new());
            }
            *island = root_island[root];
            island_faces[root_island[root]].push(face);
        }

        let islands: Vec<IslandShape> = island_faces
            .into_par_iter()
            .map(|faces| build_island(faces, &face_loops, &loop_uv_vertex, &uv_vertex_positions))
            .collect();

        Self { face_island, islands }
    }

    pub fn compute(
        &self,
        seed_faces: Vec<usize>,
        tolerance: f64,
        use_scale: bool,
        outline_only: bool,
        include_mirrored: bool,
    ) -> Vec<usize> {
        let seed_islands: HashSet<usize> = seed_faces
            .iter()
            .filter_map(|&face| self.face_island.get(face).copied())
            .collect();
        let seeds: Vec<&IslandShape> = seed_islands.iter().map(|&island| &self.islands[island]).collect();

        self.islands
            .par_iter()
            .enumerate()
            .filter(|(index, island)| {
                seed_islands.contains(index)
                    || seeds
                        .iter()
                        .any(|seed| seed.matches(island, tolerance, use_scale, outline_only, include_mirrored))
            })
            .flat_map_iter(|(_, island)| island.faces.iter().copied())
            .collect()
    }
}

impl IslandShape {
    fn matches(
        &self,
        other: &IslandShape,
        tolerance: f64,
        use_scale: bool,
        outline_only: bool,
        include_mirrored: bool,
    ) -> bool {
        if outline_only {
            return match (&self.outline, &other.outline) {
                (Some(outline), Some(other_outline)) => {
                    outline.matches(other_outline, tolerance, use_scale, include_mirrored)
                }
                _ => false,
            };
        }

        if self.faces.len() != other.faces.len()
            || self.uv_vertex_count != other.uv_vertex_count
            || self.uv_edge_count != other.uv_edge_count
        {
            return false;
        }
        if use_scale && !scales_match(self.area, other.area, tolerance) {
            return false;
        }

        let signatures_match = values_match(&self.face_areas, &other.face_areas, tolerance)
            && values_match(&self.edge_lengths, &other.edge_lengths, tolerance)
            && values_match(&self.vertex_distances, &other.vertex_distances, tolerance);
        if !signatures_match || include_mirrored {
            return signatures_match;
        }

        // The signatures cannot tell mirror images apart, so the outlines must also line up
        // without mirroring. Islands without an outline cannot be checked, so they are kept.
        match (&self.outline, &other.outline) {
            (Some(outline), Some(other_outline)) => outline.matches(other_outline, tolerance, false, false),
            _ => true,
        }
    }
}

impl Outline {
    // The outline's direction comes from its geometry, not from the faces' winding, so a direct match
    // can be stacked by moving and rotating it alone. At a high tolerance a mirror image can also fit
    // directly, so without mirroring, the direct fit must also be at least as close as the mirrored one.
    fn matches(&self, other: &Outline, tolerance: f64, use_scale: bool, include_mirrored: bool) -> bool {
        let count = self.lengths.len();
        if count != other.lengths.len() || self.hole_count != other.hole_count {
            return false;
        }
        if use_scale && !scales_match(self.area, other.area, tolerance) {
            return false;
        }

        // Walking a mirrored outline counter-clockwise visits the corners in reverse order with
        // the same turns, and each corner's outgoing edge becomes the edge that preceded it.
        let mirrored_lengths: Vec<f64> = (0..count)
            .map(|corner| other.lengths[(2 * count - 2 - corner) % count])
            .collect();
        let mirrored_turns: Vec<f64> = (0..count).map(|corner| other.turns[count - 1 - corner]).collect();

        let direct = best_error(&self.lengths, &self.turns, &other.lengths, &other.turns);
        let mirrored = best_error(&self.lengths, &self.turns, &mirrored_lengths, &mirrored_turns);
        if include_mirrored {
            return direct.min(mirrored) <= tolerance;
        }

        direct <= tolerance && direct <= mirrored + SYMMETRY_EPSILON
    }
}

fn build_island(
    faces: Vec<usize>,
    face_loops: &[Range<usize>],
    loop_uv_vertex: &[usize],
    positions: &[[f64; 2]],
) -> IslandShape {
    // UV edges keyed by their UV vertex pair, counting how many faces use each one.
    let mut edge_uses: HashMap<(usize, usize), usize> = HashMap::new();
    let mut vertices: HashSet<usize> = HashSet::new();
    let mut face_areas: Vec<f64> = Vec::with_capacity(faces.len());

    for &face in &faces {
        let loops = &face_loops[face];
        let mut doubled_area = 0.0;
        for loop_index in loops.clone() {
            let next = if loop_index + 1 == loops.end {
                loops.start
            } else {
                loop_index + 1
            };
            let (start, end) = (loop_uv_vertex[loop_index], loop_uv_vertex[next]);
            vertices.insert(start);
            *edge_uses.entry((start.min(end), start.max(end))).or_insert(0) += 1;
            doubled_area += cross(positions[start], positions[end]);
        }
        face_areas.push((doubled_area * 0.5).abs());
    }

    let area: f64 = face_areas.iter().sum();
    if area > 0.0 {
        for face_area in &mut face_areas {
            *face_area /= area;
        }
    }

    let vertex_count = vertices.len().max(1) as f64;
    let sum = vertices
        .iter()
        .fold([0.0, 0.0], |sum, &vertex| add(sum, positions[vertex]));
    let centroid = [sum[0] / vertex_count, sum[1] / vertex_count];

    let mut vertex_distances: Vec<f64> = vertices
        .iter()
        .map(|&vertex| length(subtract(positions[vertex], centroid)))
        .collect();
    let radius = vertex_distances.iter().copied().fold(0.0, f64::max);
    let scale = if radius > MIN_LENGTH { radius } else { 1.0 };
    for distance in &mut vertex_distances {
        *distance /= scale;
    }

    let mut edge_lengths: Vec<f64> = edge_uses
        .keys()
        .map(|&(start, end)| length(subtract(positions[end], positions[start])) / scale)
        .collect();

    sort(&mut face_areas);
    sort(&mut vertex_distances);
    sort(&mut edge_lengths);

    let boundary: Vec<(usize, usize)> = edge_uses
        .iter()
        .filter(|&(_, &uses)| uses == 1)
        .map(|(&edge, _)| edge)
        .collect();
    let outline = build_outline(&boundary, positions);

    IslandShape {
        faces,
        uv_vertex_count: vertices.len(),
        uv_edge_count: edge_uses.len(),
        area,
        edge_lengths,
        vertex_distances,
        face_areas,
        outline,
    }
}

// The boundary edges are chained into closed loops. The loop round the largest area is the
// outline, and the others are holes. Open chains, from broken or pinched boundaries, are left out.
fn build_outline(boundary: &[(usize, usize)], positions: &[[f64; 2]]) -> Option<Outline> {
    let mut vertex_edges: HashMap<usize, Vec<usize>> = HashMap::new();
    for (edge, &(start, end)) in boundary.iter().enumerate() {
        vertex_edges.entry(start).or_default().push(edge);
        vertex_edges.entry(end).or_default().push(edge);
    }

    let mut used = vec![false; boundary.len()];
    let mut loops: Vec<Vec<[f64; 2]>> = Vec::new();

    for first_edge in 0..boundary.len() {
        if used[first_edge] {
            continue;
        }
        used[first_edge] = true;

        let (start, mut current) = boundary[first_edge];
        let mut points = vec![positions[start]];
        while current != start {
            points.push(positions[current]);
            let Some(&next_edge) = vertex_edges[&current].iter().find(|&&edge| !used[edge]) else {
                break;
            };
            used[next_edge] = true;
            let (edge_start, edge_end) = boundary[next_edge];
            current = if edge_start == current { edge_end } else { edge_start };
        }

        if current == start && points.len() >= 3 {
            loops.push(points);
        }
    }

    let signed_areas: Vec<f64> = loops.iter().map(|points| signed_area(points)).collect();
    let outer = (0..loops.len()).max_by(|&a, &b| signed_areas[a].abs().total_cmp(&signed_areas[b].abs()))?;
    let area = signed_areas[outer];
    let mut points = loops.swap_remove(outer);
    if area < 0.0 {
        points.reverse();
    }

    let corners = find_corners(&points);
    let count = corners.len();
    if count < 3 {
        return None;
    }

    let edge_lengths: Vec<f64> = (0..count)
        .map(|corner| length(subtract(corners[(corner + 1) % count], corners[corner])))
        .collect();
    let perimeter: f64 = edge_lengths.iter().sum();
    let lengths = edge_lengths.iter().map(|edge_length| edge_length / perimeter).collect();
    let turns = (0..count)
        .map(|corner| {
            let incoming = subtract(corners[corner], corners[(corner + count - 1) % count]);
            let outgoing = subtract(corners[(corner + 1) % count], corners[corner]);
            cross(incoming, outgoing).atan2(dot(incoming, outgoing)) / std::f64::consts::TAU
        })
        .collect();

    Some(Outline {
        lengths,
        turns,
        hole_count: loops.len(),
        area: area.abs(),
    })
}

// Drops points where the outline runs straight on, so differently subdivided sides reduce to the same corners.
fn find_corners(points: &[[f64; 2]]) -> Vec<[f64; 2]> {
    let count = points.len();
    let is_corner = |previous: [f64; 2], point: [f64; 2], next: [f64; 2]| -> bool {
        let incoming = subtract(point, previous);
        let outgoing = subtract(next, point);
        let incoming_length = length(incoming);
        let outgoing_length = length(outgoing);
        if incoming_length < MIN_LENGTH || outgoing_length < MIN_LENGTH {
            return false;
        }

        (cross(incoming, outgoing) / (incoming_length * outgoing_length)).abs() > COLLINEAR_SINE
            || dot(incoming, outgoing) < 0.0
    };

    let Some(first) = (0..count).find(|&corner| {
        is_corner(
            points[(corner + count - 1) % count],
            points[corner],
            points[(corner + 1) % count],
        )
    }) else {
        return vec![];
    };

    let mut corners = vec![points[first]];
    for step in 1..count {
        let index = (first + step) % count;
        let previous = corners[corners.len() - 1];
        if is_corner(previous, points[index], points[(index + 1) % count]) {
            corners.push(points[index]);
        }
    }

    corners
}

// The largest difference in length or turn at the best alignment. Any
// corner can be the first, so every shift round the outline is tried.
fn best_error(lengths: &[f64], turns: &[f64], other_lengths: &[f64], other_turns: &[f64]) -> f64 {
    let count = lengths.len();

    (0..count)
        .map(|shift| {
            (0..count)
                .map(|corner| {
                    let shifted_corner = (corner + shift) % count;
                    (lengths[corner] - other_lengths[shifted_corner])
                        .abs()
                        .max((turns[corner] - other_turns[shifted_corner]).abs())
                })
                .fold(0.0, f64::max)
        })
        .fold(f64::INFINITY, f64::min)
}

fn values_match(values: &[f64], other_values: &[f64], tolerance: f64) -> bool {
    values.len() == other_values.len() && values.iter().zip(other_values).all(|(a, b)| (a - b).abs() <= tolerance)
}

// Sizes are compared as the square roots of the areas, relative to the larger one.
fn scales_match(area: f64, other_area: f64, tolerance: f64) -> bool {
    let size = area.sqrt();
    let other_size = other_area.sqrt();
    let largest = size.max(other_size);

    largest <= 0.0 || (size - other_size).abs() / largest <= tolerance
}

fn signed_area(points: &[[f64; 2]]) -> f64 {
    let count = points.len();

    (0..count)
        .map(|index| cross(points[index], points[(index + 1) % count]))
        .sum::<f64>()
        * 0.5
}

fn find(parent: &mut [usize], mut index: usize) -> usize {
    while parent[index] != index {
        parent[index] = parent[parent[index]];
        index = parent[index];
    }

    index
}

fn union(parent: &mut [usize], a: usize, b: usize) {
    let root_a = find(parent, a);
    let root_b = find(parent, b);
    if root_a != root_b {
        parent[root_b] = root_a;
    }
}

fn sort(values: &mut [f64]) {
    values.sort_by(|a, b| a.total_cmp(b));
}

fn add(a: [f64; 2], b: [f64; 2]) -> [f64; 2] {
    [a[0] + b[0], a[1] + b[1]]
}

fn subtract(a: [f64; 2], b: [f64; 2]) -> [f64; 2] {
    [a[0] - b[0], a[1] - b[1]]
}

fn dot(a: [f64; 2], b: [f64; 2]) -> f64 {
    a[0] * b[0] + a[1] * b[1]
}

fn cross(a: [f64; 2], b: [f64; 2]) -> f64 {
    a[0] * b[1] - a[1] * b[0]
}

fn length(a: [f64; 2]) -> f64 {
    dot(a, a).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::sorted;

    const TOLERANCE: f64 = 1e-6;

    type Face = Vec<[f64; 2]>;

    // A UV point used by more than one face of an island is the same mesh vertex in each of them.
    fn shapes(islands: &[Vec<Face>]) -> UvIslandShape {
        let mut vertex_ids: HashMap<(usize, u64, u64), usize> = HashMap::new();
        let mut loop_verts = Vec::new();
        let mut loop_uvs = Vec::new();
        let mut face_loop_offsets = vec![0];

        for (island, faces) in islands.iter().enumerate() {
            for face in faces {
                for &uv in face {
                    let next_id = vertex_ids.len();
                    loop_verts.push(
                        *vertex_ids
                            .entry((island, uv[0].to_bits(), uv[1].to_bits()))
                            .or_insert(next_id),
                    );
                    loop_uvs.push(uv);
                }
                face_loop_offsets.push(loop_verts.len());
            }
        }

        UvIslandShape::new(loop_verts, loop_uvs, face_loop_offsets)
    }

    // Each square is one unit wide, with its lower left corner at the given cell, and is wound counter-clockwise.
    fn squares(cells: &[[f64; 2]]) -> Vec<Face> {
        cells
            .iter()
            .map(|&[x, y]| vec![[x, y], [x + 1.0, y], [x + 1.0, y + 1.0], [x, y + 1.0]])
            .collect()
    }

    fn transformed(faces: &[Face], transform: impl Fn([f64; 2]) -> [f64; 2]) -> Vec<Face> {
        faces
            .iter()
            .map(|face| face.iter().map(|&uv| transform(uv)).collect())
            .collect()
    }

    fn l_tetromino() -> Vec<Face> {
        squares(&[[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [0.0, 1.0]])
    }

    // The faces of island `n` in `shapes` are `n * per_island` onwards when every island has `per_island` faces.
    fn island_faces(islands: &[usize], per_island: usize) -> Vec<usize> {
        islands
            .iter()
            .flat_map(|&island| island * per_island..(island + 1) * per_island)
            .collect()
    }

    #[test]
    fn faces_that_share_uv_vertices_form_one_island() {
        // Faces 0 and 1 share mesh vertices 1 and 2, but face 1 has its own UVs for them, as across a seam.
        let loop_verts = vec![0, 1, 2, 3, 1, 4, 5, 2, 3, 2, 6, 7];
        let loop_uvs = vec![
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 1.0],
            [0.0, 1.0],
            [5.0, 0.0],
            [6.0, 0.0],
            [6.0, 1.0],
            [5.0, 1.0],
            [0.0, 1.0],
            [1.0, 1.0],
            [1.0, 2.0],
            [0.0, 2.0],
        ];
        let shapes = UvIslandShape::new(loop_verts, loop_uvs, vec![0, 4, 8, 12]);

        assert_eq!(sorted(shapes.compute(vec![0], 0.0, false, false, false)), vec![0, 2]);
        assert_eq!(shapes.compute(vec![1], 0.0, false, false, false), vec![1]);
    }

    #[test]
    fn a_moved_and_rotated_copy_matches() {
        let shape = l_tetromino();
        let moved = transformed(&shape, |[u, v]| [u + 5.0, v + 3.0]);
        let rotated = transformed(&shape, |[u, v]| [-v + 10.0, u]);
        let shapes = shapes(&[shape, moved, rotated]);

        assert_eq!(
            sorted(shapes.compute(vec![0], TOLERANCE, true, false, false)),
            island_faces(&[0, 1, 2], 4)
        );
        assert_eq!(
            sorted(shapes.compute(vec![0], TOLERANCE, true, true, false)),
            island_faces(&[0, 1, 2], 4)
        );
    }

    #[test]
    fn a_scaled_copy_matches_only_if_scale_is_ignored() {
        let shape = l_tetromino();
        let scaled = transformed(&shape, |[u, v]| [u * 2.0 + 5.0, v * 2.0]);
        let shapes = shapes(&[shape, scaled]);

        assert_eq!(
            sorted(shapes.compute(vec![0], TOLERANCE, false, false, false)),
            island_faces(&[0, 1], 4)
        );
        assert_eq!(
            shapes.compute(vec![0], TOLERANCE, true, false, false),
            island_faces(&[0], 4)
        );
        assert_eq!(
            sorted(shapes.compute(vec![0], TOLERANCE, false, true, false)),
            island_faces(&[0, 1], 4)
        );
        assert_eq!(
            shapes.compute(vec![0], TOLERANCE, true, true, false),
            island_faces(&[0], 4)
        );
    }

    // The sorted signatures are the same for a mirror image, so only the outline can tell a mirror image apart.
    #[test]
    fn a_mirrored_copy_matches_only_if_mirroring_is_included() {
        let shape = l_tetromino();
        let mirrored = transformed(&shape, |[u, v]| [10.0 - u, v]);
        let shapes = shapes(&[shape, mirrored]);

        for outline_only in [false, true] {
            assert_eq!(
                shapes.compute(vec![0], TOLERANCE, true, outline_only, false),
                island_faces(&[0], 4)
            );
            assert_eq!(
                sorted(shapes.compute(vec![0], TOLERANCE, true, outline_only, true)),
                island_faces(&[0, 1], 4)
            );
        }
    }

    #[test]
    fn a_symmetric_shape_matches_its_mirror_image_without_mirroring() {
        let shape = squares(&[[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]);
        let mirrored = transformed(&shape, |[u, v]| [10.0 - u, v]);
        let shapes = shapes(&[shape, mirrored]);

        assert_eq!(
            sorted(shapes.compute(vec![0], TOLERANCE, true, false, false)),
            vec![0, 1, 2, 3, 4, 5]
        );
    }

    // Points where the outline runs straight on are not corners, so the
    // outline of a square is the same however its sides are divided.
    #[test]
    fn islands_divided_differently_match_by_their_outline_only() {
        let whole = transformed(&squares(&[[0.0, 0.0]]), |[u, v]| [u * 2.0, v * 2.0]);
        let quarters = squares(&[[5.0, 0.0], [6.0, 0.0], [5.0, 1.0], [6.0, 1.0]]);
        let shapes = shapes(&[whole, quarters]);

        assert_eq!(shapes.compute(vec![0], TOLERANCE, true, false, false), vec![0]);
        assert_eq!(
            shapes.compute(vec![0], TOLERANCE, true, true, false),
            vec![0, 1, 2, 3, 4]
        );
    }

    #[test]
    fn an_island_with_a_hole_does_not_match_one_without() {
        let ring_cells = [
            [0.0, 0.0],
            [1.0, 0.0],
            [2.0, 0.0],
            [0.0, 1.0],
            [2.0, 1.0],
            [0.0, 2.0],
            [1.0, 2.0],
            [2.0, 2.0],
        ];
        let ring = squares(&ring_cells);
        let solid = transformed(&squares(&[[0.0, 0.0]]), |[u, v]| [u * 3.0 + 5.0, v * 3.0]);
        let shapes = shapes(&[ring, solid]);

        assert_eq!(
            shapes.compute(vec![0], TOLERANCE, true, true, false),
            island_faces(&[0], 8)
        );
    }

    // Outline lengths are fractions of the perimeter. A 1.1 by 1 rectangle has sides of
    // 0.262 and 0.238 of its perimeter, against 0.25 for a square, so they differ by 0.012.
    #[test]
    fn outlines_match_within_the_tolerance() {
        let square = squares(&[[0.0, 0.0]]);
        let rectangle = transformed(&square, |[u, v]| [u * 1.1 + 5.0, v]);
        let shapes = shapes(&[square, rectangle]);

        assert_eq!(shapes.compute(vec![0], 0.01, false, true, false), vec![0]);
        assert_eq!(shapes.compute(vec![0], 0.02, false, true, false), vec![0, 1]);
    }

    #[test]
    fn corners_are_where_the_outline_turns() {
        let points = [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [2.0, 1.0], [0.0, 1.0]];

        assert_eq!(
            find_corners(&points),
            vec![[0.0, 0.0], [2.0, 0.0], [2.0, 1.0], [0.0, 1.0]]
        );
    }

    // A closed outline that runs along one line doubles back at each end, so it has only two corners.
    #[test]
    fn an_island_with_no_area_has_no_outline() {
        let flat = [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]];

        assert_eq!(find_corners(&flat), vec![[0.0, 0.0], [2.0, 0.0]]);
        assert!(build_outline(&[(0, 1), (1, 2), (2, 0)], &flat).is_none());
    }

    #[test]
    fn scales_are_compared_by_their_linear_size() {
        assert!(scales_match(4.0, 1.0, 0.5));
        assert!(!scales_match(4.0, 1.0, 0.49));
        assert!(scales_match(0.0, 0.0, 0.0));
    }
}
