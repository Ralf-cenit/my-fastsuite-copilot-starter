"""
COPYRIGHT Cenit AG 2026
   DUCO Core 3.7 base downloader: writes one Lua <E2-programname>.script file.
   Technology downloaders derive from Duco_DC00 (e.g. Duco_DC00_ArcWelding.py).

   The downloader only collects source data (E2 units). When the output file is written:
      Source*  (E2 units and orientation)
         -> normalize()   units and orientation converted exactly once
         -> IR            (meters, radians, DUCO orientation Rz*Ry*Rx)
         -> validate_ir() ranges, IK seeds, blend, frames, arc geometry
         -> emit_lua()    deterministic Lua serialization
   Unsupported operations are logged and skipped; invalid data aborts without a partial script.

   Rules and references: .github/instructions/DUCO.instructions.md, docs/ctrl-specific/DUCO/spec/DucoLua.md.
"""

import sys, inspect, os
sys.dont_write_bytecode = True
sys.path.append(str(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))

import math
import re
from dataclasses import dataclass, field, replace
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

from cenpylib import FileUtility
from cenpydownload import *
from cenpyolpcore import *


DOWNLOAD_CLASS_NAME = "Duco_DC00"

SOURCEFILE_EXTENSION = ".script"
DATAFILE_EXTENSION = ".script"

# E2 PTP speed/acceleration are percentages, scaled to these DUCO limits (placeholders, confirm per robot)
PTP_FULL_SPEED_RAD_S = 1.0
PTP_FULL_ACCELERATION_RAD_S2 = 1.0

ORIENTATION_CONVENTION = "RzRyRx"   # E2 Rx, Ry, Rz with R = Rz*Ry*Rx
CIRCULAR_MODE = 0                   # movec mode: 0 end posture, 1 start posture, 2 circle center
BLOCK = True

CORE_VERSION = "3.7"

# Limits from the DUCO Core 3.7 script manual (movej2/movel/movec)
MAX_JOINT_SPEED = 1.25 * math.pi
MAX_LINEAR_SPEED = 5.0
MAX_ANGLE = 2.0 * math.pi
CIRCULAR_MODES = (0, 1, 2)   # 0: end posture, 1: start posture, 2: constrained by circle center

MIN_POINT_DISTANCE = 1e-6    # meters
MIN_ARC_SINE = 1e-6          # collinearity tolerance (sine of the angle between chords)
GIMBAL_TOLERANCE = 1e-9

NUMBER_PRECISION = 6
FRAME_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.\-]{0,31}$")  # manual: tool name <= 32 bytes

LENGTH_FACTORS = {"m": 1.0, "mm": 0.001}
ANGLE_UNITS = ("deg", "rad")
ORIENTATION_CONVENTIONS = ("RzRyRx", "RxRyRz")

KIND_PTP_JOINT = "PTP_JOINT"
KIND_PTP_POSE = "PTP_POSE"
KIND_LIN = "LIN"
KIND_CIRC = "CIRC"
MOTION_KINDS = (KIND_PTP_JOINT, KIND_PTP_POSE, KIND_LIN, KIND_CIRC)


# E2 log operator, set by the downloader; None outside the host
Logging = None


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class DucoError(Exception):
   """Base class of all DUCO generation errors."""


class ValidationError(DucoError):
   """Input data or generated values violate a DUCO Core 3.7 constraint."""


class UnsupportedOperationError(DucoError):
   """Operation has no verified DUCO Core 3.7 mapping."""


class MissingIkDataError(ValidationError):
   """A Cartesian move has no valid six-joint IK seed (qnear)."""


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DucoConfig:
   """Source conversion and controller mapping settings.

   Speeds of PTP moves are percentages of ptp_full_speed_rad_s, PTP accelerations
   percentages of ptp_full_acceleration_rad_s2. Linear speed and acceleration are
   expressed in the source length unit per second (squared).
   """
   length_unit: str = "m"
   angle_unit: str = "deg"
   orientation_convention: str = "RzRyRx"
   tool_map: Mapping[str, str] = field(default_factory=dict)
   wobj_map: Mapping[str, str] = field(default_factory=dict)
   ptp_full_speed_rad_s: float = 1.0
   ptp_full_acceleration_rad_s2: float = 1.0
   default_ptp_acceleration_percent: Optional[float] = None
   default_linear_acceleration: Optional[float] = None
   circular_mode: int = 0
   block: bool = True

   def __post_init__(self):
      if self.length_unit not in LENGTH_FACTORS:
         raise ValidationError(f"Unsupported length unit '{self.length_unit}'.")
      if self.angle_unit not in ANGLE_UNITS:
         raise ValidationError(f"Unsupported angle unit '{self.angle_unit}'.")
      if self.orientation_convention not in ORIENTATION_CONVENTIONS:
         raise ValidationError(f"Unsupported orientation convention '{self.orientation_convention}'.")
      if self.circular_mode not in CIRCULAR_MODES:
         raise ValidationError(f"movec mode must be one of {CIRCULAR_MODES}.")
      if not isinstance(self.block, bool):
         raise ValidationError("block must be a boolean.")
      for name in ("ptp_full_speed_rad_s", "ptp_full_acceleration_rad_s2"):
         value = getattr(self, name)
         if not _is_number(value) or not math.isfinite(value) or value <= 0.0:
            raise ValidationError(f"{name} must be a positive finite number.")
      if self.ptp_full_speed_rad_s > MAX_JOINT_SPEED:
         raise ValidationError("ptp_full_speed_rad_s exceeds the DUCO joint speed limit 1.25*PI.")


def parse_name_map(text: str, what: str) -> Dict[str, str]:
   """Parse 'source=target;source=target' into a dictionary."""
   result: Dict[str, str] = {}
   for item in str(text).split(";"):
      item = item.strip()
      if not item:
         continue
      source, separator, target = item.partition("=")
      source, target = source.strip(), target.strip()
      if not separator or not source or not target:
         raise ValidationError(f"Malformed {what} map entry '{item}', expected 'source=target'.")
      if source in result:
         raise ValidationError(f"Duplicate {what} map entry '{source}'.")
      result[source] = target
   return result


# ---------------------------------------------------------------------------
# Source data (source units, nothing converted yet)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SourceRef:
   """Traceability back to the source program."""
   operation: str = ""
   motion: str = ""

   def describe(self) -> str:
      parts = [part for part in (self.operation, self.motion) if part]
      return " / ".join(parts) if parts else "<unknown source>"


@dataclass(frozen=True)
class SourcePose:
   xyz: Sequence[float]
   orientation: Sequence[float]


@dataclass(frozen=True)
class SourceMotion:
   kind: str
   ref: SourceRef
   speed: Optional[float] = None
   acceleration: Optional[float] = None
   blend: float = 0.0
   joints: Optional[Sequence[float]] = None
   pose: Optional[SourcePose] = None
   via: Optional[SourcePose] = None
   qnear: Optional[Sequence[float]] = None
   tool: Optional[str] = None
   wobj: Optional[str] = None


@dataclass(frozen=True)
class SourceComment:
   text: str


@dataclass(frozen=True)
class SourceUnsupported:
   """Operation without a verified DUCO mapping (IO, wait, frame change, ...)."""
   kind: str
   detail: str
   ref: SourceRef = SourceRef()


SourceOperation = Union[SourceMotion, SourceComment, SourceUnsupported]


# ---------------------------------------------------------------------------
# Normalized IR (meters, radians, DUCO orientation)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Comment:
   text: str


@dataclass(frozen=True)
class JointMove:
   ref: SourceRef
   joints: Tuple[float, ...]
   v: float
   a: float
   rad: float
   block: bool


@dataclass(frozen=True)
class PoseJointMove:
   ref: SourceRef
   pose: Tuple[float, ...]
   v: float
   a: float
   rad: float
   qnear: Tuple[float, ...]
   tool: str
   wobj: str
   block: bool


@dataclass(frozen=True)
class LinearMove:
   ref: SourceRef
   pose: Tuple[float, ...]
   v: float
   a: float
   rad: float
   qnear: Tuple[float, ...]
   tool: str
   wobj: str
   block: bool


@dataclass(frozen=True)
class CircularMove:
   ref: SourceRef
   via: Tuple[float, ...]
   end: Tuple[float, ...]
   v: float
   a: float
   rad: float
   mode: int
   qnear: Tuple[float, ...]
   tool: str
   wobj: str
   block: bool


IrItem = Union[Comment, JointMove, PoseJointMove, LinearMove, CircularMove]
_MOTION_TYPES = (JointMove, PoseJointMove, LinearMove, CircularMove)
_JOINT_SPACE_TYPES = (JointMove, PoseJointMove)


# ---------------------------------------------------------------------------
# Number and string helpers
# ---------------------------------------------------------------------------
def _is_number(value) -> bool:
   return isinstance(value, (int, float)) and not isinstance(value, bool)


def fmt_number(value: float) -> str:
   """Locale independent decimal with trailing zeros trimmed (one fractional digit kept)."""
   if not _is_number(value) or not math.isfinite(value):
      raise ValidationError(f"Cannot format non-finite or non-numeric value {value!r}.")
   text = f"{float(value):.{NUMBER_PRECISION}f}".rstrip("0")
   if text.endswith("."):
      text += "0"
   if text in ("-0.0", "-0."):
      text = "0.0"
   return text


def lua_string(text: str) -> str:
   """Quoted Lua string literal; non-printable and non-ASCII bytes use decimal escapes."""
   parts = ['"']
   for char in str(text):
      code = ord(char)
      if char == "\\":
         parts.append("\\\\")
      elif char == '"':
         parts.append('\\"')
      elif char == "\n":
         parts.append("\\n")
      elif char == "\r":
         parts.append("\\r")
      elif char == "\t":
         parts.append("\\t")
      elif 32 <= code < 127:
         parts.append(char)
      else:
         try:
            encoded = char.encode("utf-8")
         except UnicodeEncodeError as error:
            raise ValidationError(f"String contains an unencodable character: {error}") from error
         parts.extend(f"\\{byte:03d}" for byte in encoded)
   parts.append('"')
   return "".join(parts)


def lua_comment_text(text: str) -> str:
   """Single-line printable ASCII so source text cannot break out of a Lua comment."""
   return "".join(char if 32 <= ord(char) < 127 else ("?" if ord(char) > 127 else " ")
                  for char in str(text)).strip()


def _lua_list(values: Sequence[float]) -> str:
   return "{" + ", ".join(fmt_number(value) for value in values) + "}"


# ---------------------------------------------------------------------------
# Orientation
# ---------------------------------------------------------------------------
def _rot_x(angle: float):
   c, s = math.cos(angle), math.sin(angle)
   return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def _rot_y(angle: float):
   c, s = math.cos(angle), math.sin(angle)
   return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def _rot_z(angle: float):
   c, s = math.cos(angle), math.sin(angle)
   return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def _matmul(a, b):
   return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def rotation_from_duco_angles(rx: float, ry: float, rz: float):
   """DUCO pose_trans convention: R = Rz * Ry * Rx."""
   return _matmul(_matmul(_rot_z(rz), _rot_y(ry)), _rot_x(rx))


def convert_orientation(angles: Sequence[float], convention: str) -> Tuple[float, float, float]:
   """Source angles in radians -> DUCO (Rx, Ry, Rz) with R = Rz*Ry*Rx.

   RzRyRx: source already uses the DUCO convention, passed through unchanged.
   RxRyRz: source rotation is R = Rx(a) * Ry(b) * Rz(c); re-expressed in DUCO angles.
   """
   a, b, c = (float(value) for value in angles)
   if convention == "RzRyRx":
      return (a, b, c)
   if convention != "RxRyRz":
      raise ValidationError(f"Unsupported orientation convention '{convention}'.")
   matrix = _matmul(_matmul(_rot_x(a), _rot_y(b)), _rot_z(c))
   cos_ry = math.hypot(matrix[0][0], matrix[1][0])
   if cos_ry < GIMBAL_TOLERANCE:
      raise ValidationError("Orientation is at a gimbal singularity; DUCO Rx/Ry/Rz is not unique.")
   return (math.atan2(matrix[2][1], matrix[2][2]),
           math.atan2(-matrix[2][0], cos_ry),
           math.atan2(matrix[1][0], matrix[0][0]))


# ---------------------------------------------------------------------------
# Normalization: the only place where source units are converted
# ---------------------------------------------------------------------------
def _numbers(values, count: int, what: str, ref: SourceRef) -> Tuple[float, ...]:
   try:
      items = tuple(values)
   except TypeError:
      raise ValidationError(f"{what} is not a sequence ({ref.describe()}).") from None
   if len(items) != count:
      raise ValidationError(f"{what} needs {count} values, got {len(items)} ({ref.describe()}).")
   for item in items:
      if not _is_number(item) or not math.isfinite(item):
         raise ValidationError(f"{what} contains a non-finite or non-numeric value {item!r} ({ref.describe()}).")
   return tuple(float(item) for item in items)


def _positive(value, what: str, ref: SourceRef) -> float:
   if not _is_number(value) or not math.isfinite(value) or value <= 0.0:
      raise ValidationError(f"{what} must be a positive finite number, got {value!r} ({ref.describe()}).")
   return float(value)


def _angle_to_rad(config: DucoConfig, value: float) -> float:
   return math.radians(value) if config.angle_unit == "deg" else value


def _pose_to_duco(config: DucoConfig, pose: Optional[SourcePose], what: str, ref: SourceRef) -> Tuple[float, ...]:
   if pose is None:
      raise ValidationError(f"{what} is missing ({ref.describe()}).")
   xyz = _numbers(pose.xyz, 3, f"{what} position", ref)
   orientation = _numbers(pose.orientation, 3, f"{what} orientation", ref)
   factor = LENGTH_FACTORS[config.length_unit]
   angles = convert_orientation([_angle_to_rad(config, value) for value in orientation],
                                config.orientation_convention)
   return tuple(value * factor for value in xyz) + angles


def _qnear_to_duco(config: DucoConfig, qnear, ref: SourceRef) -> Tuple[float, ...]:
   try:
      values = _numbers(qnear, 6, "qnear", ref) if qnear is not None else ()
   except ValidationError as error:
      raise MissingIkDataError(f"Invalid IK seed: {error}") from error
   if not values:
      raise MissingIkDataError(f"Cartesian move has no IK seed (qnear) ({ref.describe()}).")
   return tuple(_angle_to_rad(config, value) for value in values)


def _frame(mapping: Mapping[str, str], name: Optional[str], what: str, ref: SourceRef) -> str:
   if not name:
      raise ValidationError(f"{what} name is missing ({ref.describe()}).")
   if name not in mapping:
      raise ValidationError(f"{what} '{name}' has no DUCO mapping ({ref.describe()}).")
   return mapping[name]


def _normalize_motion(config: DucoConfig, motion: SourceMotion):
   ref = motion.ref
   if motion.kind not in MOTION_KINDS:
      raise ValidationError(f"Unknown motion kind '{motion.kind}' ({ref.describe()}).")
   joint_space = motion.kind in (KIND_PTP_JOINT, KIND_PTP_POSE)
   if motion.speed is None:
      raise ValidationError(f"No speed defined ({ref.describe()}).")
   speed = _positive(motion.speed, "Speed", ref)
   acceleration = motion.acceleration
   if acceleration is None:
      acceleration = (config.default_ptp_acceleration_percent if joint_space
                      else config.default_linear_acceleration)
   if acceleration is None:
      raise ValidationError(f"No acceleration defined ({ref.describe()}).")
   acceleration = _positive(acceleration, "Acceleration", ref)
   blend = motion.blend
   if not _is_number(blend) or not math.isfinite(blend) or blend < 0.0:
      raise ValidationError(f"Blend must be a non-negative finite number, got {blend!r} ({ref.describe()}).")

   factor = LENGTH_FACTORS[config.length_unit]
   rad = blend * factor
   if joint_space:
      if speed > 100.0 or acceleration > 100.0:
         raise ValidationError(f"PTP speed and acceleration are percentages <= 100 ({ref.describe()}).")
      v = speed / 100.0 * config.ptp_full_speed_rad_s
      a = acceleration / 100.0 * config.ptp_full_acceleration_rad_s2
   else:
      v, a = speed * factor, acceleration * factor

   if motion.kind == KIND_PTP_JOINT:
      joints = tuple(_angle_to_rad(config, value)
                     for value in _numbers(motion.joints, 6, "Joint target", ref))
      return JointMove(ref, joints, v, a, rad, config.block)

   qnear = _qnear_to_duco(config, motion.qnear, ref)
   tool = _frame(config.tool_map, motion.tool, "Tool", ref)
   wobj = _frame(config.wobj_map, motion.wobj, "Workobject", ref)
   pose = _pose_to_duco(config, motion.pose, "Target pose", ref)
   if motion.kind == KIND_PTP_POSE:
      return PoseJointMove(ref, pose, v, a, rad, qnear, tool, wobj, config.block)
   if motion.kind == KIND_LIN:
      return LinearMove(ref, pose, v, a, rad, qnear, tool, wobj, config.block)
   via = _pose_to_duco(config, motion.via, "Via pose", ref)
   return CircularMove(ref, via, pose, v, a, rad, config.circular_mode, qnear, tool, wobj, config.block)


def normalize(source: Sequence[SourceOperation], config: DucoConfig) -> List[IrItem]:
   """Convert source operations to IR; unsupported operations are logged and skipped."""
   program: List[IrItem] = []
   for operation in source:
      if isinstance(operation, SourceComment):
         program.append(Comment(operation.text))
      elif isinstance(operation, SourceUnsupported):
         if Logging is not None:
            Logging.LogInfo(f"DUCO: skipped unsupported {operation.kind} ({operation.ref.describe()}): {operation.detail}")
      elif isinstance(operation, SourceMotion):
         program.append(_normalize_motion(config, operation))
      else:
         if Logging is not None:
            Logging.LogInfo(f"DUCO: skipped unknown source operation {operation!r}.")
   return program


# ---------------------------------------------------------------------------
# Validation of the IR (DUCO domain)
# ---------------------------------------------------------------------------
def _check_vector(values, what: str, ref: SourceRef, limit_angles: bool = True, angle_slice=slice(0, 6)):
   try:
      items = tuple(values)
   except TypeError:
      raise ValidationError(f"{what} is not a sequence ({ref.describe()}).") from None
   if len(items) != 6:
      raise ValidationError(f"{what} needs 6 values, got {len(items)} ({ref.describe()}).")
   for item in items:
      if not _is_number(item) or not math.isfinite(item):
         raise ValidationError(f"{what} contains a non-finite value {item!r} ({ref.describe()}).")
   if limit_angles:
      for item in items[angle_slice]:
         if abs(item) > MAX_ANGLE + 1e-12:
            raise ValidationError(f"{what} angle {item!r} is outside [-2*PI, 2*PI] ({ref.describe()}).")


def _check_frame(name, what: str, ref: SourceRef):
   if not isinstance(name, str) or not FRAME_NAME_PATTERN.match(name):
      raise ValidationError(f"{what} name {name!r} is not a valid DUCO name ({ref.describe()}).")


def _check_motion(item) -> None:
   ref = item.ref
   joint_space = isinstance(item, _JOINT_SPACE_TYPES)
   max_speed = MAX_JOINT_SPEED if joint_space else MAX_LINEAR_SPEED
   if not _is_number(item.v) or not math.isfinite(item.v) or not 0.0 < item.v <= max_speed:
      raise ValidationError(f"Speed {item.v!r} is outside (0, {max_speed:.6g}] ({ref.describe()}).")
   if not _is_number(item.a) or not math.isfinite(item.a) or item.a <= 0.0:
      raise ValidationError(f"Acceleration {item.a!r} must be positive ({ref.describe()}).")
   if not _is_number(item.rad) or not math.isfinite(item.rad) or item.rad < 0.0:
      raise ValidationError(f"Blend radius {item.rad!r} must be >= 0 ({ref.describe()}).")
   if not isinstance(item.block, bool):
      raise ValidationError(f"block must be a boolean ({ref.describe()}).")
   # if item.rad > 0.0 and item.block:
   #    raise ValidationError(f"Blending (rad > 0) requires block = false ({ref.describe()}).")

   if isinstance(item, JointMove):
      _check_vector(item.joints, "Joint target", ref)
      return
   _check_frame(item.tool, "Tool", ref)
   _check_frame(item.wobj, "Workobject", ref)
   try:
      qnear_items = tuple(item.qnear)
   except TypeError:
      qnear_items = ()
   if len(qnear_items) != 6:
      raise MissingIkDataError(f"Cartesian move needs a six-joint qnear ({ref.describe()}).")
   _check_vector(item.qnear, "qnear", ref)
   if isinstance(item, CircularMove):
      if item.mode not in CIRCULAR_MODES or isinstance(item.mode, bool):
         raise ValidationError(f"movec mode {item.mode!r} is not one of {CIRCULAR_MODES} ({ref.describe()}).")
      _check_vector(item.via, "Via pose", ref, angle_slice=slice(3, 6))
      _check_vector(item.end, "End pose", ref, angle_slice=slice(3, 6))
   else:
      _check_vector(item.pose, "Target pose", ref, angle_slice=slice(3, 6))


def _distance(first: Sequence[float], second: Sequence[float]) -> float:
   return math.dist(first[:3], second[:3])


def _check_arc(item: CircularMove, start: Optional[Sequence[float]]) -> None:
   ref = item.ref
   if _distance(item.via, item.end) < MIN_POINT_DISTANCE:
      raise ValidationError(f"Arc via and end point coincide ({ref.describe()}).")
   if start is None:
      return
   if _distance(start, item.via) < MIN_POINT_DISTANCE or _distance(start, item.end) < MIN_POINT_DISTANCE:
      raise ValidationError(f"Arc start coincides with via or end point ({ref.describe()}).")
   first = [item.via[i] - start[i] for i in range(3)]
   second = [item.end[i] - start[i] for i in range(3)]
   cross = (first[1] * second[2] - first[2] * second[1],
            first[2] * second[0] - first[0] * second[2],
            first[0] * second[1] - first[1] * second[0])
   sine = math.sqrt(sum(value * value for value in cross)) / (math.hypot(*first) * math.hypot(*second))
   if sine < MIN_ARC_SINE:
      raise ValidationError(f"Arc points are collinear, no unique circle ({ref.describe()}).")


def validate_ir(program: List[IrItem]) -> None:
   """Reject anything that violates DUCO Core 3.7 constraints; the last motion is set to stop (rad 0)."""
   previous = None   # last motion item
   last_index = None
   for index, item in enumerate(program):
      if isinstance(item, Comment):
         continue
      if not isinstance(item, _MOTION_TYPES):
         raise ValidationError(f"Unknown IR item {item!r}.")
      _check_motion(item)
      if isinstance(item, CircularMove):
         if previous is None:
            raise ValidationError(f"Arc has no preceding motion defining its start ({item.ref.describe()}).")
         start = None
         if (not isinstance(previous, JointMove) and previous.tool == item.tool
               and previous.wobj == item.wobj):
            start = previous.end if isinstance(previous, CircularMove) else previous.pose
         _check_arc(item, start)
      last_index = index
      previous = item
   if last_index is not None and program[last_index].rad > 0.0:
      program[last_index] = replace(program[last_index], rad=0.0)


# ---------------------------------------------------------------------------
# Lua emission
# ---------------------------------------------------------------------------
INDENT = "  "


def _motion_lines(item) -> List[str]:
   block = "true" if item.block else "false"
   common = f"{fmt_number(item.v)}, {fmt_number(item.a)}, {fmt_number(item.rad)}"
   if isinstance(item, JointMove):
      label, call = "PTP joint", f"movej2({_lua_list(item.joints)}, {common}, {block})"
   elif isinstance(item, PoseJointMove):
      label = "PTP pose"
      call = (f"movej_pose2({_lua_list(item.pose)}, {common}, {_lua_list(item.qnear)}, "
              f"{lua_string(item.tool)}, {lua_string(item.wobj)}, {block})")
   elif isinstance(item, LinearMove):
      label = "LIN"
      call = (f"movel({_lua_list(item.pose)}, {common}, {_lua_list(item.qnear)}, "
              f"{lua_string(item.tool)}, {lua_string(item.wobj)}, {block})")
   else:
      label = f"CIRC mode {item.mode}"
      call = (f"movec({_lua_list(item.via)}, {_lua_list(item.end)}, {common}, {item.mode}, "
              f"{_lua_list(item.qnear)}, {lua_string(item.tool)}, {lua_string(item.wobj)}, {block})")
   source = lua_comment_text(item.ref.describe())
   return [f"{INDENT}-- {label}: {source}", f"{INDENT}{call}"]


def emit_lua(program: Sequence[IrItem], program_name: str) -> List[str]:
   """Serialize a validated IR program as DUCO Core 3.7 Lua lines (no line terminators)."""
   lines = [
      f"-- DUCO Core {CORE_VERSION} Lua script, generated from E2 program: {lua_comment_text(program_name)}",
      "-- Units: meters, radians. Not proven safe: validate the Lua syntax and simulate before controller use.",
      "function main()",
   ]
   for item in program:
      if isinstance(item, Comment):
         lines.append(f"{INDENT}-- {lua_comment_text(item.text)}")
      else:
         lines.extend(_motion_lines(item))
   lines.extend(["end", "main()"])
   return lines


def build_script(source: Sequence[SourceOperation], config: DucoConfig, program_name: str) -> List[str]:
   """normalize -> validate -> emit. Raises DucoError before any line is produced."""
   program = normalize(source, config)
   validate_ir(program)
   return emit_lua(program, program_name)


# ---------------------------------------------------------------------------
# Base downloader
# ---------------------------------------------------------------------------
class Duco_DC00(Downloader):
   """DUCO Core 3.7 Lua base downloader (movej2, movej_pose2, movel, movec)."""

   def __init__(self) -> None:
      super().__init__()
      self.FileUtil = FileUtility()
      self.Logging = None
      self.OnDev = False
      self.OutputFilePath = ""
      self.ProgramName = ""
      self.Config = None
      self.Source = []
      self._operationName = ""
      self._toolName = None
      self._wobjName = None
      self._ptpSpeed = None
      self._ptpAcceleration = 100.0
      self._linSpeed = None
      self._linAcceleration = 100.0
      self._contourBlend = 0.0

   def DevLogging(self, info):
      if self.OnDev and self.Logging is not None:
         self.Logging.LogInfo(info)

   # ------------------------------------------------------------------ lifecycle
   def Initialize(self, operator: DULPythonDownloadOperator):
      global Logging
      self.Logging = operator.GetLogOperator()
      Logging = self.Logging
      self.DevLogging("================= DUCO Download started =================")
      controller = operator.GetController()
      program = controller.GetActiveProgram()
      self.ProgramName = program.GetName()
      self.OutputFilePath = os.path.join(controller.GetOutputDirectory(),
                                        self.ProgramName + SOURCEFILE_EXTENSION)
      self.Source = []
      # Controller profile names are used as DUCO tool/wobj names; other names abort the download.
      toolMap = {profile.GetName(): profile.GetName() for profile in controller.GetToolProfiles()}
      wobjMap = {profile.GetName(): profile.GetName() for profile in controller.GetBaseProfiles()}
      self.Config = DucoConfig(
         orientation_convention=ORIENTATION_CONVENTION,
         tool_map=toolMap,
         wobj_map=wobjMap,
         ptp_full_speed_rad_s=PTP_FULL_SPEED_RAD_S,
         ptp_full_acceleration_rad_s2=PTP_FULL_ACCELERATION_RAD_S2,
         circular_mode=CIRCULAR_MODE,
         block=BLOCK)

   def ProgramStart(self, operator, program: DULPythonProgram):
      self.Source.append(SourceComment("PROGRAM START: " + program.GetName()))

   def ProgramEnd(self, operator, program: DULPythonProgram):
      self.Source.append(SourceComment("PROGRAM END: " + program.GetName()))

   def OperationGroupStart(self, operator, group: DULPythonOperationGroup):
      self.Source.append(SourceComment("START OF OPGROUP: " + group.GetName()))

   def OperationGroupEnd(self, operator, group: DULPythonOperationGroup):
      self.Source.append(SourceComment("END OF OPGROUP: " + group.GetName()))

   def OperationStart(self, operator, operation: DULPythonOperation):
      self._operationName = operation.GetName()
      self._toolName = operation.GetUsedToolProfile().GetName()
      self._wobjName = operation.GetUsedBaseProfile().GetName()
      self.Source.append(SourceComment("START OF OPERATION: " + self._operationName))

   def OperationEnd(self, operator, operation: DULPythonOperation):
      self.Source.append(SourceComment("END OF OPERATION: " + operation.GetName()))

   def SubprogramStart(self, operator, subprogram: DULPythonSubprogram):
      self._unsupported("subprogram call", f"subprogram '{subprogram.GetName()}' has no verified DUCO mapping")

   def CreateOutputFile(self, operator):
      pass

   def WriteOutputFile(self, operator):
      for line in self.Source:
         self.OnDev = True
         self.DevLogging("....Source:" + str(line))
         self.OnDev = False
      try:
         lines = build_script(self.Source, self.Config, self.ProgramName)
      except DucoError as error:
         if self.Logging is not None:
            self.Logging.LogError("DUCO download aborted: " + str(error))
         raise
      if os.path.exists(self.OutputFilePath):
         os.remove(self.OutputFilePath)
      self.FileUtil.AppendTextArrayToFile(self.OutputFilePath, lines)

   def CloseOutputFile(self, operator):
      operator.AddOutputFilePath(self.OutputFilePath)
      self.DevLogging("================= DUCO Download finished =================")

   # ------------------------------------------------------------------ events
   def _ref(self, name=""):
      return SourceRef(self._operationName, name)

   def _unsupported(self, kind, detail, name=""):
      self.Source.append(SourceUnsupported(kind, detail, self._ref(name)))

   @staticmethod
   def _attributes(event):
      return {attribute.GetName(): attribute.GetValue() for attribute in event.GetAttributes()}

   def HandleEvent(self, operator, motion: DULPythonMotion, event: DULPythonEvent):
      name = event.GetName()
      if name == 'Speed':
         self.SetSpeed(event)
      elif name == 'Acceleration':
         self.SetAcceleration(event)
      elif name == 'Accuracy':
         self.SetAccuracy(event)
      elif name == 'TextEvent':
         self.TextEvent(event)
      else:
         self._unsupported(f"event '{name}'", "no verified DUCO Core 3.7 mapping", motion.GetName())
      for eventMotion in event.GetMotions():
         self.HandleMotion(operator, eventMotion)

   def SetSpeed(self, event):
      attributes = self._attributes(event)
      if attributes.get('PathType') == 'Contour':
         self._linSpeed = attributes.get('Value')
      else:
         self._ptpSpeed = attributes.get('Value')

   def SetAcceleration(self, event):
      attributes = self._attributes(event)
      if attributes.get('PathType') == 'Contour':
         self._linAcceleration = attributes.get('Value')
      else:
         self._ptpAcceleration = attributes.get('Value')

   def SetAccuracy(self, event):
      attributes = self._attributes(event)
      criteria = attributes.get('Criteria')
      value = attributes.get('Value')
      contour = attributes.get('PathType') == 'Contour'
      positive = isinstance(value, (int, float)) and value > 0.0
      if criteria == 'Off':
         self._contourBlend = 0.0
      elif criteria == 'Distance':
         self._contourBlend = float(value) if positive else 0.0
      elif criteria == 'On' and contour:
         if positive:
            self._contourBlend = float(value)
      elif positive:
         self._unsupported("accuracy", f"criteria '{criteria}' with value {value} cannot be mapped to a DUCO blend radius")

   def TextEvent(self, event):
      attributes = self._attributes(event)
      if attributes.get('IsComment'):
         self.Source.append(SourceComment(str(attributes.get('Text', ''))))
      else:
         self._unsupported("text command", "raw controller text cannot be validated", event.GetName())

   # ------------------------------------------------------------------ motions
   def _mainJoints(self, position, ref):
      """Return six rotary joint values (source unit) or None after recording why not."""
      if len(position.GetExternalJointValues()) > 0:
         self.Source.append(SourceUnsupported("external axes", "DUCO output has six axes only", ref))
         return None
      values = []
      for joint, value in position.GetMainJointValues():
         if joint.GetJointType().name == 'Prismatic':
            self.Source.append(SourceUnsupported("prismatic joint", "DUCO output has six rotary axes only", ref))
            return None
         values.append(value)
      return values

   @staticmethod
   def _pose(position):
      return SourcePose(list(position.GetXYZ()), list(position.GetOrientation()))

   def HandleMotion(self, operator, motion: DULPythonMotion):
      for event in motion.GetEventsBefore():
         self.HandleEvent(operator, motion, event)
      if motion.IsReferenceMotion():
         self.Source.append(SourceComment("reference motion not output: " + motion.GetName()))
      else:
         self._addMotion(motion)
      for event in motion.GetEventsAfter():
         self.HandleEvent(operator, motion, event)

   def _addMotion(self, motion):
      ref = self._ref(motion.GetName())
      position = motion.GetPosition()
      motionType = getattr(motion.GetMotionType(), "name", "")
      jointType = motionType in ("Joint", "Pt2Pt")
      joints = self._mainJoints(position, ref)
      if joints is None:
         return
      if motion.IsCircularMotion():
         kind = KIND_CIRC
      elif motion.IsLinearMotion() and not jointType:
         kind = KIND_LIN
      elif position.GetTargetType().name == 'Joint':
         kind = KIND_PTP_JOINT
      else:
         kind = KIND_PTP_POSE
      contour = kind in (KIND_LIN, KIND_CIRC)
      self.Source.append(SourceMotion(
         kind=kind,
         ref=ref,
         speed=self._linSpeed if contour else self._ptpSpeed,
         acceleration=self._linAcceleration if contour else self._ptpAcceleration,
         blend=self._contourBlend if contour else 0.0,
         joints=joints if kind == KIND_PTP_JOINT else None,
         pose=None if kind == KIND_PTP_JOINT else self._pose(position),
         via=self._pose(motion.GetViaPosition()) if kind == KIND_CIRC else None,
         qnear=joints,
         tool=self._toolName,
         wobj=self._wobjName))
