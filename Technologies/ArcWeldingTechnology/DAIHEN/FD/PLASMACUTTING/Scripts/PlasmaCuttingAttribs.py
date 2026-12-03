# -------------------------------------------------------------------------------------------
# Name: PlasmaCuttingAttribs
# Description: ASPLX/AEPLX attribute table shared by ArcWeldingTechnology (_DEF) and ArcOnEvent
# Author: Cenit AG 2025
# -------------------------------------------------------------------------------------------
from centypes import *
from cenpylib import *

DEF_SUFFIX = "_DEF"
PLASMA_OLP_FLAGS = GLOBAL_ATTRIBUTE | OPERATION_GROUP_ATTRIBUTE | OPERATION_ATTRIBUTE | PROCESS_ATTRIBUTE | USER_ATTRIBUTE

# (name, kind, default, min, max, step, literals) - length in m, time in s, enum default = literal index
PLASMA_ATTRIBS = [
   # ASPLX
   ("OTC_AS_PROCESSID", "int", 1005, 0, 9999, 0, None),
   ("OTC_AS_THICKNESS", "length", 0.012, 0.0, 0.5, 0.001, None),
   ("OTC_AS_PLASMA_FLOW", "int", 82, 0, 999, 0, None),
   ("OTC_AS_SHIELD_FLOW", "int", 46, 0, 999, 0, None),
   ("OTC_AS_PIERCE_FLOW", "int", 18, 0, 999, 0, None),
   ("OTC_AS_PIERCE_DELAY", "time", 0.7, 0.0, 100.0, 0.1, None),
   ("OTC_AS_CREATE_START_MOVE", "bool", True, 0, 0, 0, None),
   ("OTC_AS_PIERCE_TYPE", "enum", 0, 0, 0, 0, ["Stationary", "Edge"]),
   ("OTC_AS_CUTTING_HEIGHT", "length", 0.002032, 0.0, 0.5, 0.0001, None),
   ("OTC_AS_IGNITION_HEIGHT", "length", 0.00508, 0.0, 0.5, 0.0001, None),
   ("OTC_AS_PIERCE_HEIGHT", "length", 0.00508, 0.0, 0.5, 0.0001, None),
   ("OTC_AS_PIERCING_SPEED", "int", 1000, 0, 99999, 0, None),
   ("OTC_AS_DELAY_IGNITION", "time", 0.0, 0.0, 100.0, 0.01, None),
   ("OTC_AS_DELAY_MOVING", "time", 0.0, 0.0, 100.0, 0.01, None),
   ("OTC_AS_MATERIAL", "enum", 0, 0, 0, 0, ["Mild Steel", "Aluminium", "Stainless"]),
   ("OTC_AS_CUT_TYPE", "enum", 0, 0, 0, 0, ["Cutting", "Underwater", "Marking"]),
   ("OTC_AS_TORCH_PROTECTION", "bool", True, 0, 0, 0, None),
   ("OTC_AS_RMPDWN_ERR_PROTECT", "bool", True, 0, 0, 0, None),
   ("OTC_AS_PROCESSID_SETTING_WAIT", "int", 6, 0, 999, 0, None),
   ("OTC_AS_MOVE_COND_NO", "int", 0, 0, 999, 0, None),
   # AEPLX, processed together with the ASPLX parameters
   ("OTC_AS_ARC_END_ADVANCE_TIME", "time", 0.0, 0.0, 100.0, 0.01, None),
]

def CreatePlasmaAttributes(attribCreator, suffix="", recompute=False, visible=True):
   """Creates all ASPLX/AEPLX attributes; the NLS key is always the name without suffix."""
   for name, kind, default, vmin, vmax, step, literals in PLASMA_ATTRIBS:
      full = name + suffix
      if kind == "int":
         attrib = attribCreator.AddInteger(full, default, vmin, vmax, PLASMA_OLP_FLAGS, name)
      elif kind == "bool":
         attrib = attribCreator.AddBool(full, default, PLASMA_OLP_FLAGS, name)
      elif kind == "enum":
         attrib = attribCreator.AddEnum(full, literals, literals[default], PLASMA_OLP_FLAGS, name)
      else:
         unit = ATTRIB_LENGTH if kind == "length" else ATTRIB_TIME
         attrib = attribCreator.AddDouble(full, default, vmin, vmax, step, PLASMA_OLP_FLAGS, unit, name)
      if recompute:
         attrib.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
      attrib.SetVisibility(visible)

def SetPlasmaVisibility(attribGetter, suffix, visible):
   for name, *_ in PLASMA_ATTRIBS:
      attribGetter.GetAttributeByName(name + suffix).SetVisibility(visible)

def CopyPlasmaDefaults(attribGetter, attribSetter):
   """Writes the _DEF values to the event attributes."""
   for name, kind, *_ in PLASMA_ATTRIBS:
      source = name + DEF_SUFFIX
      if kind == "int":
         attribSetter.SetInteger(name, attribGetter.GetInteger(source))
      elif kind == "bool":
         attribSetter.SetBool(name, attribGetter.GetBool(source))
      elif kind == "enum":
         attribSetter.SetEnumIndex(name, attribGetter.GetEnumIndex(source))
      else:
         attribSetter.SetDouble(name, attribGetter.GetDouble(source))

def PlasmaJsonValues(attribGetter):
   """Event values for the download JSON; lengths in mm, times in s."""
   values = {}
   for name, kind, *_ in PLASMA_ATTRIBS:
      if kind == "int":
         values[name] = str(attribGetter.GetInteger(name))
      elif kind == "bool":
         values[name] = attribGetter.GetBool(name)
      elif kind == "enum":
         values[name] = attribGetter.GetAttributeEnumByName(name).GetValue()
      elif kind == "length":
         values[name] = str(attribGetter.GetDouble(name) * 1000)
      else:
         values[name] = str(attribGetter.GetDouble(name))
   return values
