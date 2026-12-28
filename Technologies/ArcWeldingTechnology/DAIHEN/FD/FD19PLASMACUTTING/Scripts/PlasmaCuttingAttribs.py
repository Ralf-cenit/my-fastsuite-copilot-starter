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

OTC_ST_ST_ON = "OTC_ST_ST_ON"
OTC_ET_ET_OFF = "OTC_ET_ET_OFF"
# hidden event flag: True for ST/ET events inserted by the approach/retract events (downloader outputs those from the operation values)
TRACKING_EVENT_AUTO = "OTC_EVENT_AUTO"

# ST/ET tracking cycle; same layout as above, "number" = unitless double, optional 8th item = read-only
TRACKING_ATTRIBS = [
   # ST - Start Tracking
   ("OTC_ST_CONDITION_FILE_NO", "int", 0, 0, 999, 0, None),
   ("OTC_ST_SAMPLE_DATA_NO", "int", 1, 1, 999, 0, None),
   ("OTC_ST_TRACKING_SENSITIVITY_HORIZONTAL", "int", 100, 0, 999, 0, None),
   ("OTC_ST_TRACKING_SENSITIVITY_VERT", "number", 1.0, 0.0, 9.99, 0.01, None),
   ("OTC_ST_OFFSET_HORIZONTAL", "length", 0.0, -0.009999, 0.009999, 0.001, None),
   ("OTC_ST_OFFSET", "length", 0.0, -0.1, 0.1, 0.0001, None),
   ("OTC_ST_TRACKING_COORDINATES", "enum", 1, 0, 0, 0, ["Work", "Torch"]),
   ("OTC_ST_TRACK_DEVIATION_RANGE", "length", 0.01, 0.0, 0.1, 0.0001, None),
   ("OTC_ST_CENTER_INVALID_SECTION", "int", 0, 0, 99, 0, None),
   ("OTC_ST_TRACKING_KIND", "enum", 0, 0, 0, 0, ["Test", "V-type", "Left horizon fillet", "Right horizon fillet", "Left lap fillet", "Right lap fillet"]),
   ("OTC_ST_WIRE_FEED_STABLE_SURVEILLANCE_VALUE", "int", 0, 0, 999, 0, None),
   ("OTC_ST_ARC_STANDARD_VOLTAGE", "number", 123.0, 0.0, 999.9, 0.1, None),
   ("OTC_ST_BASE_VOLTAGE", "int", 0, 0, 999, 0, None),
   ("OTC_ST_TRACKING_INTEGRATION_TIME_HORIZONTAL", "number", 0.0, 0.0, 99.9, 0.1, None),
   ("OTC_ST_TRACKING_INTEG_TIME", "time", 0.0, 0.0, 99.9, 0.1, None),
   ("OTC_ST_EFFECT_VOLTAGE_LOW", "number", 0.0, 0.0, 99.9, 0.1, None),
   ("OTC_ST_EFFECT_VOLTAGE_HEIGHT", "number", 0.0, 0.0, 99.9, 0.1, None),
   ("OTC_ST_CURRENT_RESPONSE", "int", 0, 0, 999, 0, None),
   ("OTC_ST_TRACKING_ON_OFF", "bool", True, 0, 0, 0, None),
   ("OTC_ST_ST_COMMAND_VERSION", "int", 4, 0, 99, 0, None),
   ("OTC_ST_EFFECTIVE_VOLTAGE_RANGE_TRK_SECT_MODE", "enum", 0, 0, 0, 0, ["Disabled", "Value", "Ratio"]),
   ("OTC_ST_TRK_SECT_LOWER_LIMIT", "number", 0.0, 0.0, 999.9, 0.1, None),
   ("OTC_ST_TRK_SECT_UPPER_LIMIT", "number", 0.0, 0.0, 999.9, 0.1, None),
   ("OTC_ST_EFFECTIVE_VOLTAGE_RANGE_ADJ_SECT_MODE", "enum", 0, 0, 0, 0, ["Disabled", "Value", "Ratio"]),
   ("OTC_ST_ADJ_SECT_LOWER_LIMIT", "number", 0.0, 0.0, 999.9, 0.1, None),
   ("OTC_ST_ADJ_SECT_UPPER_LIMIT", "number", 0.0, 0.0, 999.9, 0.1, None),
   ("OTC_ST_TRACKING_DIRECTION_PLANE", "enum", 0, 0, 0, 0, ["Torch", "Robot XY", "Robot YZ", "Robot ZX", "User XY"]),
   ("OTC_ST_USER_COORDINATE_NUMBER", "int", 1, 0, 99, 0, None),
   # ET - End Tracking
   ("OTC_ET_CONDITION_FILE_NO", "int", 0, 0, 999, 0, None),
   ("OTC_ET_STORE_NO", "int", 999, 1, 999, 0, None),
   ("OTC_ET_ENDPOINT_DETECTION", "bool", False, 0, 0, 0, None),
   ("OTC_ET_ENDPOINT_OFFSET", "length", 0.0, -0.0099, 0.01, 0.0001, None),
   ("OTC_ET_ENDPOINT_DETECTION_RANGE", "length", 0.0, 0.0, 0.0999, 0.0001, None),
   ("OTC_ET_STORE_COORDINATES", "enum", 0, 0, 0, 0, ["Machine", "Tool"]),
   ("OTC_ET_BASEMENT_OF_STORE", "enum", 0, 0, 0, 0, ["Tracking Only", "Teaching Point"]),
   ("OTC_ET_KEEP_COMPENSATION", "bool", True, 0, 0, 0, None),
]

# display-only events STEvent / ETEvent show these tables without suffix
ST_ATTRIBS = [a for a in TRACKING_ATTRIBS if a[0].startswith("OTC_ST_")]
ET_ATTRIBS = [a for a in TRACKING_ATTRIBS if a[0].startswith("OTC_ET_")]
ST_EVENT_UUID = "a65b90bd-b349-4bb1-8c2b-46ccd8e8cf45"
ET_EVENT_UUID = "7245f19e-5dce-4682-a1f1-fc8d3e8794f5"

def CreatePlasmaAttributes(attribCreator, suffix="", recompute=False, visible=True, attribs=PLASMA_ATTRIBS):
   """Creates all attributes of a table; the NLS key is always the name without suffix."""
   for name, kind, default, vmin, vmax, step, literals, *extra in attribs:
      full = name + suffix
      if kind == "int":
         attrib = attribCreator.AddInteger(full, default, vmin, vmax, PLASMA_OLP_FLAGS, name)
      elif kind == "bool":
         attrib = attribCreator.AddBool(full, default, PLASMA_OLP_FLAGS, name)
      elif kind == "enum":
         attrib = attribCreator.AddEnum(full, literals, literals[default], PLASMA_OLP_FLAGS, name)
      else:
         unit = {"length": ATTRIB_LENGTH, "time": ATTRIB_TIME}.get(kind, ATTRIB_STANDARD)
         attrib = attribCreator.AddDouble(full, default, vmin, vmax, step, PLASMA_OLP_FLAGS, unit, name)
      if recompute:
         attrib.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
      if extra and extra[0]:
         attrib.SetReadOnly(True)
      attrib.SetVisibility(visible)

def SetPlasmaVisibility(attribGetter, suffix, visible, attribs=PLASMA_ATTRIBS):
   for name, *_ in attribs:
      attribGetter.GetAttributeByName(name + suffix).SetVisibility(visible)

def SetTrackingVisibility(attribGetter, suffix, attribs, enabled=True):
   """Condition file number (first table item) stays visible while enabled; the other items only while it is 0."""
   fileNoName = attribs[0][0] + suffix
   showAll = enabled and attribGetter.GetInteger(fileNoName) == 0
   attribGetter.GetAttributeByName(fileNoName).SetVisibility(enabled)
   SetPlasmaVisibility(attribGetter, suffix, showAll, attribs[1:])

def CreateTrackingEventAttributes(attribCreator, attribs):
   """Attributes of an ST/ET event plus the hidden auto-insert flag."""
   CreatePlasmaAttributes(attribCreator, attribs=attribs)
   auto = attribCreator.AddBool(TRACKING_EVENT_AUTO, False, USER_ATTRIBUTE | PROCESS_ATTRIBUTE, TRACKING_EVENT_AUTO)
   auto.SetVisibility(False)

def MarkAutoTrackingEvent(event):
   if event.IsAttributeValid(TRACKING_EVENT_AUTO):
      event.SetBool(TRACKING_EVENT_AUTO, True)

def CopyPlasmaDefaults(attribGetter, attribSetter, attribs=PLASMA_ATTRIBS):
   """Writes the _DEF values to the event attributes."""
   for name, kind, *_ in attribs:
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
