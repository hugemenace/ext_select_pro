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
mod face_direction;
mod face_islands;
mod face_surface;
mod grow_shrink;
mod predict;
mod quad_loop;
#[cfg(test)]
mod test_meshes;
mod vector;
mod vertex_proximity;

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
    module.add_class::<face_surface::FaceSurface>()?;
    module.add_class::<vertex_proximity::VertexProximity>()?;
    module.add_class::<face_direction::FaceDirection>()?;
    module.add_class::<predict::obj_analysis::ObjectAnalyser>()?;
    module.add_function(wrap_pyfunction!(predict::obj_analysis::strip_common_affixes, module)?)?;
    module.add_function(wrap_pyfunction!(predict::obj_analysis::levenshtein_distance, module)?)?;
    module.add_class::<predict::mesh_analysis::EditMeshAnalyser>()?;
    module.add_class::<predict::curve_analysis::EditCurveAnalyser>()?;
    module.add_class::<predict::bone_analysis::EditArmatureAnalyser>()?;
    module.add_class::<predict::bone_analysis::PoseArmatureAnalyser>()?;
    Ok(())
}
