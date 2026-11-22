# Select Pro

Every selection tool in one menu, with smart predictions, for Blender. Select Pro works in seven modes: object, edit mesh, edit curve, edit armature, edit lattice, the UV Editor, and pose. In each one it adds:

- **a menu on A**, or a pie menu if the preference is on, which lists Blender's selection operators and Select Pro's own, and predicts which of them fit the current selection;
- **its own selection tools**, most of them for meshes, such as contiguous edge paths, similar quad loops, face surfaces and element patterns;
- **double-click operators**, a choice per mode and select mode of what a double click on an element runs;
- **saved selections**, which are kept in the `.blend` file and recalled on their own or combined with the current selection.

The predictions and most of the edit mesh tools run in a Rust native module. Python reads from Blender, passes the data to the module, and writes the results back.

The shared conventions in `tooling/agents/conventions.md` apply here too. Read them before changing anything:

@tooling/agents/conventions.md


## Layout

```
ext_select_pro/
├── __init__.py               METADATA and HOST, then the common.bootstrap call
├── blender_manifest.toml
├── ext.toml                  year, crate, platforms and the files the zip includes
├── modules/
│   ├── native/               the Rust crate, the typed stubs for its module, and the loader for its binary
│   ├── predict/              the predictors, building the table, and the custom files' names, paths and renames
│   ├── config/               the operator table, one file per mode, the keymap table, each setting's label, description
│   │                         and default, and constants several modules use
│   ├── preferences/          SelectProPreferences, its General, Pie Menu, Double Click, Keymap and About tabs, and
│   │                         `prediction_settings`
│   ├── properties/           the scene, object and window manager properties, and the saved selection migration
│   ├── lib/                  the poll bundles only Select Pro uses
│   ├── core/                 the operator base, the modal bases and the double-click base
│   ├── object/ … pose/       one group per mode, each with its double-click dispatcher and its own operators
│   ├── general/              shared operators: saved selections, the selection toggle, resetting remembered settings
│   ├── ui/                   the menus, the pie menu, the sidebar panels and the context menu entries
│   └── postload/             the keymap
├── tests/                    pytest, including the Blender tests
├── common/                   ← ext_common (submodule)
└── tooling/                  ← ext_tooling (submodule, never shipped)
```

The mode groups are `object`, `edit_mesh`, `edit_curve`, `edit_armature`, `edit_lattice`, `edit_uv` and `pose`. They, `general` and `ui` keep the default `ORDER` of 0.

`predict` has an `ORDER` of -78, between `native` and `config`, which is not on the conventions' scale. The preferences build the pie slots' enum items from the operator table when their class is defined, and the operator table is built with `predict`'s functions. So `predict` and `config` load before `preferences`.

The crate, in `modules/native/`:

```
modules/native/src/
├── lib.rs                    the Python module: its classes and functions, and `common::register` for the analysers
├── <tool>.rs                 one file per selection tool, such as contiguous_path.rs and face_surface.rs
├── similar_element.rs        the element graph and patch search the three similar element finders share
├── vector.rs                 vector maths
└── test_meshes.rs            test meshes, for the crate's tests only
```

The analysers and Blender's quad loop step are in `common/crate`, which the crate depends on by path. See `common`'s `AGENTS.md`.


## Rules for This Repository

- **Generic code goes in `common`.** Polls, mesh, edge, UV, bone and curve helpers, object caches and keymaps live there. `lib` keeps only the poll bundles for the native module, saved selections, the selection toggle and the custom prediction file.
- **The operator table is the one list of operators.** The mode menus, the pie slots, the predictions, the custom prediction files and the sidebar's operator panel all read their entries from `config.operator_table.OPERATORS`. A mode menu lists table entries, not idnames of its own.
- **Every tool is in its mode's submenu.** The mode submenus are the only place to find a tool while the predictions are off, skipped or failed, so each of Select Pro's own operators has an entry in its mode's submenu or a menu inside it. `tests/test_blender_mode_menus.py` checks this in every mode and select mode. Operators that are only used internally or marked `INTERNAL` are the exception, such as Smart Edge Select, which a double click runs to pick the tool for the edge.
- **The operator table is written for Blender 5.0.** Each `config/operator_table_<mode>.py` holds the mode's entries and its version patches. A patch for an earlier version applies to every version before it, and one for a later version to every version after it, so each change is patched once, at the version nearest to 5.0. A patch for a version before 4.5 never applies, since 4.5.0 is the minimum.
- **Analysis happens in Rust.** A predictor in `predict/predictor_<mode>.py` only reads data from Blender and passes it to its Rust analyser through the analyser's `set_*` methods. The edit mesh predictor reads through `common.predict_edit_mesh`, which Huge Menace's other extensions share. Only the mode tokens and the prediction state tokens, in `GLOBAL`, are added in Python, by `common.predict_engine`.
- **A new token** is added to `common`, in `predict_tokens.py` and the analyser in `common/crate` that produces it. Add a test of the analyser to `common`'s `tests/test_analyse_<mode>.py`. `tests/test_tokens.py` checks that every token Select Pro's modules name, and every renamed token, is defined.
- **A group never imports a later group when it loads.** Importing any module of a group runs that group's discovery, which imports every module in the group before the group's turn to load. Where an earlier group needs the preferences, it imports them inside a function, with a comment, as `config/keymap.py` does.
- **Remembered settings.** An operator declares its settings in `_properties`, and `core.register_operator` adds them as properties. A setting marked `pinned` is also added to `window_manager.select_pro`. If `remember_double_click_operator_settings` is on, a double-click run starts from the settings of the last one.
- **The stubs follow the Rust API.** `modules/native/__init__.py` declares every class and function the module exports. `tests/test_native_module.py` checks that the stubs and the binary agree on each export, each class member, and the parameters of each constructor, method and function, in order.
- **Every operator idname, menu, panel and property name is permanent.** See Compatibility in the conventions. Select Pro also stores these names, so they are permanent too:
  - `scene.select_pro`, `object.select_pro` and `window_manager.select_pro`, and every property under them;
  - the `select_pro_selection_<slot>` mesh attribute, which holds a saved edit mesh selection;
  - each mode, operator set and variant key in the operator table, which the pie slot preferences and custom prediction files store. The sets of Select Pro's own operators keep the `SP_` prefix that earlier versions gave them, such as `SP_SMART_SELECT_TOGGLE`, because renaming them would reset users' pie slots and stop their custom prediction files from matching;
  - each token string, and each field of an operator table entry, such as `params` and `match_tokens`, which custom prediction files store. A renamed token needs an entry in `RENAMED_TOKENS` in `predict/predictions_config_file.py`, which maps the earlier name when a custom file is merged, as `RENAMED_OPERATORS` does for idnames;
  - `select_pro_custom_predictions.json`, which Generate Custom Config writes, and the `filepaths` section of `select_pro_preferences.json`, which holds the list of custom prediction files.


## Adding a Mode

A mode touches many files outside its own group. Search the code for an existing mode, such as `EDIT_LATTICE`, and add the new mode beside it in each place:

- **Its group,** `modules/<mode>/`, with a `double_click_dispatch.py` and the mode's own operators.
- **`config`:** `operator_table_<mode>.py`, added to `BASE_OPERATORS` and `MODE_PATCHES` in `operator_table.py`; a `Mode` and a double-click row in `keymap.py`.
- **`config`, for the preferences:** the mode's double-click items, `Choice` and `DoubleClickMode` in `double_click.py`, and its `PieMode` in `pie_menu.py`, from which the pie slot preferences are built.
- **`preferences`:** the mode's double-click preferences in `preferences.py`. The Double Click and Pie Menu tabs draw every mode in `config`'s tables.
- **`ui`:** `<mode>_menu.py`, an entry in `predict_menu.py`'s `mode_config`, and a prefix in `pie_menu.py`'s `MODE_SLOT_PREFIXES`. Add a group to `operator_panel.py` if the mode has Select Pro operators to list there.
- **`predict`:** `predictor_<mode>.py`, with its analyser declared in the stubs; and the mode's limit in `prediction_settings` in `preferences/predictions.py`.
- **`common`:** the engine knows each mode's `GLOBAL` token, data-blocks, data and element count, in `predict_tokens`, `predict_cache` and `predict_engine`, and the mode's analyser is in `common/crate`, added to the module by `register`. A new mode needs them there first.
- **Saved selections and the selection toggle,** if the mode supports them: `config/saved_selections.py`, `lib/polling.py`, and the mode's branches in `general/save_selection.py`, `recall_selection.py` and `smart_select_toggle.py`.

Then update the poll and registration snapshots, and check that the Blender tests that loop over every mode include it.


## Testing

- **pytest without Blender** loads the native module with `tooling.lib.native.load_binary`, so build it first with `build_native.py`. These tests cover the element pattern finder, the native module's stubs and the tokens Select Pro names. The analysers' own tests are in `common`. `tests/module_files.py` loads a module without its packages' `__init__`, which imports `bpy`.
- **The Blender tests** (`tests/test_blender_*.py`) zip the working tree as `package.py` would, install it into a throwaway profile on each of `BLENDER_MIN` and `BLENDER_LATEST`, and run each test's script in a background Blender, through `ext_tooling`'s harness (see the conventions). Select Pro's own helpers, such as `grid`, `armature` and `select`, are in `tests/select_pro_scenes.py`. The Blender tests run Select Pro's operators in their modes, and also cover every double-click choice, the predictions, custom prediction files, saved selections and their migration, the preferences, the caches and every menu, panel and tab. They skip if neither variable is set.
- **Snapshots.** `tests/snapshots/polls.json` holds every operator's poll message in each tested state. `registration-<version>.json` holds everything Select Pro registers, one file per Blender minor version, because the pie slot items follow the operator table's version patches. `predictions-<version>.json` holds the tokens, the main menu and the pie menu drawn in each tested state, also one file per Blender minor version, because the predictions come from the operator table. A new Blender version needs its own files. If a change is intended, rewrite them with `EXT_UPDATE_SNAPSHOTS=1` and check the diff.
- **Rust** runs through `check.py`'s `rust` check.
- **The radial tools** (Select Element Pattern, Grow/Shrink Selection, Parent/Child, Select Similar Faces by Direction and Select Vertices by Proximity) are driven through their events in `tests/test_blender_modal.py`, with their drawing recorded. Each must end with the selection that running it with its final settings gives, and a cancel must restore the starting selection.
- **Checked by hand** in a running Blender: Select Edge Boundary; what the modal tools look like, with their header text and keys; double clicks with the mouse; and the pie menu.


## How the Modules Fit Together

### Predictions

- **The menus.** `ui/predict_menu.py` and `ui/pie_menu.py` are the menus on A. The predict menu draws the pinned items, the predictions, then the mode's submenus, and the Manage Selections and Options menus. A pie slot holds an operator table entry, a menu, or an inline list of predictions, as the pie slot preferences choose.
- **Tokens.** Drawing the predict menu, or a pie slot that lists predictions, runs the mode's predictor if the mode's cached tokens are stale. The predictor passes the mode's data to its Rust analyser, which returns tokens such as `SELECTION::SINGLE` or `MESH::HAS_EDGE_SEAMS`. `common.predict_engine` adds the `GLOBAL` tokens for the mode and select mode.
- **Matching.** Each operator table entry has `match_tokens`, a list in which each item is a token, or a tuple of tokens that must all be present. An entry that any item matches is a prediction. Predictions are sorted by their `score`, highest first.
- **The engine.** The predict menu subclasses `common.predict_menus.PredictMenuBase`, and the cache, the heavy-scene limits and the matching are `common`'s. See the Predictions section of `common`'s `AGENTS.md`. Select Pro passes its preferences to the engine through `prediction_settings` in `preferences/predictions.py`, and its predictors subclass `predict.predictor_base.NativePredictorBase`, which is only available if the native module loaded.
- **Heavy scenes.** Each mode has a limit on its element count, such as the elements of the edited mesh or the objects in the view layer. With automatic prediction skipping on, a mode only gets a limit once a prediction run takes longer than the preference allows. Above the limit, the predictions are skipped. Reset Prediction Cache clears the automatic limits.

### The Operator Table

- **Entries** are made with `common.predict_tables.make_operator_entry`: the operator, its label, icon, score and properties, its prediction text, its `match_tokens`, and whether it is invoked and offered in the pie slots. Entries are grouped by mode, then by operator set, then by variant.
- **Building.** `config/operator_table.py` applies the version patches for the running Blender, then merges the custom prediction files.
- **Custom prediction files** are JSON copies of the table. Generate Custom Config writes one, and the sidebar's Config panel lists the files to load, in the `filepaths` section of the preferences file. A file's entries change or add to the table's, and a file that fails verification is skipped. Idnames and token names from earlier versions are mapped to the current ones when a file is merged, through the rename maps in `predict/predictions_config_file.py`. Reload Predictions reloads the scripts so the table is built again.

### Operators

- **`core.SelectProOperatorBase`** is the base of Select Pro's own operators. Its `invoke` restores the remembered settings on a double-click run, then runs `execute`. It keeps the operator running until the next event, so that the Adjust Last Operation panel stays after a double-click run.
- **The modal tools** subclass `core.SelectProModalBase`, which sets the header and status bar text, and handles the setting keys, confirm and cancel. `SelectProRadialModalBase` changes a value as the mouse moves towards or away from the selection's centre, and draws a dashed line between them. `SelectProMeshElementPreviewModalBase` draws a preview of edges in the viewport.
- **Caches.** Nine edit mesh tools keep what they build from a mesh in a `common.caches.ObjectCache`, which is dropped when the object's geometry changes.
- **Double clicks.** The keymap binds a double click in each mode to `<mode>.select_pro_double_click`, the dispatcher in the mode's group. Each dispatcher subclasses `core.SelectProDoubleClickBase` and only picks the mode's `Choice`, by the mesh select mode or UV select mode where they have their own. The base reads that preference and runs its item from `config/double_click.py`, which holds each option's label, operator, properties, whether it is invoked, and the undo step pushed after Blender's own operators. Select Pro's own operators are invoked with `invoked_via_double_click`.

### Saved Selections

- **Storage.** A selection saved in object mode belongs to the scene, and one saved in an edit mode or pose mode belongs to the active object. Edit mesh selections are stored as the `select_pro_selection_<slot>` attribute on the select mode's domain. The other modes store the names or indices of the selected items.
- **Recall** replaces the current selection, or combines it with the saved one as a union, a difference either way, or an intersection. An edit mesh selection can only be recalled in the select mode it was saved in.
- **Migration.** Earlier versions stored saved selections under other names. `properties/saved_selection_migration.py` moves them on file load, and for the file that is open when Select Pro registers.

### Preferences and the Keymap

- **Settings.** Each setting's label, description and default are a record in `config`: `Toggle`, `Limit`, `Amount` or `Choice` from `common.preferences`, or the prediction settings in `common.predict_preferences`. The pie slot preferences are built from `config/pie_menu.py`'s `MODES` when `preferences` registers. The tabs draw their sections of settings with `common.ui.draw_settings`.
- **The preference store** saves every preference to `select_pro_preferences.json`. It reads the `pie_slots` and `double_click` sections that earlier versions wrote, so their settings carry over.
- **The keymap** is `config/keymap.py`'s binding table, registered by `postload`. The menu, the pie menu and each mode's double-click bindings are switched on and off by their preferences, through `common.keymaps.refresh()`. The menu and pie menu bindings open them through `wm.select_pro_call_menu`, whose `pie` setting picks `wm.call_menu_pie`.
- **Usage stats.** `wm.select_pro_call_menu`, a subclass of `common.menus.CallMenuBase`, opts out of being counted and counts the menu it opens with `common.usage_stats.count_menu`. `SelectProPreferences` inherits `UsageStatsPreferences`, which adds the setting to the About tab.
- **Preferences that need a reload,** such as the sidebar panels and the context menu entries, are read when their module registers.
