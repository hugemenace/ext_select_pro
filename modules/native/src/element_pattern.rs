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
    vector_add, vector_cross, vector_dot, vector_length, vector_normalize, vector_scale, vector_subtract, vector_zero,
};
use pyo3::prelude::*;
use rayon::prelude::*;
use std::collections::{HashMap, HashSet, VecDeque};
use std::f64::consts::{PI, TAU};

const NONE: usize = usize::MAX;
// Largest angle between a replayed direction and the link it snaps to.
const SNAP_TOLERANCE: f64 = 40.0 * PI / 180.0;
// A frame correction costs this much more for each radian it turns, so that a symmetric node, such
// as a vertex of a regular quad grid, keeps its transported frame instead of turning a quarter turn.
const ROTATION_PENALTY: f64 = 0.25;
// Largest mean mismatch between two nodes' links for them to count as the same shape.
const CONGRUENCE_TOLERANCE: f64 = 0.2;
// A direction only snaps to the closest link if the next closest is at least this many times further away.
const SNAP_MARGIN: f64 = 2.0;
// A node is crowded if its links are spaced under this share of the spacing that a walk expects.
const CROWDED_SPACING: f64 = 0.5;
// A face's direction across an edge is only used if it is longer than this share of the offset to the edge.
const MIN_ACROSS_SHARE: f64 = 1e-3;
// Angles closer than this are the same angle.
const ANGLE_EPSILON: f64 = 1e-6;
// A cross product shorter than this has no direction to use as a normal.
const MIN_NORMAL_LENGTH: f64 = 1e-6;
// Link lengths are raised to at least this before taking their logarithm, so a zero length still has one.
const MIN_LINK_LENGTH: f64 = 1e-9;
// A perpendicular is taken from the X axis, unless the normal's X component is at least this.
const MAX_AXIS_ALIGNMENT: f64 = 0.9;

// How a seed's frame is lined up with an earlier seed of the same shape. `Checked` and `Unchecked` turn
// the frame so that its links fit the earlier seed's links. `Cautious` only turns it where nodes of the
// same shape join the two seeds, and `Carried` never turns it. `Checked` is used where seeds past the
// one a step is built to reach can check the step, and `Unchecked` where there are no such seeds.
#[derive(Clone, Copy, PartialEq)]
enum Framing {
    Checked,
    Cautious,
    Carried,
    Unchecked,
}

// Which nodes a search walks through. `Any` walks through every node, and `Alike` only through nodes shaped like the
// one the search starts from. `Nearly` also walks through a node of another shape after a node shaped like the start,
// if it has no more links than the start and is not on an open border. So it walks round a ring where shapes alternate,
// but not across a disc's pole, which would turn the frame too far at once, or past a grid's corner, beyond which the
// border only looks turned. `Uncrowded` walks through every node that is not crowded compared with the start.
#[derive(Clone, Copy, PartialEq)]
enum Through {
    Any,
    Alike,
    Nearly,
    Uncrowded,
}

// Why placing copies past the selection stopped. A copy did not fit, such as one walked to the wrong kind
// of element, or it ran off the mesh, overlapped an earlier copy, or came back round onto the selection.
#[derive(Clone, Copy, PartialEq)]
enum Ending {
    Unfit,
    OffMesh,
    Overlap,
    Closed,
}

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Vertex,
    Edge,
    Face,
}

// A link leaving a node. `angle` is its direction in the node's tangent plane, and `rank` is its place counting
// anticlockwise round the node. `gap` is the space to the next link anticlockwise. Round a vertex, it is the
// side count of the face that fills the space, or 0 if no face does. Round a face, every gap is a corner, and
// `gap` is 0. `neighbour` is `NONE` if the link cannot be walked, such as on a border or to a hidden element.
struct Slot {
    neighbour: usize,
    link: usize,
    angle: f64,
    log_length: f64,
    rank: usize,
    gap: usize,
}

// A link found by counting links round a node of `count` links, from the link the walk arrived along. Each arc counts
// one way round, the shorter way first. An arc holds its number of steps, which is positive anticlockwise, and what the
// steps cross. A count holds however skewed a node is, such as a quad with a sharp corner. But it only holds on a node
// where the arc crosses the same gaps and links, which tells apart nodes shaped differently on that side. Vertices on
// opposite borders of a grid differ this way, and so do vertices on a cylinder's two rims, where the count would cross
// a cap instead of a quad. An arc that crosses only faces also holds on a node with another number of links, if its
// links are spaced within a factor of 1.5 of `spacing`. So a walk goes straight on past a border vertex and an interior
// vertex alike, on the side away from the border, but does not count a pole's links as if they were a vertex's three.
#[derive(Clone)]
struct Count {
    count: usize,
    spacing: f64,
    arcs: Vec<(isize, Crossing)>,
}

// What a count crosses: each gap, and whether each link passed over can be walked.
type Crossing = (Vec<usize>, Vec<bool>);

// A turn at a node that a walk passes through, whose links are `spacing` apart.
// The turn is `angle` from straight on, or `counted` links where the count holds.
#[derive(Clone)]
struct Turn {
    angle: f64,
    spacing: f64,
    counted: Option<Count>,
}

// A walk relative to a heading. It leaves a node whose links are `spacing` apart at `depart`
// from the heading, and takes each of `turns` at the nodes it passes through. It ends on a node
// of `arrive_count` links, `arrive_spacing` apart, with a heading `arrive_offset` from the link
// it arrived along. A walk with no links, where `depart` is `None`, only turns the heading.
#[derive(Clone)]
struct Program {
    spacing: f64,
    arrive_count: usize,
    arrive_spacing: f64,
    depart: Option<f64>,
    turns: Vec<Turn>,
    arrive_offset: f64,
}

// Moves the node at `source` in a state by `program`, and puts the result at `target`. A vertex or
// face state holds one node, and an edge state holds the edge's two ends, which a move can swap.
#[derive(Clone)]
struct Move {
    source: usize,
    program: Program,
    target: usize,
}

type Transform = Vec<Move>;
// Each node with its heading and the link it was arrived along, if any.
type State = Vec<(usize, f64, Option<usize>)>;
type Parents = HashMap<usize, (usize, usize)>;
// How each move first left a node, counted from the link it arrived along, by the move and the node's number of links.
// A heading set by arriving has the same relation to that link in every copy. So once a departure is learned near the
// selection, it is counted out on later nodes where the count holds, instead of snapped to the nearest angle.
type Departures = HashMap<((usize, usize), usize), Count>;

// What replayed walks keep from copy to copy: the departures learned so far, and whether a walk
// ran off the mesh. A walk runs off the mesh if it crosses the border or a hidden element,
// leaves a vertex between two links that no face joins, or reaches a different kind of element.
#[derive(Default)]
struct Walks {
    departures: Departures,
    off_mesh: bool,
}

#[pyclass]
pub struct ElementPattern {
    kind: Kind,
    slots: Vec<Vec<Slot>>,
    edge_verts: Vec<[usize; 2]>,
    element_hidden: Vec<bool>,
}

#[pymethods]
impl ElementPattern {
    #[staticmethod]
    #[allow(clippy::too_many_arguments)]
    pub fn from_vertices(
        vert_positions: Vec<[f64; 3]>,
        vert_normals: Vec<[f64; 3]>,
        vert_edges: Vec<Vec<usize>>,
        edge_verts: Vec<[usize; 2]>,
        vert_face_counts: Vec<usize>,
        vert_corners: Vec<Vec<[usize; 3]>>,
        vert_hidden: Vec<bool>,
        edge_hidden: Vec<bool>,
        use_edges: bool,
    ) -> Self {
        let normals = vertex_normals(
            &vert_positions,
            &vert_normals,
            &vert_edges,
            &edge_verts,
            &vert_face_counts,
        );

        let slots = (0..vert_positions.len())
            .into_par_iter()
            .map(|vert| {
                let entries: Vec<(usize, usize, [f64; 3])> = vert_edges[vert]
                    .iter()
                    .map(|&edge| {
                        let other = other_vert(edge_verts[edge], vert);
                        let neighbour = if edge_hidden[edge] || vert_hidden[vert] || vert_hidden[other] {
                            NONE
                        } else {
                            other
                        };
                        (
                            neighbour,
                            edge,
                            vector_subtract(vert_positions[other], vert_positions[vert]),
                        )
                    })
                    .collect();

                tangent_slots(normals[vert], &entries, &vert_corners[vert])
            })
            .collect();

        Self {
            kind: if use_edges { Kind::Edge } else { Kind::Vertex },
            slots,
            edge_verts,
            element_hidden: if use_edges { edge_hidden } else { vert_hidden },
        }
    }

    #[staticmethod]
    pub fn from_faces(
        vert_positions: Vec<[f64; 3]>,
        edge_verts: Vec<[usize; 2]>,
        edge_faces: Vec<Vec<usize>>,
        face_edges: Vec<Vec<usize>>,
        face_normals: Vec<[f64; 3]>,
        face_hidden: Vec<bool>,
    ) -> Self {
        let slots = (0..face_edges.len())
            .into_par_iter()
            .map(|face| {
                let midpoints: Vec<[f64; 3]> = face_edges[face]
                    .iter()
                    .map(|&edge| {
                        let [vert0, vert1] = edge_verts[edge];
                        vector_scale(vector_add(vert_positions[vert0], vert_positions[vert1]), 0.5)
                    })
                    .collect();
                // Each corner is shared by two edges, so the mean of the edge midpoints is the mean of the corners.
                let center = vector_scale(
                    midpoints
                        .iter()
                        .fold(vector_zero(), |sum, &midpoint| vector_add(sum, midpoint)),
                    1.0 / midpoints.len().max(1) as f64,
                );

                let entries: Vec<(usize, usize, [f64; 3])> = face_edges[face]
                    .iter()
                    .zip(&midpoints)
                    .map(|(&edge, &midpoint)| {
                        let other = match edge_faces[edge].as_slice() {
                            [first, second] => {
                                if *first == face {
                                    *second
                                } else {
                                    *first
                                }
                            }
                            _ => NONE,
                        };
                        let walkable = other != NONE && !face_hidden[face] && !face_hidden[other];
                        let neighbour = if walkable { other } else { NONE };
                        // A link points across its edge, not at the edge's midpoint, so that two faces see their
                        // shared edge in opposite directions. A heading then crosses the edge without bending,
                        // even between the thin wedges of a fan, whose centres and shared edge midpoints are far
                        // out of line. An edge seen almost end on from the centre, such as in a degenerate face,
                        // has almost nothing across it, so the offset to its midpoint is used instead.
                        let [vert0, vert1] = edge_verts[edge];
                        let offset = vector_subtract(midpoint, center);
                        let edge_vector = vector_subtract(vert_positions[vert1], vert_positions[vert0]);
                        let direction = vector_normalize(vector_cross(edge_vector, face_normals[face]))
                            .map(|across| vector_scale(across, vector_dot(offset, across)))
                            .filter(|across| vector_length(*across) > MIN_ACROSS_SHARE * vector_length(offset))
                            .unwrap_or(offset);
                        (neighbour, edge, direction)
                    })
                    .collect();

                tangent_slots(face_normals[face], &entries, &[])
            })
            .collect();

        Self {
            kind: Kind::Face,
            slots,
            edge_verts,
            element_hidden: face_hidden,
        }
    }

    // Each element is paired with the number of pattern steps taken to reach it, which is 0
    // for the selection. `order` is the selection order. Once repeats and unselected elements
    // are removed from it, it must cover the selection and split into repeating blocks, and
    // the pattern continues on from the last block. Otherwise only the selection is returned.
    pub fn compute(&self, selected: Vec<usize>, order: Vec<usize>) -> Vec<(usize, usize)> {
        let mut seeds: Vec<usize> = selected
            .into_iter()
            .filter(|&seed| seed < self.element_hidden.len() && !self.element_hidden[seed])
            .collect();
        seeds.sort_unstable();
        seeds.dedup();

        let mut steps: HashMap<usize, usize> = seeds.iter().map(|&seed| (seed, 0)).collect();

        if seeds.len() < 2 {
            return steps.into_iter().collect();
        }

        if let Some(steered) = self._steered(&seeds, &order) {
            steps.extend(steered);
        }

        steps.into_iter().collect()
    }
}

impl ElementPattern {
    fn _anchors(&self, element: usize) -> Vec<usize> {
        match self.kind {
            Kind::Edge => self.edge_verts[element].to_vec(),
            _ => vec![element],
        }
    }

    // An edge step can move the seed's ends onto the other seed's ends in either order.
    fn _assignments(&self) -> Vec<Vec<usize>> {
        match self.kind {
            Kind::Edge => vec![vec![0, 1], vec![1, 0]],
            _ => vec![vec![0]],
        }
    }

    fn _element(&self, state: &State) -> Option<usize> {
        match self.kind {
            Kind::Edge => {
                let (start, end) = (state[0].0, state[1].0);
                self.slots[start]
                    .iter()
                    .find(|slot| slot.neighbour == end)
                    .map(|slot| slot.link)
            }
            _ => Some(state[0].0),
        }
    }

    fn _angle(&self, node: usize, link: usize) -> f64 {
        self.slots[node]
            .iter()
            .find(|slot| slot.link == link)
            .map_or(0.0, |slot| slot.angle)
    }

    // The slot nearest to `target`, if it is within `SNAP_TOLERANCE` and clearly nearer than the next
    // nearest slot. On a node crowded compared with the learned `spacing`, a nearby link means little,
    // such as on a cap ngon reached by a walk learned on quads, which has a link near any direction. So
    // there, the next nearest slot must also be at least `CROWDED_SPACING` times the learned spacing away.
    fn _nearest(&self, node: usize, target: f64, spacing: f64) -> Option<usize> {
        let mut best = (f64::INFINITY, NONE);
        let mut second = f64::INFINITY;

        for (index, slot) in self.slots[node].iter().enumerate() {
            let difference = wrap(slot.angle - target).abs();
            if difference < best.0 {
                second = best.0;
                best = (difference, index);
            } else if difference < second {
                second = difference;
            }
        }

        if best.1 == NONE || best.0 > SNAP_TOLERANCE || best.0 * SNAP_MARGIN >= second {
            return None;
        }
        if self._crowded(node, spacing) && second < spacing * CROWDED_SPACING {
            return None;
        }

        Some(best.1)
    }

    // The mean angle between neighbouring links of `node` across the gaps that
    // faces fill, or across every gap if no face fills one. So a node on an open
    // border is spaced as if the mesh continued, and a grid's corner is spaced 90°.
    fn _spacing(&self, node: usize) -> f64 {
        let slots = &self.slots[node];
        let gaps: Vec<f64> = slots
            .iter()
            .filter(|slot| self.kind == Kind::Face || slot.gap != 0)
            .filter_map(|slot| {
                let next = &slots[self._ranked(node, slot.rank as isize + 1)?];
                Some((next.angle - slot.angle).rem_euclid(TAU))
            })
            .collect();
        if gaps.is_empty() {
            return TAU / slots.len().max(1) as f64;
        }

        gaps.iter().sum::<f64>() / gaps.len() as f64
    }

    // A crowded node is a different kind of element from the one where the walk learned
    // `spacing`, such as a cylinder's cap ngon reached by a walk learned on its side quads.
    fn _crowded(&self, node: usize, spacing: f64) -> bool {
        self._spacing(node) < spacing * CROWDED_SPACING
    }

    // A vertex is on an open border if no face fills a gap between two of its links.
    fn _open(&self, node: usize) -> bool {
        self.kind != Kind::Face && self.slots[node].iter().any(|slot| slot.gap == 0)
    }

    fn _ranked(&self, node: usize, rank: isize) -> Option<usize> {
        let count = self.slots[node].len() as isize;

        self.slots[node]
            .iter()
            .position(|slot| slot.rank as isize == rank.rem_euclid(count))
    }

    // In a mirrored frame, the count from slot `from` to slot `to` goes the other way round.
    fn _count(&self, node: usize, from: usize, to: usize, mirrored: bool) -> Option<Count> {
        let count = self.slots[node].len();
        let forward = (self.slots[node][to].rank + count - self.slots[node][from].rank) % count;
        let shorter = if forward * 2 <= count {
            forward as isize
        } else {
            forward as isize - count as isize
        };
        let longer = if shorter > 0 {
            shorter - count as isize
        } else {
            shorter + count as isize
        };
        let mut arcs = Vec::new();
        for steps in [shorter, longer] {
            if steps != 0 && steps.unsigned_abs() < count {
                let steps = if mirrored { -steps } else { steps };
                arcs.push((steps, self._crossing(node, from, steps, mirrored)?));
            }
        }
        if forward == 0 {
            arcs.push((0, (Vec::new(), Vec::new())));
        }

        Some(Count {
            count,
            spacing: self._spacing(node),
            arcs,
        })
    }

    fn _crossing(&self, node: usize, from: usize, steps: isize, mirrored: bool) -> Option<Crossing> {
        let direction = if (steps < 0) != mirrored { -1 } else { 1 };
        let start = self.slots[node][from].rank as isize;
        let mut gaps = Vec::new();
        let mut walkable = Vec::new();

        for passed in 0..steps.abs() {
            let rank = start + direction * passed;
            // A gap belongs to the link it leaves anticlockwise.
            let gap = if direction > 0 { rank } else { rank - 1 };
            gaps.push(self.slots[node][self._ranked(node, gap)?].gap);
            if passed + 1 < steps.abs() {
                walkable.push(self.slots[node][self._ranked(node, rank + direction)?].neighbour != NONE);
            }
        }

        Some((gaps, walkable))
    }

    // `counted` only reaches a slot on `node` if the arc crosses the same gaps and links there.
    fn _counted(&self, node: usize, from: usize, counted: &Count, mirrored: bool) -> Option<usize> {
        let same = self.slots[node].len() == counted.count;
        let spaced = (self._spacing(node) / counted.spacing).ln().abs() < 1.5_f64.ln();
        counted.arcs.iter().find_map(|(steps, crossing)| {
            let faced = !crossing.0.is_empty() && crossing.0.iter().all(|&gap| gap != 0);
            if !(same || (faced && spaced)) || self._crossing(node, from, *steps, mirrored)? != *crossing {
                return None;
            }
            let steps = if mirrored { -steps } else { *steps };

            self._ranked(node, self.slots[node][from].rank as isize + steps)
        })
    }

    // The slot that `counted` reaches on `node`'s mirror image, if it is also the link nearest to
    // `target`. Going straight on along a grid's top border, learned along its bottom border, needs
    // this on a mesh too irregular for the angle alone to decide. A count alone cannot be used
    // there, since turning one way round one border is turning the other way round the other border.
    fn _reflected(&self, node: usize, from: usize, counted: &Count, mirrored: bool, target: f64) -> Option<usize> {
        let slot = self._counted(node, from, counted, !mirrored)?;
        let difference = |index: usize| wrap(self.slots[node][index].angle - target).abs();
        let nearest = (0..self.slots[node].len()).min_by(|&a, &b| difference(a).total_cmp(&difference(b)))?;

        (slot == nearest && difference(slot) <= SNAP_TOLERANCE).then_some(slot)
    }

    // A node that `through` does not allow is still reached, but the search does not continue past it.
    fn _search(&self, from: usize, targets: &HashSet<usize>, limit: usize, through: Through) -> Parents {
        let spacing = self._spacing(from);
        let mut parents: Parents = HashMap::from([(from, (NONE, NONE))]);
        let mut reached = usize::from(targets.contains(&from));
        let mut queue = VecDeque::from([from]);

        while let Some(node) = queue.pop_front() {
            if reached >= limit {
                break;
            }
            let blocked = match through {
                Through::Any => false,
                Through::Alike => !self._congruent(from, node),
                Through::Nearly => {
                    let parent = parents[&node].0;
                    let hub = self.slots[node].len() > self.slots[from].len();
                    !self._congruent(from, node)
                        && (hub || self._open(node) || (parent != from && !self._congruent(from, parent)))
                }
                Through::Uncrowded => self._crowded(node, spacing),
            };
            if node != from && blocked {
                continue;
            }
            for slot in &self.slots[node] {
                if slot.neighbour == NONE || parents.contains_key(&slot.neighbour) {
                    continue;
                }
                parents.insert(slot.neighbour, (node, slot.link));
                if targets.contains(&slot.neighbour) {
                    reached += 1;
                }
                queue.push_back(slot.neighbour);
            }
        }

        parents
    }

    // The heading at the end of a walk that undoes every turn it takes,
    // so that the heading stays parallel to the one it started with.
    fn _transport(&self, nodes: &[usize], links: &[usize], heading: f64) -> f64 {
        if links.is_empty() {
            return heading;
        }

        let mut turning = wrap(self._angle(nodes[0], links[0]) - heading);
        for step in 1..links.len() {
            turning += wrap(self._angle(nodes[step], links[step]) - self._angle(nodes[step], links[step - 1]) - PI);
        }
        let last = links.len() - 1;

        wrap(self._angle(nodes[last + 1], links[last]) + PI - turning)
    }

    // The rotation of `b`'s frame that best pairs its links one to one with `a`'s links, by angle
    // and relative length, and the smallest mismatch found, which is infinite if the numbers of
    // links differ. Transport alone only suits a pattern that repeats by translation. The rotation
    // also fits a pattern that repeats round a curve, such as a ring or a circle of wire edges.
    fn _align(&self, a: usize, heading_a: f64, b: usize, heading_b: f64) -> (f64, f64) {
        if self.slots[a].len() != self.slots[b].len() {
            return (0.0, f64::INFINITY);
        }
        if self.slots[a].is_empty() {
            return (0.0, 0.0);
        }

        // The links are in rank order, so each shift pairs every
        // link of `a` with one link of `b` and keeps their order.
        let relative = |node: usize, heading: f64| -> Vec<(f64, f64)> {
            let mut slots: Vec<&Slot> = self.slots[node].iter().collect();
            slots.sort_by_key(|slot| slot.rank);
            slots
                .iter()
                .map(|slot| (wrap(slot.angle - heading), slot.log_length))
                .collect()
        };
        let slots_a = relative(a, heading_a);
        let slots_b = relative(b, heading_b);
        let size = slots_a.len();
        let count = size as f64;
        let scale = slots_a.iter().map(|slot| slot.1).sum::<f64>() / count
            - slots_b.iter().map(|slot| slot.1).sum::<f64>() / count;

        let mut best = (f64::INFINITY, 0.0);
        let mut mismatch = f64::INFINITY;
        // Each pairing turns `b` by the mean difference of its links, so that one
        // uneven link, such as on an irregular mesh, does not decide the turn.
        for shift in 0..size {
            let pairs: Vec<((f64, f64), (f64, f64))> = (0..size)
                .map(|index| (slots_a[index], slots_b[(index + shift) % size]))
                .collect();
            let (sine, cosine) = pairs.iter().fold((0.0, 0.0), |(sine, cosine), &((x, _), (y, _))| {
                (sine + wrap(y - x).sin(), cosine + wrap(y - x).cos())
            });
            let rotation = f64::atan2(sine, cosine);
            let cost: f64 = pairs
                .iter()
                .map(|&((x, length_x), (y, length_y))| {
                    wrap(y - x - rotation).abs() + (length_y + scale - length_x).abs()
                })
                .sum::<f64>()
                / count;
            let key = cost + ROTATION_PENALTY * rotation.abs();
            if key < best.0 {
                best = (key, rotation);
            }
            mismatch = mismatch.min(cost);
        }

        (best.1, mismatch)
    }

    fn _congruent(&self, a: usize, b: usize) -> bool {
        self._align(a, 0.0, b, 0.0).1 <= CONGRUENCE_TOLERANCE
    }

    fn _program(&self, nodes: &[usize], links: &[usize], heading_start: f64, heading_end: f64) -> Program {
        if links.is_empty() {
            return Program {
                spacing: self._spacing(nodes[0]),
                arrive_count: self.slots[nodes[0]].len(),
                arrive_spacing: self._spacing(nodes[0]),
                depart: None,
                turns: Vec::new(),
                arrive_offset: wrap(heading_end - heading_start),
            };
        }

        let turns = (1..links.len())
            .map(|step| {
                let slot = |link: usize| self.slots[nodes[step]].iter().position(|slot| slot.link == link);
                Turn {
                    angle: wrap(self._angle(nodes[step], links[step]) - self._angle(nodes[step], links[step - 1]) - PI),
                    spacing: self._spacing(nodes[step]),
                    counted: slot(links[step - 1])
                        .zip(slot(links[step]))
                        .and_then(|(from, to)| self._count(nodes[step], from, to, false)),
                }
            })
            .collect();
        let last = links.len() - 1;

        Program {
            spacing: self._spacing(nodes[0]),
            arrive_count: self.slots[nodes[last + 1]].len(),
            arrive_spacing: self._spacing(nodes[last + 1]),
            depart: Some(wrap(self._angle(nodes[0], links[0]) - heading_start)),
            turns,
            arrive_offset: wrap(heading_end - self._angle(nodes[last + 1], links[last])),
        }
    }

    // A mirrored step turns the frame over. In a mirrored frame, every angle and count goes the other
    // way round, so the walk is reflected. `key` identifies the move in the departures in `walks`.
    fn _replay(
        &self,
        (node, heading, arrival): (usize, f64, Option<usize>),
        program: &Program,
        mirrored: bool,
        walks: &mut Walks,
        key: (usize, usize),
    ) -> Option<(usize, f64, Option<usize>)> {
        let sign = if mirrored { -1.0 } else { 1.0 };
        let Some(depart) = program.depart else {
            return Some((node, wrap(heading + sign * program.arrive_offset), arrival));
        };

        let count = self.slots[node].len();
        let from = arrival.and_then(|link| self.slots[node].iter().position(|slot| slot.link == link));
        // A departure learned on a node with another number of
        // links is used where its count holds, such as on a border.
        let mut learned: Vec<(&usize, &Count)> = walks
            .departures
            .iter()
            .filter(|((move_key, _), _)| *move_key == key)
            .map(|((_, learned_count), counted)| (learned_count, counted))
            .collect();
        learned.sort_by_key(|&(learned_count, _)| (*learned_count != count, *learned_count));
        let target = heading + sign * depart;
        let counted = from.and_then(|from| {
            learned
                .iter()
                .find_map(|(_, counted)| self._counted(node, from, counted, mirrored))
                .or_else(|| {
                    learned
                        .iter()
                        .find_map(|(_, counted)| self._reflected(node, from, counted, mirrored, target))
                })
        });
        let mut slot = match counted {
            Some(slot) => slot,
            None => self._snap(node, target, program.spacing, walks)?,
        };
        if let Some(from) = from
            && !walks.departures.contains_key(&(key, count))
            && let Some(learned) = self._count(node, from, slot, mirrored)
        {
            walks.departures.insert((key, count), learned);
        }

        let mut node = node;
        let mut arrive = (0.0, NONE);

        for step in 0..=program.turns.len() {
            let Slot { neighbour, link, .. } = self.slots[node][slot];
            if neighbour == NONE {
                walks.off_mesh = true;
                return None;
            }
            node = neighbour;
            let from = self.slots[node].iter().position(|slot| slot.link == link)?;
            arrive = (self.slots[node][from].angle, link);
            if let Some(turn) = program.turns.get(step) {
                let target = arrive.0 + PI + sign * turn.angle;
                let counted = turn.counted.as_ref().and_then(|counted| {
                    self._counted(node, from, counted, mirrored)
                        .or_else(|| self._reflected(node, from, counted, mirrored, target))
                });
                slot = match counted {
                    Some(slot) => slot,
                    None => self._snap(node, target, turn.spacing, walks)?,
                };
            }
        }

        // A crowded node is a different kind of element from the one the walk was learned to end on, so it is not a
        // copy. A step's copy can have fewer links than the seed it copies, such as on a border. But a copy with more
        // links has been walked to the wrong place, such as a disc's ring vertex reached by a walk carried round the
        // pole without turning. Only a copy made from an unmirrored frame copies the seed the step reaches, since the
        // other copies of a mirrored step copy the seed it was built from. A block's other members are not checked
        // this way, because they are placed from the step's copy wherever it is, such as after it moves off a border.
        if self._crowded(node, program.arrive_spacing) {
            walks.off_mesh = true;
            return None;
        }
        if key.0 == 0 && !mirrored && self.slots[node].len() > program.arrive_count {
            return None;
        }

        Some((node, wrap(arrive.0 + sign * program.arrive_offset), Some(arrive.1)))
    }

    // The slot snapped to `target`. If there is none because the target points
    // between two links of a vertex that no face joins, such as off a grid's border,
    // or because the node is crowded, `walks` notes that the walk ran off the mesh.
    fn _snap(&self, node: usize, target: f64, spacing: f64, walks: &mut Walks) -> Option<usize> {
        let slot = self._nearest(node, target, spacing);
        if slot.is_none() {
            let behind = self.slots[node].iter().min_by(|a, b| {
                (target - a.angle)
                    .rem_euclid(TAU)
                    .total_cmp(&(target - b.angle).rem_euclid(TAU))
            });
            let open = self.kind != Kind::Face && behind.is_some_and(|slot| slot.gap == 0);
            walks.off_mesh |= open || self._crowded(node, spacing);
        }

        slot
    }

    fn _apply(
        &self,
        state: &State,
        transform: &Transform,
        mirrored: bool,
        walks: &mut Walks,
        part: usize,
    ) -> Option<(usize, State)> {
        let mut next: State = vec![(NONE, 0.0, None); state.len()];
        for (index, movement) in transform.iter().enumerate() {
            next[movement.target] = self._replay(
                state[movement.source],
                &movement.program,
                mirrored,
                walks,
                (part, index),
            )?;
        }
        let element = self._element(&next)?;

        Some((element, next))
    }

    // Repeats and elements outside the selection, such as hidden ones, are removed from `order`, and each
    // element keeps its first place. Only an order that then misses part of the selection gives no pattern.
    fn _steered(&self, seeds: &[usize], order: &[usize]) -> Option<HashMap<usize, usize>> {
        let mut seen = HashSet::new();
        let order: Vec<usize> = order
            .iter()
            .copied()
            .filter(|element| seeds.binary_search(element).is_ok() && seen.insert(*element))
            .collect();
        if order.len() != seeds.len() {
            return None;
        }

        if let Some(steps) = self._repeat(&order, 1, false) {
            return Some(steps);
        }

        // A run that holds exactly one repeat of the pattern has no second block to step onto. So the first element
        // of the next repeat is added to the run, and because it is not selected, it belongs to the first copy.
        if let Some(next) = self._run_next(&order)
            && let Some(mut steps) = self._repeat(&[order.as_slice(), &[next]].concat(), order.len(), false)
        {
            steps.insert(next, 1);
            return Some(steps);
        }

        self._repeat(&order, 1, true)
    }

    // The edge that continues a connected run of edges from its far end, leaving the end the
    // way the run leaves its start, such as the next stroke of a meander traced as one path.
    fn _run_next(&self, order: &[usize]) -> Option<usize> {
        if self.kind != Kind::Edge {
            return None;
        }

        let start = self.edge_verts[order[0]]
            .into_iter()
            .find(|vert| !self.edge_verts[order[1]].contains(vert))?;
        let mut end = start;
        for &edge in order {
            let [a, b] = self.edge_verts[edge];
            end = if a == end {
                b
            } else if b == end {
                a
            } else {
                return None;
            };
        }
        if end == start {
            return None;
        }

        let states = self._seed_states(order, Framing::Cautious);
        let frame = |seed: usize, node: usize| {
            let (_, state) = states.iter().find(|(state_seed, _)| *state_seed == seed)?;
            state
                .iter()
                .find(|(state_node, _, _)| *state_node == node)
                .map(|&(_, heading, _)| heading)
        };
        let offset = wrap(self._angle(start, order[0]) - frame(order[0], start)?);
        let target = frame(order[order.len() - 1], end)? + offset;
        let slot = &self.slots[end][self._nearest(end, target, self._spacing(start))?];

        (slot.neighbour != NONE && !order.contains(&slot.link)).then_some(slot.link)
    }

    // Aligned frames follow a pattern that repeats round a curve, but they can also turn a frame to match a node
    // that is only shaped alike, such as vertices on two sides of a grid's border. So `Checked` frames come first,
    // where seeds past the one a step is built to reach check the turn, such as a block repeated round a disc's
    // pole. Then `Cautious` frames are aligned only where nodes shaped alike join them, such as round a wire
    // circle. If aligned frames fit nothing, `Carried` frames, which suit a pattern that repeats by translation,
    // are tried. `Unchecked` frames come last, such as for two spokes of a disc, which carried frames cannot walk
    // between. If a plain step has already explained the selection by running off the mesh, `Unchecked` frames are
    // only taken if they come back round onto the selection, which explains it better. Two lone vertices round a
    // disc's pole are read this way, since carried frames walk off its rim, but two on a grid's border are not.
    // Two lone elements check nothing, so for two elements, a reading from the other framings is only taken if
    // `Unchecked` frames agree with it or find nothing. Two spokes of a disc are not read from carried frames, for
    // example, since a walk carried unturned from one spoke to the other leads off round the disc's rings.
    fn _repeat(&self, order: &[usize], min_size: usize, take_guesses: bool) -> Option<HashMap<usize, usize>> {
        let mut explained = false;
        for framing in [
            Framing::Checked,
            Framing::Cautious,
            Framing::Carried,
            Framing::Unchecked,
        ] {
            let closing = framing == Framing::Unchecked && explained;
            let Some(steps) = self._repeat_framed(order, min_size, take_guesses, framing, closing, &mut explained)
            else {
                continue;
            };
            if order.len() == 2 && framing != Framing::Unchecked {
                let aligned = self._repeat_framed(order, min_size, take_guesses, Framing::Unchecked, false, &mut false);
                if aligned.is_some_and(|aligned| aligned.keys().collect::<HashSet<_>>() != steps.keys().collect()) {
                    return None;
                }
            }

            return Some(steps);
        }

        None
    }

    // The selection order is split into blocks of equal size, where one step moves each block onto
    // the next, in any order within the block. The last block can be incomplete. The smallest
    // block size from `min_size` that works is used, and the first block is then repeated on from
    // the last. `explained` notes a plain step that fits the selection but whose pattern ends
    // there. With `closing`, only a pattern that comes back round onto the selection is taken.
    fn _repeat_framed(
        &self,
        order: &[usize],
        min_size: usize,
        take_guesses: bool,
        framing: Framing,
        closing: bool,
        explained: &mut bool,
    ) -> Option<HashMap<usize, usize>> {
        let states = self._seed_states(order, framing);
        if states.len() != order.len() {
            return None;
        }
        let state_of: HashMap<usize, &State> = states.iter().map(|(seed, state)| (*seed, state)).collect();

        let targets: HashSet<usize> = states
            .iter()
            .flat_map(|(_, state)| state.iter().map(|&(node, _, _)| node))
            .collect();
        let searches: HashMap<usize, (Parents, Parents)> = states[0]
            .1
            .iter()
            .map(|&(node, _, _)| {
                // A face crowded with links is an ngon, such as a cylinder's cap, which is a different
                // kind of element that a walk between faces must not cut across. A vertex crowded with
                // links is a pole, which patterns turn round, such as the spokes of a disc.
                let through = if self.kind == Kind::Face {
                    Through::Uncrowded
                } else {
                    Through::Any
                };
                let fallback = self._search(node, &targets, targets.len(), Through::Any);
                (node, (self._search(node, &targets, targets.len(), through), fallback))
            })
            .collect();
        let assignments = self._assignments();

        // A block moves as one piece. The step moves its first element, and the other
        // members are placed by their offsets from it. Members can be shaped differently,
        // such as mirror images, so a step that moves one member may not fit the others.
        let offsets: HashMap<usize, Transform> = states
            .iter()
            .filter_map(|seed| Some((seed.0, self._candidate(&states[0], seed, &assignments[0], &searches)?)))
            .collect();

        for size in min_size..order.len() {
            let checked = order.len() > size + 1;
            if (framing == Framing::Checked && !checked) || (framing == Framing::Unchecked && checked) {
                continue;
            }
            let blocks: Vec<&[usize]> = order.chunks(size).collect();
            let Some(members) = blocks[0]
                .iter()
                .map(|element| offsets.get(element))
                .collect::<Option<Vec<&Transform>>>()
            else {
                continue;
            };
            let block_sets: Vec<HashSet<usize>> = blocks.iter().map(|b| b.iter().copied().collect()).collect();

            let mut steps: Vec<(&State, bool, Transform)> = Vec::new();
            for &target in blocks[1] {
                let target_seed = (target, state_of[&target].clone());
                for sigma in &assignments {
                    if let Some(candidate) = self._candidate(&states[0], &target_seed, sigma, &searches) {
                        let keeps_direction = self._keeps_direction(&states[0], &target_seed, sigma);
                        steps.push((state_of[&target], keeps_direction, candidate));
                    }
                }
            }

            // Plain steps are tried before mirrored steps, which also turn the block
            // over, such as between the up and down strokes of a meander. A mirrored step
            // can turn an edge over, so only a plain step must keep the edge's direction.
            let plain = steps
                .iter()
                .filter(|(_, keeps_direction, _)| *keeps_direction)
                .map(|(_, _, step)| (step, None));
            // A mirrored step that only the element it was built to reach checks is a
            // guess, so it is left until nothing else fits. A staircase traced once,
            // for example, also reads as a pair followed by that pair turned over.
            let guess = blocks.len() == 2 && blocks[1].len() == 1;
            let mirrored = steps
                .iter()
                .filter(|_| take_guesses || !guess)
                .flat_map(|(target, _, step)| {
                    self._reflections(target[0])
                        .into_iter()
                        .map(move |reflection| (step, Some(reflection)))
                });
            // A step can fit the selection by chance, such as a single element in an incomplete last block,
            // and then place nothing more. So a step is only taken if it places something past the
            // selection, and a guess only if it places a whole copy past it, not only the rest of a closed
            // loop's last block. A plain step that fits whole blocks, or a last block clipped by the edge of
            // the mesh, explains the selection if the pattern ends there, off the mesh or back round onto
            // the selection. No guess is taken after that, such as one that turns back at a grid's border.
            let whole = blocks[blocks.len() - 1].len() == size;
            let mut ended = false;
            for (step, reflection) in plain.chain(mirrored) {
                if guess && ended && reflection.is_some() {
                    break;
                }
                let Some(clipped) = self._blocks_match(&block_sets, step, reflection, &members, &states[0].1, size)
                else {
                    continue;
                };
                let (steps, ending) = self._extend(&blocks, step, reflection, &members, &states[0].1, size);
                let needed = if guess && reflection.is_some() {
                    (blocks.len() + 1) * size
                } else {
                    order.len() + 1
                };
                if steps.len() >= needed && (!closing || ending == Ending::Closed) {
                    return Some(steps);
                }
                ended |= (whole || clipped) && ending != Ending::Unfit && reflection.is_none();
            }
            *explained |= ended;
        }

        None
    }

    // Axes that reflect a node's links onto each other, each given as twice its angle from the heading.
    fn _reflections(&self, (node, heading, _): (usize, f64, Option<usize>)) -> Vec<f64> {
        let relative: Vec<f64> = self.slots[node].iter().map(|slot| slot.angle - heading).collect();
        let mut reflections: Vec<f64> = Vec::new();

        for (index, a) in relative.iter().enumerate() {
            for b in &relative[index..] {
                let reflection = wrap(a + b);
                if reflections
                    .iter()
                    .all(|other| wrap(other - reflection).abs() > ANGLE_EPSILON)
                {
                    reflections.push(reflection);
                }
            }
        }

        reflections
    }

    // Moves a block's first element one step on, and for a mirrored step, turns its frame over across the `reflection`
    // axis. The flag returned is whether the frame is now mirrored. Each node keeps the place of the node it came from,
    // even if the step swaps an edge's ends, so that the members' offsets still start from the same end of the edge.
    fn _advance(
        &self,
        anchor: &State,
        mirrored: bool,
        transform: &Transform,
        reflection: Option<f64>,
        walks: &mut Walks,
    ) -> Option<(State, bool)> {
        let mut next: State = vec![(NONE, 0.0, None); anchor.len()];
        for (index, movement) in transform.iter().enumerate() {
            next[movement.source] =
                self._replay(anchor[movement.source], &movement.program, mirrored, walks, (0, index))?;
        }
        let Some(reflection) = reflection else {
            return Some((next, mirrored));
        };
        let turn = if mirrored { -reflection } else { reflection };
        let turned = next
            .into_iter()
            .map(|(node, heading, arrival)| (node, wrap(heading + turn), arrival))
            .collect();

        Some((turned, !mirrored))
    }

    // Places a block's members by their offsets from its first element.
    fn _place(&self, anchor: &State, mirrored: bool, members: &[&Transform], walks: &mut Walks) -> Option<Vec<usize>> {
        members
            .iter()
            .enumerate()
            .map(|(index, offset)| {
                self._apply(anchor, offset, mirrored, walks, index + 1)
                    .map(|(element, _)| element)
            })
            .collect()
    }

    // Whether the step reproduces the blocks after the first, and if so, whether the incomplete
    // last block was clipped by the edge of the mesh, with some of its members off it.
    fn _blocks_match(
        &self,
        blocks: &[HashSet<usize>],
        transform: &Transform,
        reflection: Option<f64>,
        members: &[&Transform],
        anchor: &State,
        size: usize,
    ) -> Option<bool> {
        let mut anchor = anchor.clone();
        let mut mirrored = false;
        let mut walks = Walks::default();
        let mut clipped = false;

        for block in &blocks[1..] {
            (anchor, mirrored) = self._advance(&anchor, mirrored, transform, reflection, &mut walks)?;
            if block.len() < size {
                let images: Vec<usize> = members
                    .iter()
                    .enumerate()
                    .filter_map(|(index, offset)| {
                        self._apply(&anchor, offset, mirrored, &mut walks, index + 1)
                            .map(|(image, _)| image)
                    })
                    .collect();
                if !block.iter().all(|element| images.contains(element)) {
                    return None;
                }
                clipped = images.len() < members.len() && walks.off_mesh;
                continue;
            }

            // A complete block must be placed exactly, so the first member placed outside it rules the step out.
            let mut images = HashSet::new();
            for (index, offset) in members.iter().enumerate() {
                let (image, _) = self._apply(&anchor, offset, mirrored, &mut walks, index + 1)?;
                if !block.contains(&image) || !images.insert(image) {
                    return None;
                }
            }
        }

        Some(clipped)
    }

    // Places copies of the first block one step apart past the last complete seed block,
    // completing an incomplete last block first. It stops at the first copy that does
    // not fit or that overlaps an element already placed, and returns why it stopped.
    fn _extend(
        &self,
        blocks: &[&[usize]],
        transform: &Transform,
        reflection: Option<f64>,
        members: &[&Transform],
        anchor: &State,
        size: usize,
    ) -> (HashMap<usize, usize>, Ending) {
        let mut steps: HashMap<usize, usize> = blocks
            .iter()
            .flat_map(|block| block.iter().map(|&element| (element, 0)))
            .collect();
        let last_complete = blocks.iter().rposition(|block| block.len() == size).unwrap_or(0);
        let mut anchor = anchor.clone();
        let mut mirrored = false;
        let mut walks = Walks::default();

        for copy in 1.. {
            let stopped = |walks: &Walks| if walks.off_mesh { Ending::OffMesh } else { Ending::Unfit };
            let Some(next) = self._advance(&anchor, mirrored, transform, reflection, &mut walks) else {
                return (steps, stopped(&walks));
            };
            (anchor, mirrored) = next;
            let Some(placed) = self._place(&anchor, mirrored, members, &mut walks) else {
                return (steps, stopped(&walks));
            };

            if copy > last_complete {
                let own: HashSet<usize> = blocks
                    .get(copy)
                    .map(|b| b.iter().copied().collect())
                    .unwrap_or_default();
                let elements: HashSet<usize> = placed.iter().copied().collect();
                let overlaps = elements
                    .iter()
                    .any(|element| steps.contains_key(element) && !own.contains(element));
                if elements.len() != placed.len() || overlaps {
                    let closed = elements.iter().all(|element| steps.get(element) == Some(&0));
                    return (steps, if closed { Ending::Closed } else { Ending::Overlap });
                }
                for element in elements {
                    steps.entry(element).or_insert(copy - last_complete);
                }
            }
        }

        (steps, Ending::Unfit)
    }

    // Pairs each seed with its anchor nodes and a heading for each. An anchor takes the frame of the anchor of the
    // same shape nearest to the first seed, carried over and aligned to its own links. An anchor shaped like no
    // earlier one takes the first seed's frame, only carried over, since aligning to a node of another shape, such
    // as its mirror image, gives a meaningless rotation. With `Carried` framing, every frame is only carried over.
    // With `Cautious` framing, a frame is only carried over if no path of nodes of the same shape joins the two
    // anchors. Frames are carried through nodes shaped like the one they start from where possible, since crossing
    // a node of another shape turns them. A cylinder's cap ngon, for example, turns them by the arc crossed.
    fn _seed_states(&self, seeds: &[usize], framing: Framing) -> Vec<(usize, State)> {
        let rotation = |a: usize, heading_a: f64, b: usize, heading_b: f64| {
            if framing == Framing::Carried {
                0.0
            } else {
                self._align(a, heading_a, b, heading_b).0
            }
        };
        // `Checked` and `Unchecked` frames are also aligned past a single node of another shape,
        // such as round a disc's first ring, whose vertices alternate. The seeds check `Checked`
        // frames, and `Unchecked` frames are only read as a last resort or to check another reading.
        let fully = matches!(framing, Framing::Checked | Framing::Unchecked);
        let alike = if fully { Through::Nearly } else { Through::Alike };
        let anchors: Vec<Vec<usize>> = seeds.iter().map(|&seed| self._anchors(seed)).collect();
        let root = anchors[0][0];
        let targets: HashSet<usize> = anchors.iter().flatten().copied().collect();
        let parents = self._search(root, &targets, targets.len(), alike);
        let fallback = self._search(root, &targets, targets.len(), Through::Any);

        let mut transported: Vec<(usize, usize, f64)> = targets
            .iter()
            .filter_map(|&node| {
                let (nodes, links) = path(&parents, node).or_else(|| path(&fallback, node))?;
                Some((links.len(), node, self._transport(&nodes, &links, 0.0)))
            })
            .collect();
        transported.sort_by_key(|&(depth, node, _)| (depth, node));

        let mut frames: HashMap<usize, f64> = HashMap::new();
        let mut representatives: Vec<usize> = Vec::new();
        let mut searches: HashMap<usize, Parents> = HashMap::from([(root, parents)]);
        for (_, node, heading) in transported {
            let Some(reference) = representatives
                .iter()
                .copied()
                .find(|&other| self._congruent(other, node))
            else {
                representatives.push(node);
                frames.insert(node, heading);
                continue;
            };
            let reference_heading = frames[&reference];
            let parents = searches
                .entry(reference)
                .or_insert_with(|| self._search(reference, &targets, targets.len(), alike));
            // If only nodes of another shape join the two anchors, they may only be shaped alike, such as
            // vertices on two sides of a grid's border, and aligning them would read a turn into how they
            // happen to sit. So only `Checked` and `Unchecked` frames are aligned there, and never on a border.
            let Some((nodes, links)) = path(parents, node) else {
                let aligned = matches!(framing, Framing::Checked | Framing::Unchecked) && !self._open(node);
                let turn = if aligned {
                    rotation(reference, reference_heading, node, heading)
                } else {
                    0.0
                };
                frames.insert(node, wrap(heading + turn));
                continue;
            };
            // The frame is aligned at each node on the path that is shaped like the last node
            // aligned, so each correction stays small. A node whose links look alike after a half
            // or quarter turn, such as on a ring of quads, then cannot be read that far out,
            // however far round the ring the path goes. And a node bent a little further out of
            // shape at each step, such as on an irregular grid, is not compared with one far back.
            let mut heading = reference_heading;
            let mut last = (reference, reference_heading);
            for index in 1..nodes.len() {
                heading = self._transport(&nodes[index - 1..=index], &links[index - 1..index], heading);
                if index + 1 == nodes.len() || self._congruent(last.0, nodes[index]) {
                    heading = wrap(heading + rotation(last.0, last.1, nodes[index], heading));
                    last = (nodes[index], heading);
                }
            }
            frames.insert(node, heading);
        }

        seeds
            .iter()
            .zip(&anchors)
            .filter_map(|(&seed, nodes)| {
                let state: Option<State> = nodes
                    .iter()
                    .map(|&node| frames.get(&node).map(|&heading| (node, heading, None)))
                    .collect();
                state.map(|state| (seed, state))
            })
            .collect()
    }

    // An edge step must move the seed edge onto the other seed edge in the same direction relative
    // to the frame. Otherwise it is a rotation, such as between the two sides of a zigzag.
    fn _keeps_direction(&self, (a, state_a): &(usize, State), (b, state_b): &(usize, State), sigma: &[usize]) -> bool {
        if self.kind != Kind::Edge {
            return true;
        }

        sigma.iter().enumerate().all(|(role, &target)| {
            let (node_a, heading_a, _) = state_a[role];
            let (node_b, heading_b, _) = state_b[target];
            let offset_a = wrap(self._angle(node_a, *a) - heading_a);
            let offset_b = wrap(self._angle(node_b, *b) - heading_b);

            wrap(offset_a - offset_b).abs() <= SNAP_TOLERANCE
        })
    }

    fn _candidate(
        &self,
        (_, state_a): &(usize, State),
        (_, state_b): &(usize, State),
        sigma: &[usize],
        searches: &HashMap<usize, (Parents, Parents)>,
    ) -> Option<Transform> {
        let mut forward = Vec::new();

        for (role, &target) in sigma.iter().enumerate() {
            let (node_a, heading_a, _) = state_a[role];
            let (node_b, heading_b, _) = state_b[target];
            // A path round crowded faces replays the same way from each
            // copy, even if it is longer than a path through them.
            let (uncrowded, any) = searches.get(&node_a)?;
            let (nodes, links) = path(uncrowded, node_b).or_else(|| path(any, node_b))?;
            forward.push(Move {
                source: role,
                program: self._program(&nodes, &links, heading_a, heading_b),
                target,
            });
        }

        Some(forward)
    }
}

fn wrap(angle: f64) -> f64 {
    (angle + PI).rem_euclid(TAU) - PI
}

fn other_vert(edge: [usize; 2], vert: usize) -> usize {
    if edge[0] == vert { edge[1] } else { edge[0] }
}

fn perpendicular(normal: [f64; 3]) -> [f64; 3] {
    let axis = if normal[0].abs() < MAX_AXIS_ALIGNMENT {
        [1.0, 0.0, 0.0]
    } else {
        [0.0, 1.0, 0.0]
    };

    vector_normalize(vector_cross(normal, axis)).unwrap_or([1.0, 0.0, 0.0])
}

// Angles of each link in the plane perpendicular to `normal`, measured from the first link. `corners` gives
// the faces round a vertex as the link each leaves along, the link it arrives along, and its side count.
fn tangent_slots(normal: [f64; 3], entries: &[(usize, usize, [f64; 3])], corners: &[[usize; 3]]) -> Vec<Slot> {
    let normal = vector_normalize(normal).unwrap_or([0.0, 0.0, 1.0]);
    let x = entries
        .iter()
        .find_map(|&(_, _, direction)| {
            vector_normalize(vector_subtract(
                direction,
                vector_scale(normal, vector_dot(direction, normal)),
            ))
        })
        .unwrap_or_else(|| perpendicular(normal));
    let y = vector_cross(normal, x);

    let mut slots: Vec<Slot> = entries
        .iter()
        .map(|&(neighbour, link, direction)| Slot {
            neighbour,
            link,
            angle: vector_dot(direction, y).atan2(vector_dot(direction, x)),
            log_length: vector_length(direction).max(MIN_LINK_LENGTH).ln(),
            rank: 0,
            gap: 0,
        })
        .collect();
    let mut order: Vec<usize> = (0..slots.len()).collect();
    order.sort_by(|&a, &b| slots[a].angle.total_cmp(&slots[b].angle));
    for (rank, &index) in order.iter().enumerate() {
        slots[index].rank = rank;
    }

    // A face wound anticlockwise round `normal` fills the gap from the link it leaves the vertex along to the link
    // it arrives along. This tells apart the two gaps of a vertex with only two links, such as a grid's corner.
    for (position, &index) in order.iter().enumerate() {
        let joined = [slots[index].link, slots[order[(position + 1) % order.len()]].link];
        slots[index].gap = corners
            .iter()
            .find(|&&[after, before, _]| joined == [after, before])
            .map_or(0, |corner| corner[2]);
    }

    slots
}

// A vertex with no faces gets a normal from its edges, turned to agree with
// its neighbours' normals, so that turns along a wire keep the same sign.
fn vertex_normals(
    vert_positions: &[[f64; 3]],
    vert_normals: &[[f64; 3]],
    vert_edges: &[Vec<usize>],
    edge_verts: &[[usize; 2]],
    vert_face_counts: &[usize],
) -> Vec<[f64; 3]> {
    let count = vert_positions.len();
    let mut normals: Vec<Option<[f64; 3]>> = (0..count)
        .map(|vert| (vert_face_counts[vert] > 0).then_some(vert_normals[vert]))
        .collect();

    let edge_normals: Vec<Option<[f64; 3]>> = (0..count)
        .map(|vert| {
            if normals[vert].is_some() {
                return None;
            }
            let directions: Vec<[f64; 3]> = vert_edges[vert]
                .iter()
                .filter_map(|&edge| {
                    let other = other_vert(edge_verts[edge], vert);
                    vector_normalize(vector_subtract(vert_positions[other], vert_positions[vert]))
                })
                .collect();
            let mut best = vector_zero();
            for first in 0..directions.len() {
                for second in first + 1..directions.len() {
                    let cross = vector_cross(directions[first], directions[second]);
                    if vector_length(cross) > vector_length(best) {
                        best = cross;
                    }
                }
            }

            if vector_length(best) > MIN_NORMAL_LENGTH {
                vector_normalize(best)
            } else {
                None
            }
        })
        .collect();

    let order: Vec<usize> = (0..count)
        .filter(|&vert| normals[vert].is_some())
        .chain(0..count)
        .collect();
    for start in order {
        if normals[start].is_none() {
            normals[start] = Some(edge_normals[start].unwrap_or([0.0, 0.0, 1.0]));
        }
        let mut queue = VecDeque::from([start]);
        while let Some(vert) = queue.pop_front() {
            let parent = normals[vert].unwrap_or([0.0, 0.0, 1.0]);
            for &edge in &vert_edges[vert] {
                let other = other_vert(edge_verts[edge], vert);
                if normals[other].is_some() {
                    continue;
                }
                let normal = match edge_normals[other] {
                    Some(edge_normal) if vector_dot(edge_normal, parent) >= 0.0 => edge_normal,
                    Some(edge_normal) => vector_scale(edge_normal, -1.0),
                    None => {
                        let direction = vector_normalize(vector_subtract(vert_positions[other], vert_positions[vert]))
                            .unwrap_or(vector_zero());
                        vector_subtract(parent, vector_scale(direction, vector_dot(parent, direction)))
                    }
                };
                normals[other] = Some(normal);
                queue.push_back(other);
            }
        }
    }

    normals
        .into_iter()
        .map(|normal| normal.unwrap_or([0.0, 0.0, 1.0]))
        .collect()
}

fn path(parents: &Parents, to: usize) -> Option<(Vec<usize>, Vec<usize>)> {
    let mut nodes = vec![to];
    let mut links = Vec::new();
    let mut current = *parents.get(&to)?;

    while current.0 != NONE {
        nodes.push(current.0);
        links.push(current.1);
        current = parents[&current.0];
    }
    nodes.reverse();
    links.reverse();

    Some((nodes, links))
}
