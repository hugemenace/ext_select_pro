# Select Pro

Every selection tool in one menu, with smart predictions

## Requirements

- Blender 4.5 LTS or newer.
- Windows (x64), macOS (Apple silicon, Intel) or Linux (x64).

## Installation

### From the Huge Menace Extension Repository

This is the recommended way to install, because Blender then keeps Select Pro up to date.

1. In Blender, open **Edit › Preferences › Get Extensions**.
2. Open the **Repositories** menu, choose **+**, then **Add Remote Repository**.
3. Enter this URL, turn on **Check for Updates on Startup**, and choose **Create**:

   ```
   https://extensions.hugemenace.co/index.json
   ```

4. Search for **Select Pro** and choose **Install**.

[Select Pro's page](https://extensions.hugemenace.co/select-pro) has the same steps, and [extensions.hugemenace.co](https://extensions.hugemenace.co) lists every Huge Menace extension.

### Offline, from GitHub Releases

1. Download `select_pro-<version>-<platform>.zip` for your platform from the [latest release](https://github.com/hugemenace/ext_select_pro/releases/latest), or from [Select Pro's page](https://extensions.hugemenace.co/select-pro).
2. In Blender, open **Edit › Preferences › Get Extensions**, open the menu beside **Repositories**, and choose **Install from Disk**.
3. Select the zip you downloaded.

Blender doesn't update an extension installed from disk. Install the next release the same way, or switch to the extension repository.

### Your Settings

Select Pro saves its preferences to `select_pro_preferences.json` in Blender's config folder, and restores them when it is installed again. Settings carry over when you reinstall, update, or move between the two install methods. The same file holds your list of custom prediction files.

## Using It

The full documentation is at [extensions.hugemenace.co/select-pro/docs](https://extensions.hugemenace.co/select-pro/docs).

## Reporting Issues

Report bugs and request features on the [issue tracker](https://github.com/hugemenace/ext_select_pro/issues). For a bug, include your Blender version, operating system and the steps that cause it.

## Development

```
git clone --recursive https://github.com/hugemenace/ext_select_pro.git
cd ext_select_pro
python tooling/bootstrap.py
python tooling/bootstrap.py --hook
python tooling/check.py
```

- `--recursive` checks out the submodules: `tooling/`, the shared tooling, and `common/`, the shared extension code. In a clone made without it, run `git submodule update --init`.
- `bootstrap.py` needs Python 3.14, the version CI uses. It creates `.venv` with the development dependencies. Then `--hook` installs git hooks that check the formatting of the staged files and the commit message before each commit.
- `check.py` runs every check a release needs. The smoke test needs `BLENDER_MIN` and `BLENDER_LATEST` set to Blender 4.5.0 and the latest release. Leave it out with `--skip smoke`.

Building the native module needs rustup, which installs the Rust release that `rust-toolchain.toml` pins, and `python tooling/build_native.py` builds it for this machine.

To try your changes in Blender, link the repository into Blender's `extensions/user_default/` folder as `select_pro`, then enable it in **Preferences › Add-ons**.

## Contributing

Contributions are welcome. Before changing code, read [AGENTS.md](AGENTS.md) for how this repository fits together, and [tooling/agents/conventions.md](https://github.com/hugemenace/ext_tooling/blob/main/agents/conventions.md) for the style, naming and commit conventions every Huge Menace repository follows. Both apply to people and coding agents alike.

- Open an issue to discuss anything large before starting on it.
- Keep each pull request to one change. Its title is a conventional commit, such as `fix: keep the selection after undo`.

## Supporting Huge Menace

Select Pro is free and open source. If it saves you time, you can support its development on [Patreon](https://www.patreon.com/hugemenace).

## License

Select Pro is free software, licensed under the GNU General Public License, version 3 or later. See [LICENSE](LICENSE) and [gpl-3.0.txt](gpl-3.0.txt).
