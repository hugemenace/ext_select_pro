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

mod contiguous_path;
mod edge_similar_element;
mod edge_similar_quad_loops;
mod element_pattern;
mod face_direction;
mod face_islands;
mod face_similar_element;
mod face_surface;
mod grow_shrink;
mod predict;
mod quad_loop;
mod similar_element;
#[cfg(test)]
mod test_meshes;
mod uv_island_shape;
mod vector;
mod vertex_proximity;
mod vertex_similar_element;

#[pyfunction]
fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(version, module)?)?;
    module.add_class::<contiguous_path::ContiguousEdgeMesh>()?;
    module.add_class::<grow_shrink::MeshTopology>()?;
    module.add_class::<face_islands::FaceIslands>()?;
    module.add_class::<face_similar_element::FaceSimilarElement>()?;
    module.add_class::<edge_similar_element::EdgeSimilarElement>()?;
    module.add_class::<face_surface::FaceSurface>()?;
    module.add_class::<vertex_proximity::VertexProximity>()?;
    module.add_class::<face_direction::FaceDirection>()?;
    module.add_class::<vertex_similar_element::VertexSimilarElement>()?;
    module.add_class::<uv_island_shape::UvIslandShape>()?;
    module.add_class::<edge_similar_quad_loops::EdgeSimilarQuadLoops>()?;
    module.add_class::<element_pattern::ElementPattern>()?;
    module.add_class::<predict::obj_analysis::ObjectAnalyser>()?;
    module.add_function(wrap_pyfunction!(predict::obj_analysis::strip_common_affixes, module)?)?;
    module.add_function(wrap_pyfunction!(predict::obj_analysis::levenshtein_distance, module)?)?;
    module.add_class::<predict::mesh_analysis::EditMeshAnalyser>()?;
    module.add_class::<predict::curve_analysis::EditCurveAnalyser>()?;
    module.add_class::<predict::bone_analysis::EditArmatureAnalyser>()?;
    module.add_class::<predict::bone_analysis::PoseArmatureAnalyser>()?;
    module.add_class::<predict::lattice_analysis::EditLatticeAnalyser>()?;
    module.add_class::<predict::uv_analysis::EditUvAnalyser>()?;
    Ok(())
}
