# legacy/

This folder holds earlier experiments and prototypes from while I was building
GridWatch AU. **None of this is part of the final submitted program.**

The real, submitted app is the simple terminal version in `src/gridwatch/`. See
the main [README.md](../README.md) and
[docs/DEVELOPMENT_LOG.md](../docs/DEVELOPMENT_LOG.md) for the full story of why
the project was simplified.

I kept these files instead of deleting them so the development history and the
ideas I explored are still visible.

## What's in here

| Folder              | What it was                                                        |
| ------------------- | ------------------------------------------------------------------ |
| `flask_web/`        | An early attempt at a Flask web dashboard.                         |
| `old_architecture/` | The old layered code (data sources, storage classes, viz, etc.).  |
| `old_tests/`        | Tests written for the advanced features that were removed.         |
| `old_docs/`         | Old architecture notes.                                            |
| `old_deploy/`       | `Dockerfile` and `.dockerignore` from the bigger version.          |
| `old_config/`       | An old pre-commit config used during the advanced phase.           |
| `old_outputs/`      | Generated chart images from the old visualisation code.            |
| `old_data/`         | A large generated data file from the old ingestion experiments.    |

These show directions I tried earlier and could explore again in the future, but
the final app deliberately does **not** use any of them directly.

**One exception:** the idea of fetching real data from the OpenElectricity API
(originally in `old_architecture/gridwatch/adapters/openelectricity.py`) was
worth keeping. I rewrote it as a single, much simpler module, `src/gridwatch/api.py`,
which is part of the final app. The old multi-file version stays here for
reference.
