// ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
// ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
// ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
// ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
// ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
// ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
// Select Pro: Every selection tool in one menu, with smart predictions
// Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
// ~~~

use crate::vector::{
    vector_add, vector_angle, vector_cross, vector_dot, vector_length, vector_normalize, vector_scale, vector_subtract,
};

// Values closer than this are equal.
const EPSILON: f64 = 1e-9;

pub struct TestMesh {
    pub positions: Vec<[f64; 3]>,
    pub faces: Vec<Vec<usize>>,
    pub edges: Vec<[usize; 2]>,
}

impl TestMesh {
    // The edges are numbered in the order the faces first use them.
    pub fn new(positions: Vec<[f64; 3]>, faces: Vec<Vec<usize>>) -> Self {
        let mut edges: Vec<[usize; 2]> = Vec::new();

        for face in &faces {
            for (corner, &vert) in face.iter().enumerate() {
                let next = face[(corner + 1) % face.len()];

                if !edges.iter().any(|&edge| same_edge(edge, [vert, next])) {
                    edges.push([vert, next]);
                }
            }
        }

        Self {
            positions,
            faces,
            edges,
        }
    }

    // The grid is flat on the XY plane, with unit quads. Vertex `row * (columns + 1) + column` is at
    // `(column, row, 0)`, and face `row * columns + column` is the quad that starts at that vertex.
    pub fn grid(columns: usize, rows: usize) -> Self {
        let width = columns + 1;
        let positions = (0..=rows)
            .flat_map(|row| (0..=columns).map(move |column| [column as f64, row as f64, 0.0]))
            .collect();
        let faces = (0..rows)
            .flat_map(|row| {
                (0..columns).map(move |column| {
                    let start = row * width + column;
                    vec![start, start + 1, start + width + 1, start + width]
                })
            })
            .collect();

        Self::new(positions, faces)
    }

    // The quads are one unit tall and have the given widths. Vertex `column` is
    // on the bottom edge, and vertex `widths.len() + 1 + column` is above it.
    pub fn strip(widths: &[f64]) -> Self {
        let width = widths.len() + 1;
        let xs: Vec<f64> = std::iter::once(0.0)
            .chain(widths.iter().scan(0.0, |x, &step| {
                *x += step;
                Some(*x)
            }))
            .collect();
        let positions = [0.0, 1.0]
            .iter()
            .flat_map(|&y| xs.iter().map(move |&x| [x, y, 0.0]))
            .collect();
        let faces = (0..widths.len())
            .map(|column| vec![column, column + 1, width + column + 1, width + column])
            .collect();

        Self::new(positions, faces)
    }

    // The faces point outwards, in the order bottom, top, front, right, back, left.
    pub fn cuboid(min: [f64; 3], max: [f64; 3]) -> Self {
        let positions = (0..8)
            .map(|corner| {
                [
                    if corner & 1 == 0 { min[0] } else { max[0] },
                    if corner & 2 == 0 { min[1] } else { max[1] },
                    if corner & 4 == 0 { min[2] } else { max[2] },
                ]
            })
            .collect();
        let faces = vec![
            vec![0, 2, 3, 1],
            vec![4, 5, 7, 6],
            vec![0, 1, 5, 4],
            vec![1, 3, 7, 5],
            vec![3, 2, 6, 7],
            vec![2, 0, 4, 6],
        ];

        Self::new(positions, faces)
    }

    pub fn cube() -> Self {
        Self::cuboid([-1.0, -1.0, -1.0], [1.0, 1.0, 1.0])
    }

    // The tube is around the Z axis, with open ends and its faces pointing outwards. It has `sides`
    // quads around and `rows` quads up, and vertex `row * sides + side` is on the ring at height `row`.
    pub fn tube(sides: usize, rows: usize) -> Self {
        let positions = (0..=rows)
            .flat_map(|row| {
                (0..sides).map(move |side| {
                    let angle = std::f64::consts::TAU * side as f64 / sides as f64;

                    [angle.cos(), angle.sin(), row as f64]
                })
            })
            .collect();
        let faces = (0..rows)
            .flat_map(|row| {
                (0..sides).map(move |side| {
                    let next = (side + 1) % sides;

                    vec![
                        row * sides + side,
                        row * sides + next,
                        (row + 1) * sides + next,
                        (row + 1) * sides + side,
                    ]
                })
            })
            .collect();

        Self::new(positions, faces)
    }

    pub fn scaled(mut self, factor: f64) -> Self {
        for position in &mut self.positions {
            *position = vector_scale(*position, factor);
        }

        self
    }

    pub fn flipped(mut self) -> Self {
        for face in &mut self.faces {
            face.reverse();
        }

        Self::new(self.positions, self.faces)
    }

    pub fn translated(mut self, offset: [f64; 3]) -> Self {
        for position in &mut self.positions {
            *position = vector_add(*position, offset);
        }

        self
    }

    // The other mesh's elements are numbered after this mesh's own.
    pub fn joined(self, other: TestMesh) -> Self {
        let offset = self.positions.len();
        let mut positions = self.positions;
        let mut faces = self.faces;

        positions.extend(other.positions);
        faces.extend(
            other
                .faces
                .into_iter()
                .map(|face| face.into_iter().map(|vert| vert + offset).collect()),
        );

        Self::new(positions, faces)
    }

    pub fn edge(&self, first: usize, second: usize) -> usize {
        self.edges
            .iter()
            .position(|&edge| same_edge(edge, [first, second]))
            .unwrap_or_else(|| panic!("no edge joins vertices {first} and {second}"))
    }

    pub fn edge_faces(&self) -> Vec<Vec<usize>> {
        let mut edge_faces = vec![Vec::new(); self.edges.len()];

        for (face, edges) in self.face_edges().into_iter().enumerate() {
            for edge in edges {
                edge_faces[edge].push(face);
            }
        }

        edge_faces
    }

    pub fn face_edges(&self) -> Vec<Vec<usize>> {
        self.faces
            .iter()
            .map(|face| {
                (0..face.len())
                    .map(|corner| self.edge(face[corner], face[(corner + 1) % face.len()]))
                    .collect()
            })
            .collect()
    }

    pub fn vert_edges(&self) -> Vec<Vec<usize>> {
        let mut vert_edges = vec![Vec::new(); self.positions.len()];

        for (edge, &[first, second]) in self.edges.iter().enumerate() {
            vert_edges[first].push(edge);
            vert_edges[second].push(edge);
        }

        vert_edges
    }

    pub fn vert_faces(&self) -> Vec<Vec<usize>> {
        let mut vert_faces = vec![Vec::new(); self.positions.len()];

        for (face, verts) in self.faces.iter().enumerate() {
            for &vert in verts {
                vert_faces[vert].push(face);
            }
        }

        vert_faces
    }

    pub fn vert_neighbors(&self) -> Vec<Vec<usize>> {
        let mut neighbors = vec![Vec::new(); self.positions.len()];

        for &[first, second] in &self.edges {
            neighbors[first].push(second);
            neighbors[second].push(first);
        }

        neighbors
    }

    // Newell's method also gives a normal for a face that is not
    // flat. The length of the normal here is the face's area.
    fn area_normal(&self, face: usize) -> [f64; 3] {
        let verts = &self.faces[face];

        (0..verts.len()).fold([0.0; 3], |sum, corner| {
            let current = self.positions[verts[corner]];
            let next = self.positions[verts[(corner + 1) % verts.len()]];

            vector_add(sum, vector_scale(vector_cross(current, next), 0.5))
        })
    }

    pub fn face_normals(&self) -> Vec<[f64; 3]> {
        (0..self.faces.len())
            .map(|face| vector_normalize(self.area_normal(face)).unwrap_or([0.0; 3]))
            .collect()
    }

    pub fn face_areas(&self) -> Vec<f64> {
        (0..self.faces.len())
            .map(|face| vector_length(self.area_normal(face)))
            .collect()
    }

    pub fn face_perimeters(&self) -> Vec<f64> {
        self.faces
            .iter()
            .map(|verts| {
                (0..verts.len())
                    .map(|corner| self.distance(verts[corner], verts[(corner + 1) % verts.len()]))
                    .sum()
            })
            .collect()
    }

    pub fn face_average_corner_angles(&self) -> Vec<f64> {
        self.faces
            .iter()
            .map(|verts| {
                let count = verts.len();
                let total: f64 = (0..count)
                    .map(|corner| {
                        let at = self.positions[verts[corner]];
                        let previous = self.positions[verts[(corner + count - 1) % count]];
                        let next = self.positions[verts[(corner + 1) % count]];

                        vector_angle(
                            vector_normalize(vector_subtract(previous, at)).unwrap_or([0.0; 3]),
                            vector_normalize(vector_subtract(next, at)).unwrap_or([0.0; 3]),
                        )
                    })
                    .sum();

                total / count as f64
            })
            .collect()
    }

    pub fn vert_normals(&self) -> Vec<[f64; 3]> {
        let face_normals = self.face_normals();

        self.vert_faces()
            .into_iter()
            .map(|faces| {
                let sum = faces
                    .iter()
                    .fold([0.0; 3], |sum, &face| vector_add(sum, face_normals[face]));

                vector_normalize(sum).unwrap_or([0.0; 3])
            })
            .collect()
    }

    // This matches `BMEdge.calc_face_angle_signed(0.0)`: the angle between the normals of an edge's two faces,
    // negative where the edge is concave, and `0.0` for an edge without exactly two faces. As in Blender, the
    // edge is convex if the cross product of the normals points along the edge in the winding of its first face.
    pub fn edge_angles(&self) -> Vec<f64> {
        let face_normals = self.face_normals();

        self.edge_faces()
            .into_iter()
            .zip(&self.edges)
            .map(|(faces, &edge)| {
                let [first, second] = faces[..] else {
                    return 0.0;
                };
                let angle = vector_angle(face_normals[first], face_normals[second]);
                let direction = self.winding_direction(edge, first);
                let cross = vector_cross(face_normals[first], face_normals[second]);

                if vector_dot(cross, direction) > 0.0 {
                    angle
                } else {
                    -angle
                }
            })
            .collect()
    }

    fn winding_direction(&self, edge: [usize; 2], face: usize) -> [f64; 3] {
        let verts = &self.faces[face];
        let start = (0..verts.len())
            .find(|&corner| same_edge(edge, [verts[corner], verts[(corner + 1) % verts.len()]]))
            .unwrap_or_else(|| panic!("face {face} does not use edge {edge:?}"));

        vector_subtract(
            self.positions[verts[(start + 1) % verts.len()]],
            self.positions[verts[start]],
        )
    }

    fn distance(&self, first: usize, second: usize) -> f64 {
        vector_length(vector_subtract(self.positions[first], self.positions[second]))
    }
}

pub fn none_hidden(count: usize) -> Vec<bool> {
    vec![false; count]
}

pub fn hidden(count: usize, indices: &[usize]) -> Vec<bool> {
    (0..count).map(|index| indices.contains(&index)).collect()
}

pub fn sorted(mut indices: Vec<usize>) -> Vec<usize> {
    indices.sort_unstable();
    indices
}

fn same_edge(edge: [usize; 2], other: [usize; 2]) -> bool {
    edge == other || edge == [other[1], other[0]]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_grid_numbers_its_vertices_and_faces_by_row() {
        let grid = TestMesh::grid(3, 2);

        assert_eq!(grid.positions.len(), 12);
        assert_eq!(grid.positions[6], [2.0, 1.0, 0.0]);
        assert_eq!(grid.faces[4], vec![5, 6, 10, 9]);
        assert_eq!(grid.edges.len(), 17);
    }

    #[test]
    fn a_cube_has_outward_normals_and_convex_edges() {
        let cube = TestMesh::cube();
        let normals = cube.face_normals();

        assert_eq!(normals[0], [0.0, 0.0, -1.0]);
        assert_eq!(normals[1], [0.0, 0.0, 1.0]);
        assert_eq!(cube.edges.len(), 12);
        assert!(cube.edge_faces().iter().all(|faces| faces.len() == 2));
        assert!(
            cube.edge_angles()
                .iter()
                .all(|angle| (angle - std::f64::consts::FRAC_PI_2).abs() < EPSILON)
        );
    }

    #[test]
    fn a_fold_upwards_is_concave_and_a_fold_downwards_is_convex() {
        let positions = vec![
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 1.0, 0.0],
            [0.0, 1.0, 0.0],
            [2.0, 0.0, 1.0],
            [2.0, 1.0, 1.0],
            [2.0, 0.0, -1.0],
            [2.0, 1.0, -1.0],
        ];
        let up = TestMesh::new(positions.clone(), vec![vec![0, 1, 2, 3], vec![1, 4, 5, 2]]);
        let down = TestMesh::new(positions, vec![vec![0, 1, 2, 3], vec![1, 6, 7, 2]]);
        let fold = std::f64::consts::FRAC_PI_4;

        assert!((up.edge_angles()[up.edge(1, 2)] + fold).abs() < EPSILON);
        assert!((down.edge_angles()[down.edge(1, 2)] - fold).abs() < EPSILON);
        assert_eq!(up.edge_angles()[up.edge(0, 1)], 0.0);
    }

    #[test]
    fn faces_measure_their_area_perimeter_and_corners() {
        let grid = TestMesh::grid(1, 1).joined(TestMesh::new(
            vec![[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 2.0, 0.0]],
            vec![vec![0, 1, 2]],
        ));

        assert_eq!(grid.face_areas(), vec![1.0, 2.0]);
        assert!((grid.face_perimeters()[1] - (4.0 + 8.0_f64.sqrt())).abs() < EPSILON);
        assert!((grid.face_average_corner_angles()[0] - std::f64::consts::FRAC_PI_2).abs() < EPSILON);
        assert!((grid.face_average_corner_angles()[1] - std::f64::consts::PI / 3.0).abs() < EPSILON);
    }
}
