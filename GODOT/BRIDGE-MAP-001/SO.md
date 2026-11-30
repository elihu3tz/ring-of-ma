# SO terrain 9
Read-only projection from an authorized fresh bare fetch of Alefbet.
Select exactly the nine named keeps; -002 and -003 remain Git objects, not separate terrain cells.
A note can be native refs/notes or legacy refs/heads/notes. T requires the note blob to equal the root .gitkeep blob; F means a note exists but no root match; U means no note on the keep. This is stricter than gen.mjs (any matching tree blob).
The source Git snapshot is the content of terrain.tsv, not live presence. No ref mutation by the adapter.

From this project directory:
```sh
rustc --edition=2021 --test so.rs -o /tmp/ma-so-test
/tmp/ma-so-test
rustc --edition=2021 so.rs -o /tmp/ma-so
/tmp/ma-so /path/to/fresh-bare-repo > terrain.tsv
python3 so_model.py terrain.tsv
godot --headless --path . --script so_smoke.gd
godot --headless --path . --quit-after 3
```
Before running, the bare snapshot must have the keep refs and both note namespaces fetched successfully. A missing note in an incomplete snapshot cannot prove U in the remote.
