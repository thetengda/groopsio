"""Regression tests for the standalone GROOPS model bindings."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from groopsio import GROOPSError, io, models


class ModelsTest(unittest.TestCase):
    """Exercise the compiled bindings with deterministic fixtures."""

    def test_earth_rotation(self):
        """Verify direction and a standard ERA reference epoch."""
        r = models.earth_rotation(
            51544.5, xp_rad=0, yp_rad=0, sp_rad=0, cip_x=0, cip_y=0,
            cio_s_rad=0,
        )
        theta = 2.0 * np.pi * 0.7790572732640
        c, s = np.cos(theta), np.sin(theta)
        expected = [[c, s, 0], [-s, c, 0], [0, 0, 1]]
        np.testing.assert_allclose(r, expected, atol=1e-14, rtol=0)
        with self.assertRaises(ValueError):
            models.earth_rotation(
                float("nan"), xp_rad=0, yp_rad=0, sp_rad=0, cip_x=0,
                cip_y=0, cio_s_rad=0,
            )

    def test_satellite_state(self):
        """Verify interpolation and the velocity derivative in SI units."""
        with TemporaryDirectory() as tmp:
            orbit_path = str(Path(tmp) / "orbit.dat")
            clock_path = str(Path(tmp) / "clock.dat")
            epochs = 58849.0 + np.arange(9) / 4096
            elapsed_s = (epochs - epochs[0]) * 86400.0
            origin = np.array([20e6, 21e6, 22e6])
            velocity = np.array([15.0, -20.0, 12.0])
            orbit = np.zeros((len(epochs), 10))
            orbit[:, 0] = epochs
            orbit[:, 1:4] = origin + elapsed_s[:, None] * velocity
            clock = np.column_stack((epochs, 1e-4 + elapsed_s * 1e-8))
            io.saveinstrument(orbit_path, orbit, -6)
            io.saveinstrument(clock_path, clock, -3)
            model = models.SatelliteModel(orbit_path, clock_path)
            query = 58849.0 + 7 / 8192
            state = model.state(query)
            dt = (query - epochs[0]) * 86400.0
            np.testing.assert_allclose(
                state.position_m, origin + dt * velocity, atol=1e-7, rtol=0
            )
            np.testing.assert_allclose(
                state.velocity_mps, velocity, atol=1e-8, rtol=0
            )
            self.assertAlmostEqual(state.clock_s, 1e-4 + dt * 1e-8, 14)
            with self.assertRaises(GROOPSError):
                model.state(58848.9)
            with self.assertRaises(GROOPSError):
                models.SatelliteModel(clock_path, orbit_path)

    def test_existing_matrix_api(self):
        """Check that the existing I/O API still uses the same extension."""
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "matrix.dat.gz")
            matrix = np.arange(6.0).reshape(2, 3)
            io.savematrix(path, matrix)
            np.testing.assert_array_equal(io.loadmatrix(path), matrix)


if __name__ == "__main__":
    unittest.main()
