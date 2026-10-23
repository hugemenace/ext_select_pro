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

#[pyclass]
pub struct MeshTopology {
    vert_edges: Vec<Vec<usize>>,
    vert_faces: Vec<Vec<usize>>,
    edge_verts: Vec<[usize; 2]>,
    face_edges: Vec<Vec<usize>>,
    edge_faces: Vec<Vec<usize>>,
    face_verts: Vec<Vec<usize>>,
    vert_hidden: Vec<bool>,
    edge_hidden: Vec<bool>,
    face_hidden: Vec<bool>,
}

impl MeshTopology {
    fn grow_verts(&self, selected: &mut [bool], frontier: &mut Vec<usize>, steps: usize, face_step: bool) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut next_frontier = Vec::new();

            for &vert in frontier.iter() {
                if face_step {
                    for &face in &self.vert_faces[vert] {
                        if self.face_hidden[face] {
                            continue;
                        }
                        for &face_vert in &self.face_verts[face] {
                            if !selected[face_vert] && !self.vert_hidden[face_vert] {
                                selected[face_vert] = true;
                                next_frontier.push(face_vert);
                            }
                        }
                    }
                } else {
                    for &edge in &self.vert_edges[vert] {
                        let [vert0, vert1] = self.edge_verts[edge];
                        let other = if vert0 == vert { vert1 } else { vert0 };
                        if !selected[other] && !self.vert_hidden[other] {
                            selected[other] = true;
                            next_frontier.push(other);
                        }
                    }
                }
            }

            if next_frontier.is_empty() {
                break;
            }

            *frontier = next_frontier;
            effective += 1;
        }

        effective
    }

    fn shrink_verts(
        &self,
        selected: &mut [bool],
        selected_list: &mut Vec<usize>,
        steps: usize,
        face_step: bool,
        avoid_empty: bool,
        visual_mode: u8,
    ) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut to_remove: Vec<usize> = Vec::new();

            for &vert in selected_list.iter() {
                let unselected_neighbors: Vec<usize> = self.vert_edges[vert]
                    .iter()
                    .map(|&edge| {
                        let [vert0, vert1] = self.edge_verts[edge];
                        if vert0 == vert { vert1 } else { vert0 }
                    })
                    .filter(|&other| !selected[other] && !self.vert_hidden[other])
                    .collect();

                if unselected_neighbors.is_empty() {
                    continue;
                }

                if !face_step {
                    to_remove.push(vert);
                } else {
                    for neighbor in unselected_neighbors {
                        for &face in &self.vert_faces[neighbor] {
                            if self.face_hidden[face] {
                                continue;
                            }
                            for &face_vert in &self.face_verts[face] {
                                if selected[face_vert] {
                                    to_remove.push(face_vert);
                                }
                            }
                        }
                    }
                }
            }

            if face_step {
                to_remove.sort_unstable();
                to_remove.dedup();
            }

            if to_remove.is_empty() {
                break;
            }

            for &vert in &to_remove {
                selected[vert] = false;
            }

            if avoid_empty {
                let is_empty = match visual_mode {
                    Self::EDGES => !self
                        .edge_verts
                        .iter()
                        .any(|&[vert0, vert1]| selected[vert0] && selected[vert1]),
                    Self::FACES => !self
                        .face_verts
                        .iter()
                        .any(|verts| verts.iter().all(|&vert| selected[vert])),
                    _ => selected_list.iter().all(|&vert| !selected[vert]),
                };

                if is_empty {
                    for &vert in &to_remove {
                        selected[vert] = true;
                    }
                    break;
                }
            }

            selected_list.retain(|&vert| selected[vert]);
            effective += 1;
        }

        effective
    }

    fn share_visible_face(&self, first_edge: usize, second_edge: usize) -> bool {
        if self.edge_faces[first_edge].is_empty() && self.edge_faces[second_edge].is_empty() {
            return true;
        }
        self.edge_faces[first_edge]
            .iter()
            .any(|&face| !self.face_hidden[face] && self.edge_faces[second_edge].contains(&face))
    }

    fn grow_edges(&self, selected: &mut [bool], frontier: &mut Vec<usize>, steps: usize) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut next_frontier = Vec::new();

            for &edge in frontier.iter() {
                for &vert in &self.edge_verts[edge] {
                    for &linked_edge in &self.vert_edges[vert] {
                        if !selected[linked_edge]
                            && !self.edge_hidden[linked_edge]
                            && self.share_visible_face(edge, linked_edge)
                        {
                            selected[linked_edge] = true;
                            next_frontier.push(linked_edge);
                        }
                    }
                }
            }

            if next_frontier.is_empty() {
                break;
            }

            *frontier = next_frontier;
            effective += 1;
        }

        effective
    }

    fn shrink_edges(
        &self,
        selected: &mut [bool],
        selected_list: &mut Vec<usize>,
        steps: usize,
        avoid_empty: bool,
    ) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut to_remove: Vec<usize> = Vec::new();

            'edge: for &edge in selected_list.iter() {
                for &vert in &self.edge_verts[edge] {
                    for &linked_edge in &self.vert_edges[vert] {
                        if !selected[linked_edge]
                            && !self.edge_hidden[linked_edge]
                            && self.share_visible_face(edge, linked_edge)
                        {
                            to_remove.push(edge);
                            continue 'edge;
                        }
                    }
                }
            }

            if to_remove.is_empty() {
                break;
            }

            for &edge in &to_remove {
                selected[edge] = false;
            }

            if avoid_empty && selected_list.iter().all(|&edge| !selected[edge]) {
                for &edge in &to_remove {
                    selected[edge] = true;
                }
                break;
            }

            selected_list.retain(|&edge| selected[edge]);
            effective += 1;
        }

        effective
    }

    fn grow_faces(&self, selected: &mut [bool], frontier: &mut Vec<usize>, steps: usize) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut next_frontier = Vec::new();

            for &face in frontier.iter() {
                for &edge in &self.face_edges[face] {
                    for &linked_face in &self.edge_faces[edge] {
                        if !selected[linked_face] && !self.face_hidden[linked_face] {
                            selected[linked_face] = true;
                            next_frontier.push(linked_face);
                        }
                    }
                }
            }

            if next_frontier.is_empty() {
                break;
            }

            *frontier = next_frontier;
            effective += 1;
        }

        effective
    }

    fn shrink_faces(
        &self,
        selected: &mut [bool],
        selected_list: &mut Vec<usize>,
        steps: usize,
        avoid_empty: bool,
    ) -> usize {
        let mut effective = 0;

        for _ in 0..steps {
            let mut to_remove: Vec<usize> = Vec::new();

            'face: for &face in selected_list.iter() {
                for &edge in &self.face_edges[face] {
                    for &linked_face in &self.edge_faces[edge] {
                        if !selected[linked_face] && !self.face_hidden[linked_face] {
                            to_remove.push(face);
                            continue 'face;
                        }
                    }
                }
            }

            if to_remove.is_empty() {
                break;
            }

            for &face in &to_remove {
                selected[face] = false;
            }

            if avoid_empty && selected_list.iter().all(|&face| !selected[face]) {
                for &face in &to_remove {
                    selected[face] = true;
                }
                break;
            }

            selected_list.retain(|&face| selected[face]);
            effective += 1;
        }

        effective
    }
}

#[pymethods]
impl MeshTopology {
    // The select modes that `compute` steps through, and judges an empty selection by.
    #[classattr]
    pub const VERTICES: u8 = 0;
    #[classattr]
    pub const EDGES: u8 = 1;
    #[classattr]
    pub const FACES: u8 = 2;

    #[new]
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        vert_edges: Vec<Vec<usize>>,
        vert_faces: Vec<Vec<usize>>,
        edge_verts: Vec<[usize; 2]>,
        face_edges: Vec<Vec<usize>>,
        edge_faces: Vec<Vec<usize>>,
        face_verts: Vec<Vec<usize>>,
        vert_hidden: Vec<bool>,
        edge_hidden: Vec<bool>,
        face_hidden: Vec<bool>,
    ) -> Self {
        Self {
            vert_edges,
            vert_faces,
            edge_verts,
            face_edges,
            edge_faces,
            face_verts,
            vert_hidden,
            edge_hidden,
            face_hidden,
        }
    }

    // `frontier_indices` is the outer ring to grow from, or empty to grow from the whole selection. The result
    // is the new selection, its frontier, and the number of steps taken, which is negative for shrinking.
    #[allow(clippy::too_many_arguments)]
    pub fn compute(
        &self,
        selected_indices: Vec<usize>,
        frontier_indices: Vec<usize>,
        steps: usize,
        growing: bool,
        face_step: bool,
        avoid_empty_selection: bool,
        mode: u8,
        visual_mode: u8,
    ) -> (Vec<usize>, Vec<usize>, i32) {
        let (effective, selected, frontier) = match mode {
            Self::EDGES => {
                let element_count = self.edge_verts.len();
                let mut selected = vec![false; element_count];
                for &index in &selected_indices {
                    selected[index] = true;
                }

                if growing {
                    let mut frontier = if frontier_indices.is_empty() {
                        selected_indices.clone()
                    } else {
                        frontier_indices
                    };
                    let steps_taken = self.grow_edges(&mut selected, &mut frontier, steps);
                    (steps_taken, selected, frontier)
                } else {
                    let mut selected_list = selected_indices;
                    let steps_taken =
                        self.shrink_edges(&mut selected, &mut selected_list, steps, avoid_empty_selection);
                    (steps_taken, selected, vec![])
                }
            }
            Self::FACES => {
                let element_count = self.face_edges.len();
                let mut selected = vec![false; element_count];
                for &index in &selected_indices {
                    selected[index] = true;
                }

                if growing {
                    let mut frontier = if frontier_indices.is_empty() {
                        selected_indices.clone()
                    } else {
                        frontier_indices
                    };
                    let steps_taken = self.grow_faces(&mut selected, &mut frontier, steps);
                    (steps_taken, selected, frontier)
                } else {
                    let mut selected_list = selected_indices;
                    let steps_taken =
                        self.shrink_faces(&mut selected, &mut selected_list, steps, avoid_empty_selection);
                    (steps_taken, selected, vec![])
                }
            }
            _ => {
                let element_count = self.vert_edges.len();
                let mut selected = vec![false; element_count];
                for &index in &selected_indices {
                    selected[index] = true;
                }

                if growing {
                    let mut frontier = if frontier_indices.is_empty() {
                        selected_indices.clone()
                    } else {
                        frontier_indices
                    };
                    let steps_taken = self.grow_verts(&mut selected, &mut frontier, steps, face_step);
                    (steps_taken, selected, frontier)
                } else {
                    let mut selected_list = selected_indices;
                    let steps_taken = self.shrink_verts(
                        &mut selected,
                        &mut selected_list,
                        steps,
                        face_step,
                        avoid_empty_selection,
                        visual_mode,
                    );
                    (steps_taken, selected, vec![])
                }
            }
        };

        let selected_out: Vec<usize> = selected
            .iter()
            .enumerate()
            .filter_map(|(index, &is_selected)| if is_selected { Some(index) } else { None })
            .collect();

        let effective_signed = if growing { effective as i32 } else { -(effective as i32) };

        (selected_out, frontier, effective_signed)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_meshes::{TestMesh, hidden, none_hidden, sorted};

    const VERTICES: u8 = MeshTopology::VERTICES;
    const EDGES: u8 = MeshTopology::EDGES;
    const FACES: u8 = MeshTopology::FACES;

    fn topology(mesh: &TestMesh) -> MeshTopology {
        topology_with_hidden(mesh, &[], &[], &[])
    }

    fn topology_with_hidden(mesh: &TestMesh, verts: &[usize], edges: &[usize], faces: &[usize]) -> MeshTopology {
        MeshTopology::new(
            mesh.vert_edges(),
            mesh.vert_faces(),
            mesh.edges.clone(),
            mesh.face_edges(),
            mesh.edge_faces(),
            mesh.faces.clone(),
            hidden(mesh.positions.len(), verts),
            hidden(mesh.edges.len(), edges),
            hidden(mesh.faces.len(), faces),
        )
    }

    fn grow(topology: &MeshTopology, selected: Vec<usize>, steps: usize, mode: u8) -> (Vec<usize>, i32) {
        let (selected, _frontier, effective) =
            topology.compute(selected, vec![], steps, true, false, false, mode, mode);

        (selected, effective)
    }

    fn shrink(
        topology: &MeshTopology,
        selected: Vec<usize>,
        steps: usize,
        avoid_empty: bool,
        mode: u8,
    ) -> (Vec<usize>, i32) {
        let (selected, _frontier, effective) =
            topology.compute(selected, vec![], steps, false, false, avoid_empty, mode, mode);

        (selected, effective)
    }

    // Each step that grows the selection counts, and growing stops once nothing is left to add.
    #[test]
    fn faces_grow_across_their_edges_until_the_mesh_is_covered() {
        let topology = topology(&TestMesh::grid(3, 3));

        assert_eq!(grow(&topology, vec![4], 1, FACES), (vec![1, 3, 4, 5, 7], 1));
        assert_eq!(grow(&topology, vec![4], 5, FACES), ((0..9).collect(), 2));
    }

    #[test]
    fn growing_returns_the_outer_ring_to_grow_from_next() {
        let topology = topology(&TestMesh::grid(3, 3));
        let (selected, frontier, _effective) = topology.compute(vec![4], vec![], 1, true, false, false, FACES, FACES);
        let (grown, _frontier, effective) =
            topology.compute(selected, frontier.clone(), 1, true, false, false, FACES, FACES);

        assert_eq!(sorted(frontier), vec![1, 3, 5, 7]);
        assert_eq!((grown, effective), ((0..9).collect(), 1));
    }

    #[test]
    fn vertices_grow_along_edges_or_across_faces() {
        let topology = topology(&TestMesh::grid(2, 2));
        let along_edges = topology.compute(vec![4], vec![], 1, true, false, false, VERTICES, VERTICES);
        let across_faces = topology.compute(vec![4], vec![], 1, true, true, false, VERTICES, VERTICES);

        assert_eq!(along_edges.0, vec![1, 3, 4, 5, 7]);
        assert_eq!(across_faces.0, (0..9).collect::<Vec<_>>());
    }

    // An edge grows only to the edges that share a face with it, so a selected edge does not extend along its loop.
    #[test]
    fn edges_grow_to_the_edges_of_their_faces() {
        let grid = TestMesh::grid(2, 2);
        let topology = topology(&grid);
        let (selected, effective) = grow(&topology, vec![grid.edge(4, 5)], 1, EDGES);
        let expected = sorted(vec![
            grid.edge(4, 5),
            grid.edge(1, 4),
            grid.edge(2, 5),
            grid.edge(4, 7),
            grid.edge(5, 8),
        ]);

        assert_eq!((selected, effective), (expected, 1));
    }

    #[test]
    fn hidden_elements_are_not_grown_into() {
        let grid = TestMesh::grid(3, 1);
        let faces = topology_with_hidden(&grid, &[], &[], &[1]);
        let verts = topology_with_hidden(&grid, &[1], &[], &[]);

        assert_eq!(grow(&faces, vec![0], 3, FACES), (vec![0], 0));
        assert_eq!(grow(&verts, vec![0], 1, VERTICES), (vec![0, 4], 1));
    }

    #[test]
    fn faces_shrink_from_the_edge_of_the_selection() {
        let topology = topology(&TestMesh::grid(5, 5));
        let block = vec![6, 7, 8, 11, 12, 13, 16, 17, 18];

        assert_eq!(shrink(&topology, block.clone(), 1, false, FACES), (vec![12], -1));
        assert_eq!(shrink(&topology, block.clone(), 2, false, FACES), (vec![], -2));
        assert_eq!(shrink(&topology, block, 2, true, FACES), (vec![12], -1));
    }

    // Only the faces next to an unselected visible face are removed, so a
    // selection that reaches the boundary of the mesh keeps its faces there.
    #[test]
    fn faces_on_the_mesh_boundary_are_kept_when_shrinking() {
        let topology = topology(&TestMesh::grid(3, 1));

        assert_eq!(shrink(&topology, vec![0, 1], 1, false, FACES), (vec![0], -1));
    }

    // As with growing, a shrink step that removes nothing does not count, as for the whole square here.
    #[test]
    fn edges_shrink_from_the_edge_of_the_selection() {
        let grid = TestMesh::grid(1, 1);
        let topology = topology(&grid);
        let square: Vec<usize> = (0..4).collect();

        assert_eq!(shrink(&topology, square, 1, false, EDGES), ((0..4).collect(), 0));
        assert_eq!(shrink(&topology, vec![0, 1], 1, false, EDGES), (vec![], -1));
        assert_eq!(shrink(&topology, vec![0, 1], 1, true, EDGES), (vec![0, 1], 0));
    }

    // In face select mode, a vertex selection that holds no whole face looks empty, so it counts as empty.
    #[test]
    fn avoiding_an_empty_selection_judges_vertices_by_the_select_mode_shown() {
        let topology = topology(&TestMesh::grid(4, 4));
        let block = vec![6, 7, 8, 11, 12, 13, 16, 17, 18];
        let shrink_in =
            |visual_mode| topology.compute(block.clone(), vec![], 1, false, false, true, VERTICES, visual_mode);

        assert_eq!(shrink_in(VERTICES), (vec![12], vec![], -1));
        assert_eq!(shrink_in(FACES), (block.clone(), vec![], 0));
        assert_eq!(shrink_in(EDGES), (block.clone(), vec![], 0));
    }

    // Shrinking across faces also removes a vertex that touches an unselected vertex only diagonally, across a face.
    #[test]
    fn vertices_shrinking_across_faces_drop_every_vertex_of_a_face_they_border() {
        let topology = topology(&TestMesh::grid(2, 2));
        let all_but_a_corner: Vec<usize> = (0..8).collect();
        let shrink_by = |face_step| {
            topology.compute(
                all_but_a_corner.clone(),
                vec![],
                1,
                false,
                face_step,
                false,
                VERTICES,
                VERTICES,
            )
        };

        assert_eq!(shrink_by(false), (vec![0, 1, 2, 3, 4, 6], vec![], -1));
        assert_eq!(shrink_by(true), (vec![0, 1, 2, 3, 6], vec![], -1));
    }

    #[test]
    fn shrinking_a_whole_mesh_removes_nothing_and_counts_no_step() {
        let grid = TestMesh::grid(2, 2);
        let topology = topology(&grid);

        assert_eq!(
            shrink(&topology, (0..4).collect(), 3, false, FACES),
            ((0..4).collect(), 0)
        );
        assert_eq!(
            shrink(&topology, (0..9).collect(), 3, false, VERTICES),
            ((0..9).collect(), 0)
        );
    }

    #[test]
    fn no_hidden_elements_means_nothing_blocks_the_growth() {
        let grid = TestMesh::grid(1, 1);
        let topology = MeshTopology::new(
            grid.vert_edges(),
            grid.vert_faces(),
            grid.edges.clone(),
            grid.face_edges(),
            grid.edge_faces(),
            grid.faces.clone(),
            none_hidden(4),
            none_hidden(4),
            none_hidden(1),
        );

        assert_eq!(grow(&topology, vec![0], 3, VERTICES), ((0..4).collect(), 2));
    }
}
