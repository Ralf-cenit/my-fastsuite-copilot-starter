"""DUCO downloader tests without the native FASTSUITE host.

Run: python -B -m unittest discover -s OLPTranslators/DUCO/tests -p test_Duco_DC00.py -v   (from the repo root)
"""

import importlib
import importlib.util
import math
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
DUCO_DIR = HERE.parent
sys.path.insert(0, str(DUCO_DIR))


class FakeFileUtility:
   def AppendTextArrayToFile(self, path, lines):
      with open(path, "a", encoding="utf-8", newline="") as handle:
         for line in lines:
            handle.write(line + "\n")


def _host_modules():
   stub_host = {name: type(name, (), {}) for name in (
      "DULPythonDownloadOperator", "DULPythonProgram", "DULPythonOperationGroup", "DULPythonOperation",
      "DULPythonMotion", "DULPythonEvent", "DULPythonSubprogram")}
   stub_host["Downloader"] = type("Downloader", (), {"__init__": lambda self: None})
   return {
      "cenpylib": types.SimpleNamespace(FileUtility=FakeFileUtility),
      "cenpydownload": types.SimpleNamespace(**stub_host),
      "cenpyolpcore": types.SimpleNamespace(),
   }


def load_modules():
   """Load base and derived downloader; the derived module force-reloads the base like in E2."""
   with patch.dict("sys.modules", _host_modules()):
      base = importlib.import_module("Duco_DC00")
      spec = importlib.util.spec_from_file_location("Duco_DC00_ArcWelding", DUCO_DIR / "Duco_DC00_ArcWelding.py")
      derived = importlib.util.module_from_spec(spec)
      spec.loader.exec_module(derived)
   return base, derived


lua, MODULE = load_modules()

GOLDEN = HERE / "golden"
PI = math.pi
QNEAR = (0.0, 0.02, 1.77, -0.22, -1.57, 0.0)


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------
def config(**overrides):
   values = dict(angle_unit="rad", tool_map={"default": "default", "T1": "Tool_1"},
                 wobj_map={"default": "default", "B1": "Wobj_1"})
   values.update(overrides)
   return lua.DucoConfig(**values)


def ref(name="P1"):
   return lua.SourceRef("Op1", name)


def pose(xyz=(0.49, 0.14, 0.35), orientation=(-3.14, 0.0, -1.57)):
   return lua.SourcePose(xyz, orientation)


def joint_ptp(joints=(0.0, -1.57, 1.57, 0.0, 1.57, 0.0), name="P1", **kwargs):
   values = dict(speed=50.0, acceleration=100.0)
   values.update(kwargs)
   return lua.SourceMotion(lua.KIND_PTP_JOINT, ref(name), joints=joints, **values)


def cart(kind, name="P1", **kwargs):
   values = dict(speed=0.1, acceleration=0.5, pose=pose(), qnear=QNEAR, tool="default", wobj="default")
   if kind == lua.KIND_PTP_POSE:
      values.update(speed=50.0, acceleration=100.0)
   values.update(kwargs)
   return lua.SourceMotion(kind, ref(name), **values)


def build(ops, cfg=None, name="prog"):
   return lua.build_script(ops, cfg or config(), name)


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------
class FormattingTests(unittest.TestCase):
   def test_numbers_are_invariant_and_trimmed(self):
      self.assertEqual(lua.fmt_number(0), "0.0")
      self.assertEqual(lua.fmt_number(-0.0), "0.0")
      self.assertEqual(lua.fmt_number(-1e-9), "0.0")
      self.assertEqual(lua.fmt_number(1.5), "1.5")
      self.assertEqual(lua.fmt_number(0.1 + 0.2), "0.3")
      self.assertEqual(lua.fmt_number(-3.14), "-3.14")
      self.assertEqual(lua.fmt_number(1234567.0), "1234567.0")

   def test_numbers_ignore_locale(self):
      import locale
      previous = locale.setlocale(locale.LC_NUMERIC)
      try:
         try:
            locale.setlocale(locale.LC_NUMERIC, "German")
         except locale.Error:
            pass
         self.assertEqual(lua.fmt_number(1.25), "1.25")
      finally:
         locale.setlocale(locale.LC_NUMERIC, previous)

   def test_nonfinite_numbers_rejected(self):
      for value in (float("nan"), float("inf"), "1", True, None):
         with self.assertRaises(lua.ValidationError):
            lua.fmt_number(value)

   def test_lua_string_escaping(self):
      self.assertEqual(lua.lua_string('a"b\\c'), '"a\\"b\\\\c"')
      self.assertEqual(lua.lua_string("x\ny\r\t"), '"x\\ny\\r\\t"')
      self.assertEqual(lua.lua_string("\x00"), '"\\000"')
      self.assertEqual(lua.lua_string("\u00e4"), '"\\195\\164"')

   def test_comment_text_cannot_break_out(self):
      text = lua.lua_comment_text("a\nend main() --[[ \u00e4")
      self.assertNotIn("\n", text)
      self.assertEqual(text, "a end main() --[[ ?")
      lines = build([lua.SourceComment("x\nos.execute('boom')"), joint_ptp()])
      self.assertFalse(any(line.startswith("os.execute") for line in lines))


# ---------------------------------------------------------------------------
# Units and orientation
# ---------------------------------------------------------------------------
class UnitTests(unittest.TestCase):
   def test_joint_move_degrees_converted_once(self):
      lines = build([joint_ptp((90.0, -90.0, 0.0, 180.0, 45.0, -180.0))], config(angle_unit="deg"))
      self.assertIn("  movej2({1.570796, -1.570796, 0.0, 3.141593, 0.785398, -3.141593}, 0.5, 1.0, 0.0, true)", lines)

   def test_millimeters_converted_once(self):
      op = cart(lua.KIND_LIN, pose=pose((490.0, 140.0, 350.0)), speed=100.0, acceleration=500.0)
      lines = build([op], config(length_unit="mm"))
      self.assertIn("  movel({0.49, 0.14, 0.35, -3.14, 0.0, -1.57}, 0.1, 0.5, 0.0, "
                    "{0.0, 0.02, 1.77, -0.22, -1.57, 0.0}, \"default\", \"default\", true)", lines)

   def test_blend_in_millimeters(self):
      op = cart(lua.KIND_LIN, blend=5.0)
      tail = cart(lua.KIND_LIN, name="P2")
      lines = build([op, tail], config(length_unit="mm", block=False))
      self.assertTrue(any(", 0.005, {" in line for line in lines))

   def test_native_orientation_passes_through_unchanged(self):
      self.assertEqual(lua.convert_orientation((1.0, 2.0, 3.0), "RzRyRx"), (1.0, 2.0, 3.0))

   def test_foreign_orientation_convention_is_converted(self):
      angles = (0.3, -0.4, 0.5)
      rx, ry, rz = lua.convert_orientation(angles, "RxRyRz")
      expected = lua._matmul(lua._matmul(lua._rot_x(angles[0]), lua._rot_y(angles[1])), lua._rot_z(angles[2]))
      actual = lua.rotation_from_duco_angles(rx, ry, rz)
      for i in range(3):
         for j in range(3):
            self.assertAlmostEqual(actual[i][j], expected[i][j], places=12)

   def test_gimbal_singularity_rejected(self):
      with self.assertRaises(lua.ValidationError):
         lua.convert_orientation((0.0, PI / 2, 0.0), "RxRyRz")

   def test_ptp_percentages_scaled(self):
      cfg = config(ptp_full_speed_rad_s=2.0, ptp_full_acceleration_rad_s2=4.0)
      lines = build([joint_ptp(speed=25.0, acceleration=50.0)], cfg)
      self.assertTrue(any(", 0.5, 2.0, 0.0, true)" in line for line in lines))


# ---------------------------------------------------------------------------
# Motions
# ---------------------------------------------------------------------------
class MotionTests(unittest.TestCase):
   def test_joint_ptp(self):
      lines = build([joint_ptp()])
      self.assertEqual(lines[-3], "  movej2({0.0, -1.57, 1.57, 0.0, 1.57, 0.0}, 0.5, 1.0, 0.0, true)")

   def test_cartesian_ptp_uses_movej_pose2(self):
      lines = build([cart(lua.KIND_PTP_POSE)])
      self.assertTrue(lines[-3].startswith("  movej_pose2({0.49, 0.14, 0.35, -3.14, 0.0, -1.57}, 0.5, 1.0, 0.0, {"))
      self.assertTrue(lines[-3].endswith('"default", "default", true)'))

   def test_linear_uses_movel(self):
      lines = build([cart(lua.KIND_LIN)])
      self.assertTrue(lines[-3].startswith("  movel({0.49, 0.14, 0.35, -3.14, 0.0, -1.57}, 0.1, 0.5, 0.0, {"))

   def test_circular_uses_movec_with_mode(self):
      ops = [cart(lua.KIND_LIN, name="START", pose=pose((0.49, 0.14, 0.35))),
             cart(lua.KIND_CIRC, pose=pose((0.40, 0.14, 0.35)), via=pose((0.45, 0.20, 0.35)))]
      lines = build(ops, config(circular_mode=1))
      self.assertTrue(lines[-3].startswith("  movec({0.45, 0.2, 0.35, -3.14, 0.0, -1.57}, "
                                           "{0.4, 0.14, 0.35, -3.14, 0.0, -1.57}, 0.1, 0.5, 0.0, 1, {"))

   def test_frames_are_mapped(self):
      lines = build([cart(lua.KIND_LIN, tool="T1", wobj="B1")])
      self.assertTrue(lines[-3].endswith('"Tool_1", "Wobj_1", true)'))

   def test_order_is_preserved(self):
      ops = [joint_ptp(name="A"), cart(lua.KIND_LIN, name="B"), cart(lua.KIND_PTP_POSE, name="C")]
      calls = [line.split("(")[0].strip() for line in build(ops) if "(" in line and not line.strip().startswith("--")]
      self.assertEqual(calls[1:-1], ["movej2", "movel", "movej_pose2"])

   def test_blend_output_and_last_motion_stops(self):
      lines = build([cart(lua.KIND_LIN, blend=0.01), cart(lua.KIND_LIN, name="P2", blend=0.01)])
      moves = [line for line in lines if line.startswith("  movel(")]
      self.assertIn(", 0.01, {", moves[0])
      self.assertIn(", 0.0, {", moves[1])
      lines = build([cart(lua.KIND_LIN, blend=0.01), cart(lua.KIND_LIN, name="P2")], config(block=False))
      self.assertTrue(any("0.01, {" in line and line.endswith("false)") for line in lines))


# ---------------------------------------------------------------------------
# Bad input and unsupported operations
# ---------------------------------------------------------------------------
class ErrorTests(unittest.TestCase):
   def test_missing_ik_seed(self):
      for qnear in (None, [], (0.0, 0.0, 0.0)):
         with self.assertRaises(lua.MissingIkDataError):
            build([cart(lua.KIND_LIN, qnear=qnear)])

   def test_nonfinite_and_malformed_values(self):
      cases = [
         joint_ptp((0.0, float("nan"), 0.0, 0.0, 0.0, 0.0)),
         joint_ptp((0.0, 0.0, 0.0)),
         joint_ptp(("a", 0.0, 0.0, 0.0, 0.0, 0.0)),
         cart(lua.KIND_LIN, pose=pose((0.0, float("inf"), 0.0))),
         cart(lua.KIND_LIN, pose=pose(orientation=(0.0, 0.0))),
         cart(lua.KIND_LIN, qnear=(0, 0, 0, 0, 0, float("nan"))),
      ]
      for op in cases:
         with self.assertRaises(lua.ValidationError, msg=repr(op)):
            build([op])

   def test_angle_out_of_range(self):
      with self.assertRaises(lua.ValidationError):
         build([joint_ptp((7.0, 0.0, 0.0, 0.0, 0.0, 0.0))])

   def test_nonpositive_or_missing_speed_and_acceleration(self):
      for kwargs in (dict(speed=0.0), dict(speed=-1.0), dict(speed=None),
                     dict(acceleration=0.0), dict(acceleration=None)):
         with self.assertRaises(lua.ValidationError, msg=repr(kwargs)):
            build([cart(lua.KIND_LIN, **kwargs)])

   def test_speed_limits(self):
      with self.assertRaises(lua.ValidationError):
         build([cart(lua.KIND_LIN, speed=5.5)])
      with self.assertRaises(lua.ValidationError):
         build([joint_ptp(speed=150.0)])

   def test_default_acceleration_from_config(self):
      lines = build([cart(lua.KIND_LIN, acceleration=None)], config(default_linear_acceleration=0.25))
      self.assertIn(", 0.1, 0.25, 0.0, {", lines[-3])

   def test_unknown_or_missing_frames(self):
      for kwargs in (dict(tool="nope"), dict(wobj="nope"), dict(tool=None), dict(wobj="")):
         with self.assertRaises(lua.ValidationError, msg=repr(kwargs)):
            build([cart(lua.KIND_LIN, **kwargs)])

   def test_invalid_duco_frame_name(self):
      with self.assertRaises(lua.ValidationError):
         build([cart(lua.KIND_LIN)], config(tool_map={"default": 'bad"name'}))

   def test_unsupported_operation_is_logged_and_skipped(self):
      infos = []
      patcher = patch.object(lua, "Logging", types.SimpleNamespace(LogInfo=infos.append))
      patcher.start()
      self.addCleanup(patcher.stop)
      for kind in ("digital output", "dwell", "frame change"):
         lines = build([joint_ptp(), lua.SourceUnsupported(kind, "no verified mapping", ref("E"))])
         self.assertEqual(lines, build([joint_ptp()]))
         self.assertEqual(infos[-1], f"DUCO: skipped unsupported {kind} (Op1 / E): no verified mapping")
      build([joint_ptp(), object()])
      self.assertTrue(infos[-1].startswith("DUCO: skipped unknown source operation"))

   def test_arc_without_start_or_degenerate(self):
      circ = cart(lua.KIND_CIRC, pose=pose((0.40, 0.14, 0.35)), via=pose((0.45, 0.20, 0.35)))
      with self.assertRaises(lua.ValidationError):
         build([circ])
      start = cart(lua.KIND_LIN, name="S", pose=pose((0.5, 0.0, 0.35)))
      collinear = cart(lua.KIND_CIRC, pose=pose((0.3, 0.0, 0.35)), via=pose((0.4, 0.0, 0.35)))
      with self.assertRaises(lua.ValidationError):
         build([start, collinear])
      coincident = cart(lua.KIND_CIRC, pose=pose((0.4, 0.1, 0.35)), via=pose((0.4, 0.1, 0.35)))
      with self.assertRaises(lua.ValidationError):
         build([start, coincident])

   def test_invalid_circular_mode(self):
      with self.assertRaises(lua.ValidationError):
         config(circular_mode=3)

   def test_invalid_config(self):
      for kwargs in (dict(length_unit="cm"), dict(angle_unit="grad"), dict(orientation_convention="XYZ"),
                     dict(block="yes"), dict(ptp_full_speed_rad_s=0.0), dict(ptp_full_speed_rad_s=9.0)):
         with self.assertRaises(lua.ValidationError, msg=repr(kwargs)):
            config(**kwargs)

   def test_name_map_parsing(self):
      self.assertEqual(lua.parse_name_map(" A = a ; B=b;", "tool"), {"A": "a", "B": "b"})
      for text in ("A", "A=", "=a", "A=a;A=b"):
         with self.assertRaises(lua.ValidationError):
            lua.parse_name_map(text, "tool")


# ---------------------------------------------------------------------------
# Golden files
# ---------------------------------------------------------------------------
HOME = (0.0, -1.57, 1.57, 0.0, 1.57, 0.0)


def golden_cases():
   def lin(name, xyz):
      return cart(lua.KIND_LIN, name=name, pose=pose(xyz))
   approach, target = (0.49, 0.14, 0.44), (0.49, 0.14, 0.35)
   return {
      "01_joint_ptp": [joint_ptp(HOME, name="HOME"),
                       joint_ptp((0.2, -1.30, 1.40, 0.0, 1.57, 0.0), name="P1"),
                       joint_ptp(HOME, name="HOME2")],
      "02_ptp_lin": [joint_ptp(HOME, name="HOME"),
                     cart(lua.KIND_PTP_POSE, name="APPROACH", pose=pose(approach)),
                     lin("TARGET", target), lin("RETRACT", approach)],
      "03_contour": [lin("P1", (0.49, 0.14, 0.35)), lin("P2", (0.49, 0.24, 0.35)),
                     lin("P3", (0.39, 0.24, 0.35)), lin("P4", (0.39, 0.14, 0.35))],
      "04_circular": [lin("START", (0.49, 0.14, 0.35)),
                      cart(lua.KIND_CIRC, name="ARC", pose=pose((0.40, 0.14, 0.35)),
                           via=pose((0.45, 0.20, 0.35)))],
   }


class GoldenTests(unittest.TestCase):
   def test_golden_scripts(self):
      for name, ops in golden_cases().items():
         with self.subTest(name):
            expected = (GOLDEN / (name + ".script")).read_text(encoding="utf-8").splitlines()
            self.assertEqual(build(ops, name=name), expected)


# ---------------------------------------------------------------------------
# Downloader (fake host)
# ---------------------------------------------------------------------------
class FakeNamed:
   def __init__(self, name):
      self._name = name

   def GetName(self):
      return self._name


class FakeEnum:
   def __init__(self, name):
      self.name = name


class FakeJoint:
   def __init__(self, kind="Revolute"):
      self._kind = kind

   def GetJointType(self):
      return FakeEnum(self._kind)


class FakePosition:
   def __init__(self, xyz=(0.5, 0.1, 0.3), orientation=(0.0, 0.0, 0.0), joints=(0, 0, 0, 0, 0, 0),
                target="Cartesian", externals=(), kind="Revolute"):
      self.xyz, self.orientation, self.target = xyz, orientation, target
      self.joints = [(FakeJoint(kind), value) for value in joints]
      self.externals = list(externals)

   def GetXYZ(self):
      return list(self.xyz)

   def GetOrientation(self):
      return list(self.orientation)

   def GetMainJointValues(self):
      return self.joints

   def GetExternalJointValues(self):
      return self.externals

   def GetTargetType(self):
      return FakeEnum(self.target)


class FakeEvent(FakeNamed):
   def __init__(self, name, motions=(), **attributes):
      super().__init__(name)
      self.attributes = attributes
      self.motions = list(motions)

   def GetAttributes(self):
      return [types.SimpleNamespace(GetName=lambda key=key: key, GetValue=lambda value=value: value)
              for key, value in self.attributes.items()]

   def GetMotions(self):
      return self.motions


class FakeMotion(FakeNamed):
   def __init__(self, name, kind="Linear", position=None, via=None, before=(), after=(), reference=False):
      super().__init__(name)
      self.kind, self.position, self.via = kind, position or FakePosition(), via
      self.before, self.after, self.reference = list(before), list(after), reference

   def GetPosition(self):
      return self.position

   def GetViaPosition(self):
      return self.via

   def GetMotionType(self):
      return FakeEnum(self.kind)

   def IsLinearMotion(self):
      return self.kind in ("Linear", "Circular")

   def IsCircularMotion(self):
      return self.kind == "Circular"

   def IsReferenceMotion(self):
      return self.reference

   def GetEventsBefore(self):
      return self.before

   def GetEventsAfter(self):
      return self.after


class FakeController:
   def __init__(self, output, tools, bases):
      self.output = output
      self.tools = [FakeNamed(name) for name in tools]
      self.bases = [FakeNamed(name) for name in bases]
      self.program = FakeNamed("PRG001")

   def GetActiveProgram(self):
      return self.program

   def GetOutputDirectory(self):
      return self.output

   def GetToolProfiles(self):
      return self.tools

   def GetBaseProfiles(self):
      return self.bases


class FakeOperator:
   def __init__(self, controller):
      self.controller = controller
      self.outputs = []
      self.infos = []
      self.log = types.SimpleNamespace(LogInfo=self.infos.append,
                                       LogError=lambda text: self.outputs.append(("error", text)))

   def GetController(self):
      return self.controller

   def GetLogOperator(self):
      return self.log

   def AddOutputFilePath(self, path):
      self.outputs.append(("file", path))


class DownloaderTests(unittest.TestCase):
   def setUp(self):
      self.tmp = tempfile.TemporaryDirectory()
      self.addCleanup(self.tmp.cleanup)
      self.operator = FakeOperator(FakeController(self.tmp.name, ["TCP1", "TCP2"], ["BASE1"]))
      self.downloader = MODULE.Duco_DC00_ArcWelding()
      self.downloader.Initialize(self.operator)

   def test_derived_class_and_base_hot_reload(self):
      self.assertEqual(MODULE.DOWNLOAD_CLASS_NAME, "Duco_DC00_ArcWelding")
      self.assertTrue(issubclass(MODULE.Duco_DC00_ArcWelding, lua.Duco_DC00))
      with patch.dict("sys.modules", _host_modules()):
         sys.modules["Duco_DC00"] = lua
         lua.CORE_VERSION = "stale"
         MODULE.ensure_module_is_updated("Duco_DC00")
      self.assertEqual(lua.CORE_VERSION, "3.7")

   def operation(self, motions, tool="TCP1", base="BASE1"):
      operation = types.SimpleNamespace(
         GetName=lambda: "Op1",
         GetUsedToolProfile=lambda: FakeNamed(tool),
         GetUsedBaseProfile=lambda: FakeNamed(base))
      self.downloader.OperationStart(self.operator, operation)
      for motion in motions:
         self.downloader.HandleMotion(self.operator, motion)
      self.downloader.OperationEnd(self.operator, operation)

   def finish(self):
      self.downloader.WriteOutputFile(self.operator)
      self.downloader.CloseOutputFile(self.operator)
      return Path(self.downloader.OutputFilePath).read_text(encoding="utf-8").splitlines()

   @staticmethod
   def speeds():
      return [FakeEvent("Speed", Value=50.0, PathType="PTP"), FakeEvent("Acceleration", Value=100.0, PathType="PTP"),
              FakeEvent("Speed", Value=0.1, PathType="Contour"), FakeEvent("Acceleration", Value=0.5, PathType="Contour")]

   def test_program_with_joint_and_linear_moves(self):
      joints = (0.0, -90.0, 90.0, 0.0, 90.0, 0.0)
      motions = [
         FakeMotion("HOME", "Joint", FakePosition(joints=joints, target="Joint"), before=self.speeds()),
         FakeMotion("L1", "Linear", FakePosition((0.49, 0.14, 0.35), (-180.0, 0.0, -90.0), joints=joints)),
         FakeMotion("PTP1", "Joint", FakePosition((0.49, 0.14, 0.44), (-180.0, 0.0, -90.0), joints=joints)),
      ]
      self.operation(motions)
      lines = self.finish()
      self.assertEqual(self.operator.outputs[-1], ("file", str(Path(self.tmp.name) / "PRG001.script")))
      self.assertIn("  movej2({0.0, -1.570796, 1.570796, 0.0, 1.570796, 0.0}, 0.5, 1.0, 0.0, true)", lines)
      self.assertTrue(any(line.startswith("  movel({0.49, 0.14, 0.35, -3.141593, 0.0, -1.570796}, 0.1, 0.5, 0.0,")
                          and line.endswith('"TCP1", "BASE1", true)') for line in lines))
      self.assertTrue(any(line.startswith("  movej_pose2(") for line in lines))
      self.assertEqual(lines[-1], "main()")

   def test_rewrite_replaces_existing_file(self):
      Path(self.downloader.OutputFilePath).write_text("stale\n", encoding="utf-8")
      self.operation([FakeMotion("HOME", "Joint", FakePosition(target="Joint"), before=self.speeds())])
      self.assertNotIn("stale", self.finish())

   def test_comment_and_unsupported_text_event(self):
      self.operation([FakeMotion("HOME", "Joint", FakePosition(target="Joint"),
                                 before=self.speeds() + [FakeEvent("TextEvent", Text="hello", IsComment=True)])])
      self.assertIn("  -- hello", self.finish())

   def test_unsupported_events_are_logged_and_skipped(self):
      for event, kind in ((FakeEvent("Dwell", Value=1.0), "event 'Dwell'"),
                          (FakeEvent("LogicPort", SignalNumber=1), "event 'LogicPort'"),
                          (FakeEvent("TextEvent", Text="raw()", IsComment=False), "text command")):
         self.operator.infos.clear()
         downloader = MODULE.Duco_DC00_ArcWelding()
         downloader.Initialize(self.operator)
         motion = FakeMotion("HOME", "Joint", FakePosition(target="Joint"), before=self.speeds() + [event])
         downloader.OperationStart(self.operator, types.SimpleNamespace(
            GetName=lambda: "Op1", GetUsedToolProfile=lambda: FakeNamed("TCP1"),
            GetUsedBaseProfile=lambda: FakeNamed("BASE1")))
         downloader.HandleMotion(self.operator, motion)
         if os.path.exists(downloader.OutputFilePath):
            os.remove(downloader.OutputFilePath)
         downloader.WriteOutputFile(self.operator)
         lines = Path(downloader.OutputFilePath).read_text(encoding="utf-8").splitlines()
         self.assertEqual(sum(line.startswith("  movej2(") for line in lines), 1)
         self.assertFalse(any("raw()" in line for line in lines))
         self.assertTrue(any(info.startswith(f"DUCO: skipped unsupported {kind}") for info in self.operator.infos))

   def test_external_axes_and_prismatic_joints_are_skipped(self):
      for position in (FakePosition(joints=(0,) * 6, externals=[(FakeJoint(), 1.0)]),
                       FakePosition(joints=(0,) * 6, kind="Prismatic")):
         self.operator.infos.clear()
         downloader = MODULE.Duco_DC00_ArcWelding()
         downloader.Initialize(self.operator)
         downloader.HandleMotion(self.operator, FakeMotion("L", "Linear", position, before=self.speeds()))
         if os.path.exists(downloader.OutputFilePath):
            os.remove(downloader.OutputFilePath)
         downloader.WriteOutputFile(self.operator)
         lines = Path(downloader.OutputFilePath).read_text(encoding="utf-8").splitlines()
         self.assertFalse(any(line.startswith("  mov") for line in lines))
         self.assertEqual(sum(info.startswith("DUCO: skipped unsupported") for info in self.operator.infos), 1)

   def test_unmapped_tool_and_missing_ik(self):
      cases = [
         (dict(tool="UNKNOWN"), FakeMotion("L", "Linear", FakePosition(joints=(0,) * 6), before=self.speeds()), lua.ValidationError),
         (dict(), FakeMotion("L", "Linear", FakePosition(joints=()), before=self.speeds()), lua.MissingIkDataError),
      ]
      for kwargs, motion, error in cases:
         downloader = MODULE.Duco_DC00_ArcWelding()
         downloader.Initialize(self.operator)
         downloader.OperationStart(self.operator, types.SimpleNamespace(
            GetName=lambda: "Op1", GetUsedToolProfile=lambda: FakeNamed(kwargs.get("tool", "TCP1")),
            GetUsedBaseProfile=lambda: FakeNamed("BASE1")))
         downloader.HandleMotion(self.operator, motion)
         with self.assertRaises(error):
            downloader.WriteOutputFile(self.operator)

   def test_contour_blend_output_and_ptp_blend_logged(self):
      blend = FakeEvent("Accuracy", Value=0.002, PathType="Contour", Criteria="Distance")
      motions = [FakeMotion("L1", "Linear", FakePosition(joints=(0,) * 6), before=self.speeds() + [blend]),
                 FakeMotion("L2", "Linear", FakePosition(joints=(0,) * 6))]
      self.operation(motions)
      moves = [line for line in self.finish() if line.startswith("  movel(")]
      self.assertIn(", 0.002, {", moves[0])
      self.assertIn(", 0.0, {", moves[1])
      self.operator.infos.clear()
      downloader = MODULE.Duco_DC00_ArcWelding()
      downloader.Initialize(self.operator)
      downloader.HandleEvent(self.operator, FakeMotion("M"), FakeEvent(
         "Accuracy", Value=5.0, PathType="PTP", Criteria="JointDistance"))
      downloader.WriteOutputFile(self.operator)
      self.assertTrue(any("skipped unsupported accuracy" in info for info in self.operator.infos))

   def test_reference_motion_is_commented_not_moved(self):
      self.operation([FakeMotion("HOME", "Joint", FakePosition(target="Joint"), before=self.speeds()),
                      FakeMotion("REF", "Linear", reference=True)])
      lines = self.finish()
      self.assertIn("  -- reference motion not output: REF", lines)
      self.assertEqual(sum(line.startswith("  mov") for line in lines), 1)

   def test_subprogram_is_logged_and_skipped(self):
      self.downloader.SubprogramStart(self.operator, FakeNamed("SUB"))
      self.downloader.WriteOutputFile(self.operator)
      self.assertTrue(any("skipped unsupported subprogram call" in info for info in self.operator.infos))


if __name__ == "__main__":
   unittest.main()
