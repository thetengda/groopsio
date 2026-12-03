# AGENTS.md

## Scope and architecture

- Read this file and any applicable nested `AGENTS.md` before working in this checkout. Check the current branch and working tree with `git status --short --branch`; preserve unrelated work.
- groopsio is a Python/NumPy binding to selected GROOPS C++ code (GPL-3.0). It is a library, not a service or a GNSS solver.
- `groopsio/io.py` is the public GROOPS file I/O layer. `groopsio/__init__.py` re-exports the legacy I/O API and `GROOPSError`. Preserve existing signatures, array layouts and units when adding features.
- `groopsio/models.py` is the experimental standalone model API on the model development branch. Native model code lives in `src/groopsModels.h`; native I/O lives in `src/groopsio.h`. `src/groopsio.cpp` registers both in the same extension, `groopsiobase`. Read the relevant entry points before changing either interface.
- Keep product selection and availability, preprocessing and quality control, observation combinations, and estimation in Aster or the caller. Reuse GROOPS model primitives here without starting its batch GNSS estimator. Keep model additions separate from the public I/O interface.

## Build and verify

- Read `README.md` for source installation, then `setup.py`, `CMakeLists.txt` and `sources.list` when changing packaging or native dependencies. `setup.py` invokes CMake (3.16+) with the interpreter-specific extension filename. Native builds need a C++17/Fortran toolchain, Python development files and NumPy, Expat, and BLAS/LAPACK. Enable zlib for gzip I/O and its regression test.
- Set `GROOPS_SOURCE_DIR` to the external GROOPS checkout's **source directory**. The fork's compatibility and model changes target GROOPS `9323549`; verify the checkout before diagnosing build errors or porting to a different revision. Update `sources.list` only when a binding needs another upstream translation unit.
- On Windows, `setup.py` selects MinGW Makefiles. A direct CMake build using MinGW C++/Fortran and Ninja has also been verified. Rebuild a configured tree with `cmake --build <build-dir>`. In a direct Windows build, `EXTENSION_LIBRARY_NAME` must include the correct CPython ABI suffix and `.pyd`. If runtime DLLs are not discoverable, register the toolchain's DLL directory with `os.add_dll_directory()` before importing; keep its handle alive while running.
- Run `python -m unittest discover -s tests` from the root with the **rebuilt** extension importable on the model branch. Check `python -c "import groopsiobase; print(groopsiobase.__file__)"` in the same runtime to avoid testing a stale installed wheel. The current suite uses synthetic files and covers Earth rotation, orbit/clock interpolation and a gzip I/O round trip.
- For packaging changes, install the produced wheel into a clean environment and verify imports and tests outside the checkout. A successful build-tree import does not verify wheel contents or runtime DLL deployment. Do not stage wheels, native binaries, build outputs, or local test data.

## Coding and model conventions

- Follow explicit repository rules first; otherwise use Google Python Style for new or changed Python, including comments and docstrings. Use a short summary and the applicable `Args:`, `Returns:`, and `Raises:` sections when they clarify the API. Preserve public I/O names for compatibility and use `snake_case` for new Python functions. Match nearby C++ binding conventions and check object ownership and exception translation across the Python/C++ boundary.
- Follow the [Google C++ Style Guide: Comments](https://google.github.io/styleguide/cppguide.html#Comments) for new or changed C++ comments. Document non-obvious usage and contracts at the declaration, and explain implementation choices and invariants where they occur. At Python/C++ boundaries, document ownership, lifetime, nullability, and error handling as applicable. This rule applies to comments only; leave unrelated code and comments unchanged.
- Include public docstrings. For scientific algorithms, document the equations or the exact GROOPS routine and governing equations, plus units, signs, time scales, frame direction, valid domain, and rejection behavior as applicable. Use deterministic regression cases for numerical changes, including invalid inputs and a legacy I/O check if the bindings change.
- Check the model contracts in `groopsio/models.py` before adding corrections. `SatelliteModel.state()` uses GPS MJD, returns coordinates and the position-interpolant derivative in the orbit file's frame, and returns raw clock seconds. It rejects queries outside product coverage. `earth_rotation()` uses UT1 MJD and caller-supplied EOP, and returns a CRF-to-TRF **position** rotation. Do not infer time scales, apply corrections twice, or treat in-range offline interpolation as proof that a product was available in real time.

## Git workflow

- Before committing, compare all applicable `AGENTS.md` files against the code, configuration and commands as they will be after the commit. If a rule or fact is stale or wrong, stop and point out the exact entry and mismatch; wait for the owner to confirm how to proceed.
- Review all new and modified code in the staged diff against the applicable rules and run `git diff --cached --check`. Split broad changes into focused commits that can be reviewed and verified independently. Keep unrelated edits out of the commit.
