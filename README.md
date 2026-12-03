
groopsio - Read and write GROOPS file formats in  Python
========================================================

What is groopsio
----------------

groopsio is a free Open Source software package for reading and writing GROOPS file formats in Python.
It is written as a C/C++ extension to NumPy and requires a few GROOPS  source files.

Installation
------------

The recommended way to install groopsio is in a conda environment:

    conda create -n groopsio_env
    conda activate groopsio_env

To install the current development version of the package, first clone the repository or download the zip archive.
Depending on your platform run

* Linux Terminal

        GROOPS_SOURCE_DIR=/path/to/groops/source pip install .

* Windows Command Prompt

        set GROOPS_SOURCE_DIR=/path/to/groops/source 
        pip install .

* Windows PowerShell

        $env:GROOPS_SOURCE_DIR = '/path/to/groops/source '
        pip install .

in the root directory of the package (i.e. the directory containing the ``setup.py`` file). 
The environment variable ``GROOPS_SOURCE_DIR`` should point to the `source`
folder of GROOPS (if ommitted, ``$HOME/groops/source`` or the Windows equivalent ``C:\Users\NAME\groops\source`` is used).

Note that you will need a toolchain capable of building GROOPS. See the GROOPS installation guide for
[Windows](https://github.com/groops-devs/groops/blob/main/INSTALL.md#microsoft-windows)
or [Linux](https://github.com/groops-devs/groops/blob/main/INSTALL.md#linux) for details (no optional steps are necessary for groopsio).

License
-------

groopsio a free Open Source software released under the GPLv3 license.

## Model evaluation (experimental fork API)

Use `groopsio.models.SatelliteModel(orbit_file, clock_file)` to load one
satellite's GROOPS ORBIT and MISCVALUE products once. Call
`model.state(mjd_gps)` to obtain position (m), the derivative of the position
interpolant (m/s), and the raw linearly interpolated clock (s). Position and
velocity use the input orbit's frame. Float GPS MJD may round sub-microsecond
epochs, which can cause millimetre-scale position differences at input nodes.

`groopsio.models.earth_rotation(mjd_ut1, ...)` accepts already computed EOP
and returns the CRF-to-TRF position rotation. It does not load EOP files or
convert UTC/GPS to UT1. The model API does not yet expose attitude, link
geometry, or product-availability rules for forward replay.

After building the native extension with GROOPS commit 9323549, run
`python -m unittest discover -s tests` with the rebuilt extension importable.
These tests use synthetic files and do not require GNSS datasets.
