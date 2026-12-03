// Native model bindings, included once by groopsio.cpp.
#include "base/planets.h"
#include "base/polynomial.h"

namespace {
constexpr char satelliteCapsule[] = "groopsio.SatelliteModel";

// Owns the arcs, samples, and interpolators for a single satellite.
struct SatelliteModel
{
  OrbitArc orbit;
  MiscValueArc clock;
  std::vector<Time> orbitTimes, clockTimes;
  Matrix positions, clockValues;
  Polynomial orbitInterpolation, clockInterpolation;

  SatelliteModel(const char *orbitPath, const char *clockPath, unsigned degree)
    : orbit(InstrumentFile::read(FileName(orbitPath))),
      clock(InstrumentFile::read(FileName(clockPath))),
      orbitTimes(orbit.times()), clockTimes(clock.times())
  {
    if (degree < 1 || orbitTimes.size() <= degree || clockTimes.size() < 2)
      throw std::invalid_argument("Insufficient epochs for the requested interpolation degree.");
    const auto increasing = [](const std::vector<Time> &times) {
      for (size_t i = 1; i < times.size(); ++i)
        if (!(times[i-1] < times[i]))
          return false;
      return true;
    };
    if (!increasing(orbitTimes) || !increasing(clockTimes))
      throw std::invalid_argument("Product epochs must be strictly increasing.");
    positions = orbit.matrix().column(1, 3);
    clockValues = clock.matrix().column(1);
    orbitInterpolation.init(orbitTimes, degree, TRUE, FALSE, -(degree+1.1), -1.1, 1e-7);
    clockInterpolation.init(clockTimes, 1);
  }
};

void destroySatellite(PyObject *capsule)
{
  delete static_cast<SatelliteModel *>(PyCapsule_GetPointer(capsule, satelliteCapsule));
}

// Returns a new capsule owning the model, or nullptr with a Python error.
PyObject *openSatellite(PyObject *, PyObject *args)
{
  const char *orbitPath, *clockPath;
  unsigned degree;
  if (!PyArg_ParseTuple(args, "ssI", &orbitPath, &clockPath, &degree))
    return nullptr;
  try
  {
    auto model = std::make_unique<SatelliteModel>(orbitPath, clockPath, degree);
    PyObject *capsule = PyCapsule_New(model.get(), satelliteCapsule, destroySatellite);
    if (capsule)
      model.release();
    return capsule;
  }
  catch (const std::exception &e)
  {
    PyErr_SetString(groopsError, e.what());
    return nullptr;
  }
}

// Borrows the capsule and returns a new tuple of position, velocity, and raw
// clock bias at GPS MJD, or nullptr with a Python error.
PyObject *satelliteState(PyObject *, PyObject *args)
{
  PyObject *capsule;
  double mjd;
  if (!PyArg_ParseTuple(args, "Od", &capsule, &mjd))
    return nullptr;
  const auto *model = static_cast<const SatelliteModel *>(
      PyCapsule_GetPointer(capsule, satelliteCapsule));
  if (!model)
    return nullptr;
  if (!std::isfinite(mjd))
  {
    PyErr_SetString(PyExc_ValueError, "Epoch must be finite.");
    return nullptr;
  }

  try
  {
    const Time t = mjd2time(mjd);
    if (t < model->orbitTimes.front() || model->orbitTimes.back() < t ||
        t < model->clockTimes.front() || model->clockTimes.back() < t)
      throw std::out_of_range("Epoch is outside orbit or clock coverage.");
    const Matrix p = model->orbitInterpolation.interpolate({t}, model->positions);
    const Matrix v = model->orbitInterpolation.derivative({t}, model->positions);
    const Matrix clock = model->clockInterpolation.interpolate({t}, model->clockValues);
    for (UInt i = 0; i < 3; ++i)
      if (!std::isfinite(p(0,i)) || !std::isfinite(v(0,i)))
        throw std::runtime_error("Missing orbit state at the requested epoch.");
    if (!std::isfinite(clock(0,0)))
      throw std::runtime_error("Missing clock at the requested epoch.");
    return Py_BuildValue("((ddd)(ddd)d)", p(0,0), p(0,1), p(0,2),
                         v(0,0), v(0,1), v(0,2), clock(0,0));
  }
  catch (const std::exception &e)
  {
    PyErr_SetString(groopsError, e.what());
    return nullptr;
  }
}

// Returns a new CRF-to-TRF position matrix from UT1 MJD and caller-supplied
// EOP, or nullptr with a Python error. Does not convert time scales.
PyObject *earthRotation(PyObject *, PyObject *args)
{
  double mjdUt1, xp, yp, sp, x, y, s;
  if (!PyArg_ParseTuple(args, "ddddddd", &mjdUt1, &xp, &yp, &sp, &x, &y, &s))
    return nullptr;
  for (double value : {mjdUt1, xp, yp, sp, x, y, s})
    if (!std::isfinite(value))
    {
      PyErr_SetString(PyExc_ValueError, "Epoch and EOP must be finite.");
      return nullptr;
    }
  const double r2 = x*x + y*y;
  if (r2 >= 1.0)
  {
    PyErr_SetString(PyExc_ValueError, "CIP coordinates must satisfy X^2 + Y^2 < 1.");
    return nullptr;
  }
  try
  {
    // Match the rotation order and signs in EarthRotation::rotaryMatrix.
    const double e = r2 != 0.0 ? std::atan2(y, x) : 0.0;
    const double d = std::atan(std::sqrt(r2/(1-r2)));
    const double era = Planets::ERA(mjd2time(mjdUt1));
    const Rotary3d crfToTrf = rotaryX(Angle(-yp)) * rotaryY(Angle(-xp)) *
        rotaryZ(Angle(sp+era-s-e)) * rotaryY(Angle(d)) * rotaryZ(Angle(e));
    return fromMatrix(crfToTrf.matrix());
  }
  catch (const std::exception &e)
  {
    PyErr_SetString(groopsError, e.what());
    return nullptr;
  }
}
}
