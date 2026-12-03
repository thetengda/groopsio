"""Evaluate GROOPS models without running the GNSS batch estimator."""

from __future__ import annotations

from dataclasses import dataclass
from os import PathLike, fspath

import groopsiobase as _native
import numpy as np

__all__ = ["SatelliteModel", "SatelliteState", "earth_rotation"]


@dataclass(frozen=True)
class SatelliteState:
    """Satellite state at the requested GPS MJD, in the orbit file's frame."""

    position_m: np.ndarray
    velocity_mps: np.ndarray
    clock_s: float


class SatelliteModel:
    """Load a single satellite's GROOPS ORBIT and MISCVALUE clock products.

    Orbit coordinates must be in the frame needed by the caller (normally
    CRF for GROOPS GNSS products). Clock values are assumed to be seconds.
    Switch to a new model instance when changing products.
    """

    def __init__(
        self,
        orbit_file: str | PathLike[str],
        clock_file: str | PathLike[str],
        *,
        orbit_degree: int = 7,
    ) -> None:
        """Load the product arcs and construct their interpolators.

        Args:
            orbit_file: Path to one satellite's GROOPS ORBIT product.
            clock_file: Path to its GROOPS MISCVALUE clock product in seconds.
            orbit_degree: Degree of the position interpolant, from 1 to 12.

        Raises:
            ValueError: The degree is not an integer in the allowed range.
            GROOPSError: A product cannot be read or initialized.
        """
        if type(orbit_degree) is not int or not 1 <= orbit_degree <= 12:
            raise ValueError("orbit_degree must be an integer from 1 to 12")
        self._model = _native._open_satellite_model(
            fspath(orbit_file), fspath(clock_file), orbit_degree
        )

    def state(self, mjd_gps: float) -> SatelliteState:
        """Evaluate position, velocity and raw clock at GPS MJD.

        GROOPS Polynomial fits p(u) = sum(a_k * u**k) through d+1 local
        position samples for degree d and elapsed time u in seconds. It
        evaluates v(u) = dp/du without using the stored velocity columns.
        Between the selected clock nodes the raw clock is
        c0 + (c1 - c0) * (t - t0) / (t1 - t0). No additional corrections
        or product publication checks are applied.

        Args:
            mjd_gps: Epoch as Modified Julian Date in GPS time.

        Returns:
            Position in meters and velocity in meters per second in the
            orbit file's frame, and raw clock bias in seconds.

        Raises:
            ValueError: The epoch is not finite.
            GROOPSError: The epoch is outside either product's coverage
                or the interpolators cannot produce a valid state.
        """
        position, velocity, clock = _native._satellite_state(
            self._model, mjd_gps
        )
        return SatelliteState(
            np.asarray(position), np.asarray(velocity), clock
        )


def earth_rotation(
    mjd_ut1: float,
    *,
    xp_rad: float,
    yp_rad: float,
    sp_rad: float,
    cip_x: float,
    cip_y: float,
    cio_s_rad: float,
) -> np.ndarray:
    """Map a CRF column vector into TRF using caller-provided EOP.

    With GROOPS passive rotations, R = Rx(-yp) Ry(-xp)
    Rz(sp + ERA - s - e) Ry(d) Rz(e), where e = atan2(Y, X) (zero
    at the origin) and d = asin(sqrt(X**2 + Y**2)). ERA is
    2*pi*(0.7790572732640 + 1.00273781191135448*T) modulo 2*pi,
    with T = mjd_ut1 - 51544.5 in days.

    Args:
        mjd_ut1: Modified Julian Date in UT1 (not GPS or UTC).
        xp_rad: Polar motion x in radians.
        yp_rad: Polar motion y in radians.
        sp_rad: TIO locator s-prime in radians.
        cip_x: Celestial intermediate pole X direction cosine.
        cip_y: Celestial intermediate pole Y direction cosine.
        cio_s_rad: CIO locator s in radians.

    Returns:
        A 3-by-3 float64 matrix R with r_trf = R @ r_crf. Its transpose
        maps TRF positions back to CRF. This is not a velocity transform.

    Raises:
        ValueError: An input is not finite or X**2 + Y**2 is at least one.
        GROOPSError: The native rotation calculation fails.
    """
    return _native._earth_rotation(
        mjd_ut1, xp_rad, yp_rad, sp_rad, cip_x, cip_y, cio_s_rad
    )
