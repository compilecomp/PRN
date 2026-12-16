# CEP:FILE: prn_core/mathematics/numerical/__init__.py
# CEP:WHAT: Package initializer for the numerical mathematics subpackage of the PRN mathematical core: interval arithmetic, root finding with certificates, quadrature with Lipschitz bounds, unimodal optimization, and the shared typed diagnostics machinery.
# CEP:WHY: design.md section 15 defines the numerical reasoning engine and section 54 (Phase 4) places numerical integration, root finding, optimization, interval arithmetic, arbitrary precision support, and numerical diagnostics in scope; explicit initializers mark the subpackage boundary and make the public names importable from one place.
# CEP:CLASS: CEP-2
# CEP:STATUS: complete
# CEP:FAILURE: none; imports only.
# CEP:ASSUMES: none.
# CEP:COST: constant import time.
# CEP:EVIDENCE: the import gate python3 -c "import prn_core.mathematics.numerical.intervals" and the CI test job.
# CEP:SECURITY: no untrusted input.

"""Numerical mathematics engine of the PRN mathematical core (design.md section 15)."""

from .diagnostics import ConvergenceStatus
from .diagnostics import MathResult
from .diagnostics import PrecisionAction
from .diagnostics import bracket_conditioning
from .diagnostics import precision_action
from .diagnostics import relative_error
from .diagnostics import residual
from .intervals import EMPTY_INTERVAL
from .intervals import EmptyInterval
from .intervals import Interval
from .intervals import IntervalDivisionError
from .optimization import OptimizationResult
from .optimization import golden_section_minimize
from .quadrature import LipschitzFunction
from .quadrature import QuadratureResult
from .quadrature import midpoint_rule
from .quadrature import trapezoid_rule
from .solvers import InvalidBracketError
from .solvers import NewtonStepResult
from .solvers import RootResult
from .solvers import bisect_root
from .solvers import interval_newton_step
from .solvers import newton_bounding_step
