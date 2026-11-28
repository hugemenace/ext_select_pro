# Changelog

## 2.3.0 — 2026-11-28

### Features

- Use US spelling throughout the interface

### Bug Fixes

- Correct the double-click tooltips that repeated a word
- Add element pattern and select along axis to the relevant static mode menus
- Keep the fields a custom prediction file leaves out, and give new entries their defaults

## 2.2.0 — 2026-11-21

### Features

- Reorganise the preferences into labelled sections, with the double-click tools in their own tab
- Tell the user to restart Blender if the native module did not load
- Show the double-click operators as Double-Click Tool in Blender's keymap editor

### Bug Fixes

- Only show the system console button on Windows
- Fix mirrored object predictions
- Handle disabled predictions in the pie menu
- Select the full edge boundary when run without a 3D view, and cancel without an active edge
- Show the real error when a double click fails unexpectedly
- Hide the config panel's operators from Blender's search

## 2.1.1 — 2026-11-05

Maintenance release.

## 2.1.0 — 2026-11-03

### Features

- Open the menu and pie menu on A through Select Pro's own operator, which resets any changes made to those keymap entries

### Bug Fixes

- Stop the radial and preview tools failing when a theme preset other than the default is loaded

## 2.0.1 — 2026-10-24

### Bug Fixes

- Load only one copy when the add-on is installed from two repositories

## 2.0.0 — 2026-10-23

### Features

- Add the select menu and pie menu for object mode, with predictions, double-click dispatch, and select hierarchy, similar size and similar name
- Add edit mesh mode support, with select contiguous edge path, edge boundary, similar connected edges, face surface, similar face islands and vertices by proximity
- Add custom predictions and their configuration panel in the sidebar
- Add prediction and double-click support for edit curve mode
- Add prediction and double-click support for edit armature and pose modes
- Add select similar faces by direction and interactive grow/shrink selection
- Add the ability to save and recall selections across all supported modes
- Add select similar element and flood fill select for meshes, and select parent/child for bones
- Add select collection, select constraint target and select modifier object
- Add edit lattice mode support, with select along axis
- Add edit UV mode support, with select similar island shape
- Add select similar edge loops and select element pattern
