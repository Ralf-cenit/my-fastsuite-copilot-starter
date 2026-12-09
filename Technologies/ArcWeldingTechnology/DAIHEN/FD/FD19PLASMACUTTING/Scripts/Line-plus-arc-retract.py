"""P1 contour end -> P2 (Arc Off) -> P3 clearance. Distances in metres."""
from centypes import *
from PlasmaP2Accuracy import AddP2Accuracy
from PlasmaCuttingAttribs import ET_EVENT_UUID, MarkAutoTrackingEvent
import math
from PlasmaLeadInStrategies import geometry
ARC_OFF_UUID = "68454C98-EA2F-47A7-BF62-EAB53818C6E9"
POINT_DEFAULTS = (
 ("LR_P2OffsetX",0.,"Offset P2 tangential"),
 ("LR_P2OffsetY",.010,"Offset P2 bitangential"),
 ("LR_P2OffsetZ",0.,"Offset P2 normal"),
 ("LR_P3OffsetX",0.,"Offset P3 tangential"),
 ("LR_P3OffsetY",0.,"Offset P3 bitangential"),
 ("LR_P3OffsetZ",.050,"Offset P3 normal"),
)
def PostInitAttributes(Operator):
    c=Operator.GetAttribCreator();props=USER_ATTRIBUTE | PROCESS_ATTRIBUTE
    for name,value,caption in POINT_DEFAULTS:
        a=c.AddDouble(name,value,-1.,1.,.001,props,ATTRIB_LENGTH,caption)
        a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddDouble("LR_LineOffsetY",.010,-1.,1.,.001,props,ATTRIB_LENGTH,"Linear offset bitangential")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddDouble("LR_Radius",.010,.0001,1.,.001,props,ATTRIB_LENGTH,"Lead-out radius")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddEnum("LR_Side",["Left","Right"],"Left",props,"Lead-out side")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddEnum("LR_ArcDirection",["Clockwise","Counterclockwise"],"Counterclockwise",props,"Arc direction")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    a=c.AddDouble("LR_ClearanceSpeed",.3,.001,1.,.001,props,ATTRIB_SPEED,"SpeedViaApproach")
    a.SetVisibility(True);a.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
def PostCompute(Operator):
    g=Operator.GetAttribGetter()
    p2=[g.GetDouble("LR_P2Offset"+axis) for axis in "XYZ"]
    p3=[g.GetDouble("LR_P3Offset"+axis) for axis in "XYZ"]
    clearance_speed=g.GetDouble("LR_ClearanceSpeed")
    if not all(math.isfinite(v) for v in p3+p2+[clearance_speed]) or clearance_speed<=0:
        raise ValueError("Invalid Straight overrun offsets or speeds")
    line_offset=g.GetDouble("LR_LineOffsetY")
    if not math.isfinite(line_offset):raise ValueError("Invalid linear lead-out offset")
    radius=g.GetDouble("LR_Radius")
    if not math.isfinite(radius) or radius<=0:raise ValueError("Invalid lead-out radius")
    side=1. if g.GetEnumIndex("LR_Side")==0 else -1.
    side *= (1. if g.GetBool("Sys_Att_ApproachDirection") else -1.) * (1. if g.GetBool("Sys_Att_ProcessFlowDirection") else -1.)
    # Reflect both the endpoint and via across the contour tangent.
    # Clearance remains relative to the corrected exit point.
    mirrored=geometry("arc",{"Radius":radius,"P1OffsetX":0.,"P1OffsetY":0.,"P1OffsetZ":0.},side,g.GetEnumIndex("LR_ArcDirection"),outgoing=True)
    p2=[mirrored["pierce"][0],line_offset+mirrored["pierce"][1],0.]
    via=Operator.GetRefTpElement().GetInitialPathMatrix()
    v=mirrored["via"];via.Translate(v[0],line_offset+v[1],v[2],True)
    # P2 is relative to contour end; P3 is relative to P2.
    end=Operator.GetRefTpElement().GetInitialPathMatrix()
    if not end.IsValid():raise ValueError("Invalid contour end frame")
    end.Translate(*p2,True)
    events=Operator.GetEventOperator()
    Operator.SetTechnologyRequestId(Operator.GetRefTpElement(),TPETECHREQUESTID_RETRACTMID)
    line=Operator.GetRefTpElement().GetInitialPathMatrix()
    line.Translate(0.,line_offset,0.,True)
    tpe=Operator.MoveLin(line)
    Operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_RETRACTMID)
    del tpe
    tpe=Operator.MoveCir(end,via)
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
   return "Line-plus-arc-retract"
   
def GetEventUuId():
   return "8ee63435-028a-5e5e-9c2d-530caa78c4e6"
   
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