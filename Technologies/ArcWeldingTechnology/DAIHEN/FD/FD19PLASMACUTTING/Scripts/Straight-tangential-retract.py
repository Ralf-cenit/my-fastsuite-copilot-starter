"""P1 contour end -> P2 (Arc Off) -> P3 clearance. Distances in metres."""
from centypes import *
from PlasmaP2Accuracy import AddP2Accuracy
from PlasmaCuttingAttribs import ET_EVENT_UUID, MarkAutoTrackingEvent
import math
ARC_OFF_UUID = "68454C98-EA2F-47A7-BF62-EAB53818C6E9"
POINT_DEFAULTS = (
 ("SO_P2OffsetX",0.,"Offset P2 tangential"),
 ("SO_P2OffsetY",.010,"Offset P2 bitangential"),
 ("SO_P2OffsetZ",0.,"Offset P2 normal"),
 ("SO_P3OffsetX",0.,"Offset P3 tangential"),
 ("SO_P3OffsetY",0.,"Offset P3 bitangential"),
 ("SO_P3OffsetZ",.050,"Offset P3 normal"),
)
def PostInitAttributes(Operator):
    c=Operator.GetAttribCreator();props=USER_ATTRIBUTE | PROCESS_ATTRIBUTE
    for name,value,caption in POINT_DEFAULTS:
        a=c.AddDouble(name,value,-1.,1.,.001,props,ATTRIB_LENGTH,caption)
        a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddDouble("SO_ClearanceSpeed",.3,.001,1.,.001,props,ATTRIB_SPEED,"SpeedViaApproach")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
def PostCompute(Operator):
    g=Operator.GetAttribGetter()
    p2=[g.GetDouble("SO_P2Offset"+axis) for axis in "XYZ"]
    p3=[g.GetDouble("SO_P3Offset"+axis) for axis in "XYZ"]
    clearance_speed=g.GetDouble("SO_ClearanceSpeed")
    if not all(math.isfinite(v) for v in p3+p2+[clearance_speed]) or clearance_speed<=0:
        raise ValueError("Invalid Straight overrun offsets or speeds")
    # P2 is relative to contour end; P3 is relative to P2.
    end=Operator.GetRefTpElement().GetInitialPathMatrix()
    if not end.IsValid():raise ValueError("Invalid contour end frame")
    end.Translate(*p2,True)
    events=Operator.GetEventOperator()
    Operator.SetTechnologyRequestId(Operator.GetRefTpElement(),TPETECHREQUESTID_RETRACTMID)
    tpe=Operator.MoveLin(end)
    Operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_RETRACTSTART)
    AddP2Accuracy(events,tpe,after_distance=0.005)
    # Apply P3 clearance speed after the Arc Off target, not on arrival at P2.
    speed=events.AddSpeed(tpe,TPINSERTPOS_INSERTAFTER)
    speed.SetPathType(EVENTPATHTYPE_CONTOUR);speed.SetUnit(ATTRIB_SPEED);speed.SetSpeed(clearance_speed)
    del speed
    events.AddEvent(ARC_OFF_UUID,tpe,TPINSERTPOS_INSERTAFTER)
    MarkAutoTrackingEvent(events.AddEvent(ET_EVENT_UUID,tpe,TPINSERTPOS_INSERTAFTER))  # after Arc Off: sits closer to the tpe, i.e. before Arc Off
    del tpe
    # Reacquire the reference after native P2/event creation.
    clearance=Operator.GetRefTpElement().GetInitialPathMatrix()
    if not clearance.IsValid():raise ValueError("Invalid P3 clearance reference frame")
    clearance.Translate(p2[0]+p3[0],p2[1]+p3[1],p2[2]+p3[2],True)
    tpe=Operator.MoveLin(clearance)
    Operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_RETRACTEND)
def PostProcessAttributes(Operator):pass
def PostOnAttribChanged(Operator):pass

def GetEventName():
   return "Straight-tangential-retract"
   
def GetEventUuId():
   return "4db5eca9-e548-5d61-bf03-56d0fc565c7c"
   
def GetIconName():
   return "ToolpathRetract"
   
def GetExplodeCycle():
   return 0

def GetCycleExplodeBehavior():
   return CYCLE_EXPLODEIMMEDIATELY   
   
def GetMultipleCreationIsPossible():
   return 1
   
def GetEventType():
   return OLPEVENT_RETRACT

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