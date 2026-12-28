# Adapted from user-supplied ContourOnePointApproach.txt.
# LIN final entry for this five-control test; CIR fields remain internal defaults.
# -------------------------------------------------------------------------------------------
# Name: Generic Approach & Retract
# Description: 
# Debug info: E2@localhost:5254
# Author:  Cenit DFS
# Changelog:
#     Version: 1.0
#        Changed by:
#        Date: 
# -------------------------------------------------------------------------------------------

# Import libraries
from centypes import *
from PlasmaP2Accuracy import AddP2Accuracy
from PlasmaCuttingAttribs import ST_EVENT_UUID, MarkAutoTrackingEvent
import math

# -------------------------------------------------------------------------------------------
# general global definitions. Enter here the technology name, followed by ": "
FILE_NAME = "Straight-perpendicular-approach.py: "

# DEBUG
DEBUG_INIT_ATTRIBS_START = "(Debug) initialization of attributes started."
DEBUG_INIT_ATTRIBS_END = "(Debug) initialization of attributes ended."

DEBUG_POST_PROCESS_ATTRIB_START = "(Debug) event post process attrib started."
DEBUG_POST_PROCESS_ATTRIB_END = "(Debug) event post process attrib ended."

DEBUG_POST_EVENT_COMPUTE_START = "(Debug) event post compute started."
DEBUG_POST_EVENT_COMPUTE_END = "(Debug) event post compute ended."

# ERROR
ERROR_CANNOT_CREATE_ATTRIB = "(Error) Could not create technology attributes."
ERROR_ATTRIB_SETTER_GETTER = "(Error) Could not get attribute setter or getter."
ERROR_GET_ATTRIB = "(Error) Could not get attribute."
ERROR_SET_ATTRIB = "(Error) Could not set attribute."

# Operation attribute definition
APPROACH_MOTION_TYPE = "SP_ApproachMotionType"
APPROACH_MOTION_TYPE_LITERAL = ["PTP", "LIN"]


APP_DISTANCE_X="SP_ApproachLengthX"
APP_DISTANCE_Y="SP_ApproachLengthY"
APP_DISTANCE_Z="SP_ApproachLengthZ"
APPROACH_SPEED_P1 = "SP_SpeedViaApproach"
APPROACH_SPEED_PTP = "SP_PtpSpeed"
P2_MOTION_TYPE = "SP_P2MotionType"
P2_SPEED = "SP_P2Speed"
CONTOUR_CUTTING_FEEDRATE = "Speed"
AW_ARC_ON_EVENT_UUID = "120173a6-d528-11e7-9296-cec278b6b50a"

# -------------------------------------------------------------------------------------------
# Event post init attributes
# Coordinate chain: contour start -> P2 (pierce) -> P1 (clearance).
# Travel order is P1 -> P2 -> original contour start.
POINT_DEFAULTS = (
 ("SP_P1OffsetX",0.0,"Offset P1 tangential"),
 ("SP_P1OffsetY",0.0,"Offset P1 bitangential"),
 ("SP_P1OffsetZ",0.05,"Offset P1 normal"),
 ("SP_P2OffsetX",-0.010,"Offset P2 tangential"),
 ("SP_P2OffsetY",0.0,"Offset P2 bitangential"),
 ("SP_P2OffsetZ",0.0,"Offset P2 normal"),
)

def PostInitAttributes(Operator):
   creator = Operator.GetAttribCreator()
   properties = USER_ATTRIBUTE | PROCESS_ATTRIBUTE
   motion = creator.AddEnum(APPROACH_MOTION_TYPE, APPROACH_MOTION_TYPE_LITERAL, "PTP", properties, "ApproachMotionType")
   speed = creator.AddDouble(APPROACH_SPEED_P1,0.3,0.01,1.0,0.01,properties,ATTRIB_SPEED,"SpeedViaApproach")
   ptp_speed = creator.AddDouble(APPROACH_SPEED_PTP,80.0,0.1,100.0,1.0,properties,ATTRIB_PERCENT,"SpeedViaApproach")
   p2_motion = creator.AddEnum(P2_MOTION_TYPE,["LIN"],"LIN",properties,"ApproachMotionType")
   p2_motion.SetReadOnly(True)
   p2_motion.SetVisibility(True)
   p2_speed = creator.AddDouble(P2_SPEED,0.05,0.001,1.0,0.001,properties,ATTRIB_SPEED,"SpeedViaApproach")
   p2_speed.SetVisibility(True)
   for attribute in (motion,speed,ptp_speed,p2_motion,p2_speed):
      attribute.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
   motion.SetVisibility(True)
   ptp_speed.SetVisibility(True)
   speed.SetVisibility(False)
   for name,value,caption in POINT_DEFAULTS:
      attribute = creator.AddDouble(name,value,-1.0,1.0,0.001,properties,ATTRIB_LENGTH,caption)
      attribute.SetVisibility(True)
      attribute.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
   UpdateSpeedVisibility(Operator)

from StraightPerpendicularSpeedUI import UpdateSpeedVisibility

def PostProcessAttributes(Operator):
   UpdateSpeedVisibility(Operator)

def PostCompute(Operator):
   logger = Operator.GetLoggerOperator()
   getter = Operator.GetAttribGetter()
   p1 = [getter.GetDouble("SP_P1Offset"+axis) for axis in "XYZ"]
   p2 = [getter.GetDouble("SP_P2Offset"+axis) for axis in "XYZ"]
   linear_speed = getter.GetDouble(APPROACH_SPEED_P1)
   ptp_speed = getter.GetDouble(APPROACH_SPEED_PTP)
   p2_speed = getter.GetDouble(P2_SPEED)
   cutting_speed = getter.GetDouble(CONTOUR_CUTTING_FEEDRATE)
   motion = getter.GetEnumIndex(APPROACH_MOTION_TYPE)
   if not all(math.isfinite(v) for v in p1+p2+[linear_speed,ptp_speed,p2_speed,cutting_speed]) or min(linear_speed,p2_speed,cutting_speed)<=0 or not 0 < ptp_speed <= 100 or motion not in (0,1):
      raise ValueError("Invalid Straight-perpendicular-approach offsets or speeds")
   app = 1.0 if getter.GetBool("Sys_Att_ApproachDirection") else -1.0
   flow = 1.0 if getter.GetBool("Sys_Att_ProcessFlowDirection") else -1.0
   p1[1] *= app*flow
   p2[1] *= app*flow
   clearance = Operator.GetRefTpElement().GetInitialPathMatrix()
   pierce = Operator.GetRefTpElement().GetInitialPathMatrix()
   if not clearance.IsValid() or not pierce.IsValid():
      raise ValueError("Invalid contour start frame")
   clearance.Translate(p2[0]+p1[0],p2[1]+p1[1],p2[2]+p1[2],True)
   pierce.Translate(p2[0],p2[1],p2[2],True)
   events = Operator.GetEventOperator()
   logger.LogInfo("Straight-perpendicular-approach: creating P1 clearance")
   tpe = Operator.MovePTP(clearance) if motion==0 else Operator.MoveLin(clearance)
   # Complete native accesses before appending the next generated point.
   Operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_APPROACHSTART)
   speed = events.AddSpeed(tpe,TPINSERTPOS_INSERTBEFORE)
   speed.SetPathType(EVENTPATHTYPE_POINTTOPOINT if motion==0 else EVENTPATHTYPE_CONTOUR)
   speed.SetUnit(ATTRIB_PERCENT if motion==0 else ATTRIB_SPEED)
   speed.SetSpeed(ptp_speed if motion==0 else linear_speed)
   del speed,tpe
   logger.LogInfo("Straight-perpendicular-approach: creating P2 pierce")
   tpe = Operator.MoveLin(pierce)
   Operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_APPROACHMID)
   # P1 -> P2 is always LIN and must never inherit the PTP percentage.
   speed = events.AddSpeed(tpe,TPINSERTPOS_INSERTBEFORE)
   speed.SetPathType(EVENTPATHTYPE_CONTOUR)
   speed.SetUnit(ATTRIB_SPEED)
   speed.SetSpeed(p2_speed)
   del speed
   speed = events.AddSpeed(tpe,TPINSERTPOS_INSERTAFTER)
   speed.SetPathType(EVENTPATHTYPE_CONTOUR)
   speed.SetUnit(ATTRIB_SPEED)
   speed.SetSpeed(cutting_speed)
   del speed
   Operator.SetTechnologyRequestId(Operator.GetRefTpElement(),TPETECHREQUESTID_APPROACHEND)
   logger.LogInfo("Straight-perpendicular-approach: adding Arc On after P2")
   AddP2Accuracy(events,tpe,after_distance=getter.GetDouble("FlybyWelding"))
   MarkAutoTrackingEvent(events.AddEvent(ST_EVENT_UUID,tpe,TPINSERTPOS_INSERTAFTER))  # before Arc On: later INSERTAFTER events sit closer to the tpe
   events.AddEvent(AW_ARC_ON_EVENT_UUID,tpe,TPINSERTPOS_INSERTAFTER)
   logger.LogInfo("Straight-perpendicular-approach: approach completed")

def PostOnAttribChanged(Operator):
   # Update for enum edits and restored local overrides, without changing values.
   UpdateSpeedVisibility(Operator)

def GetEventName():
   return "Straight-perpendicular-approach"
   
def GetEventUuId():
   return "d76967a9-c3c8-462c-8a96-771a55f61dc2"
   
def GetIconName():
   return "ToolpathApproach"
   
def GetExplodeCycle():
   return 0

def GetCycleExplodeBehavior():
   return CYCLE_EXPLODEIMMEDIATELY   
   
def GetMultipleCreationIsPossible():
   return 1
   
def GetEventType():
   return OLPEVENT_APPROACH

def GetCycleTranslationFlag():
   return CYCLETRANSLATION_TRANSYES

def GetCycleTranslationManualFlag():
   return CYCLETRANSLATION_TRANSYES

def GetCycleTranslationAutoFlag():
   return CYCLETRANSLATION_TRANSYES

def GetCycleRotationFlag():
   return CYCLEROTATION_ROTPATHTOOL

def GetCycleRotationAutoFlag():
   return CYCLEROTATION_ROTPATHTOOL

def GetCycleRotationManualFlag():
   return CYCLEROTATION_ROTPATHTOOL
   
def IsMachiningCycle():
   return False

def GetGroupName():
   return "TpdbIgnore"
   
def IsEnabled():
   return False