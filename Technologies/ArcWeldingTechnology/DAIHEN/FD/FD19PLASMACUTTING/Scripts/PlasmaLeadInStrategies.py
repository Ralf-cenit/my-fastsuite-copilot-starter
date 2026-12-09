"""Shared implementation of the additional plasma lead-in events.

Local frame: X follows the contour tangent, Z is the surface normal.
Arc geometry follows the supplied ContourOnePointApproach example, not a
polygonal approximation. All distances/speeds use metres and metres/second.
"""
from centypes import *
from PlasmaP2Accuracy import AddP2Accuracy
from PlasmaCuttingAttribs import ST_EVENT_UUID, MarkAutoTrackingEvent
import math
from StraightPerpendicularSpeedUI import UpdateSpeedVisibility

ARC_ON_UUID = "120173a6-d528-11e7-9296-cec278b6b50a"
REFERENCE_TPE = 0  # EVENTTARGETTPE_REFERENCE, as used in the supplied example.

STRATEGIES = (
    ("Straight-tangential-approach", "SA", "angled"),
    ("Tangent-arc-approach", "TA", "arc"),
    ("Line-plus-arc-approach", "LA", "line_arc"),
)

def fields(prefix, kind):
    """(suffix, caption, default, minimum, maximum, unit, icon)."""
    result = [
        ("SpeedViaApproach", "SpeedViaApproach", .3, .01, 1., ATTRIB_SPEED, "Velocity"),
        ("PtpSpeed", "SpeedViaApproach", 80., .1, 100., ATTRIB_PERCENT, "Velocity"),
        ("P2Speed", "SpeedViaApproach", .05, .001, 1., ATTRIB_SPEED, "Velocity"),
    ]
    for axis, caption, default in zip("XYZ", ("tangential", "bitangential", "normal"), (0.,0.,.05)):
        result.append(("P1Offset"+axis, "Offset P1 "+caption, default, -1., 1., ATTRIB_LENGTH, "Offset"+axis))
    if kind == "angled":
        for axis, caption, default in zip("XYZ", ("tangential", "bitangential", "normal"), (0.,-0.010,0.)):
            result.append(("P2Offset"+axis,"Offset P2 "+caption,default,-1.,1.,ATTRIB_LENGTH,"Offset"+axis))
    else:
        result.append(("Radius","Lead-in radius",.011 if kind=="hole" else .010,.0001,1.,ATTRIB_LENGTH,"OLP_Param_MotionTypeCircular"))
        if kind == "line_arc":
            result.append(("StraightLength","Straight lead-in length",.010,.0001,1.,ATTRIB_LENGTH,"OffsetX"))
        if kind == "hole":
            result.append(("HoleRadius","Hole radius",.0315,.0001,1.,ATTRIB_LENGTH,"OLP_Param_MotionTypeCircular"))
    return result

def initialize(operator, prefix, kind):
    creator = operator.GetAttribCreator()
    props = USER_ATTRIBUTE | PROCESS_ATTRIBUTE
    motion = creator.AddEnum(prefix+"_ApproachMotionType",["PTP","LIN"],"PTP",props,"ApproachMotionType")
    motion.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    fixed = creator.AddEnum(prefix+"_P2MotionType",["LIN"],"LIN",props,"ApproachMotionType")
    fixed.SetReadOnly(True)
    fixed.SetVisibility(True)
    fixed.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    for suffix, caption, default, minimum, maximum, unit, icon in fields(prefix,kind):
        attribute = creator.AddDouble(prefix+"_"+suffix,default,minimum,maximum,.001,props,unit,caption)
        attribute.SetVisibility(suffix != "SpeedViaApproach")
        attribute.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    if kind != "angled":
        side = creator.AddEnum(prefix+"_Side",["In","Out"],"Out",props,"Lead-in side")
        side.SetVisibility(True)
        side.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    if kind != "angled":
        direction = creator.AddEnum(prefix+"_ArcDirection",["Clockwise","Counterclockwise"],"Counterclockwise",props,"Arc direction")
        direction.SetVisibility(True)
        direction.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    if kind != "angled":
        align = creator.AddEnum(prefix+"_LeadInAlign",["Left","Right"],"Left",props,"Lead-in align")
        align.SetVisibility(True)
        align.SetReComputeEnterState(ENTERSTATE_STARTWITHRULEEVENTS)
    UpdateSpeedVisibility(operator)

def geometry(kind, values, side=1., direction=None, outgoing=False, alignment=0):
    """Pure local geometry; clearance is relative to the piercing point.

    The arc endpoint is the original contour start (0,0,0). Use the opposite circle center at fixed entry/end points to reverse
    the quarter-circle traversal. Endpoint tangent is -side Y in this frame;
    actual alignment with the E2 contour must be checked in E2.
    """
    if alignment not in (0,1):raise ValueError("Invalid lead-in alignment")
    if alignment == 1:
        # Reflection across local Y changes X and reverses the signed sweep.
        flipped_direction = 1-direction if direction is not None else None
        result = geometry(kind,values,side,flipped_direction,outgoing,0)
        return {key:((-point[0],point[1],point[2]) if point is not None else None) for key,point in result.items()}
    if side not in (-1.,1.):
        raise ValueError("Invalid lead-in side")
    if kind == "angled":
        pierce = tuple(values["P2Offset"+axis] for axis in "XYZ")
        pierce = (pierce[0],pierce[1]*side,pierce[2])
        arc_start = via = None
    else:
        radius = values["Radius"]
        if radius <= 0:
            raise ValueError("Lead-in radius must be positive")
        if kind == "hole" and not 0 < radius < values["HoleRadius"]:
            raise ValueError("Hole lead-in radius must be smaller than the configured hole radius")
        arc_start = (-radius,side*radius,0.)
        # Reverse the quarter-circle traversal at the same endpoints.
        via = (-radius*(1.-1./math.sqrt(2.)),side*radius/math.sqrt(2.),0.)
        alternate_center = False
        if direction is not None:
            if direction not in (0,1):raise ValueError("Invalid arc direction")
            # Signed XY sweep seen from +Z: negative=CW, positive=CCW.
            current_cw = side > 0 if not outgoing else side < 0
            if current_cw != (direction == 0):
                alternate_center = True
                via = (-radius/math.sqrt(2.),side*radius*(1.-1./math.sqrt(2.)),0.)
        if kind == "line_arc":
            length = values["StraightLength"]
            if length <= 0:
                raise ValueError("Straight lead-in length must be positive")
            # Extend backward along the incoming tangent at arc_start.
            # Center (-R,0): incoming +X. Center (0,side*R): incoming -side Y.
            if alternate_center:
                pierce = (-radius,side*(radius+length),0.)
            else:
                pierce = (-radius-length,side*radius,0.)
        else:
            pierce = arc_start
    clearance_offset = tuple(values["P1Offset"+axis] for axis in "XYZ")
    clearance = (pierce[0]+clearance_offset[0],pierce[1]+side*clearance_offset[1],pierce[2]+clearance_offset[2])
    return {"clearance":clearance,"pierce":pierce,"arc_start":arc_start,"via":via}

def _matrix(operator, offset):
    matrix = operator.GetRefTpElement().GetInitialPathMatrix()
    if not matrix.IsValid():
        raise ValueError("Lead-in requires a valid contour start frame")
    matrix.Translate(offset[0],offset[1],offset[2],True)
    return matrix

def _speed(events, tpe, position, value, ptp=False):
    event = events.AddSpeed(tpe,position)
    event.SetPathType(EVENTPATHTYPE_POINTTOPOINT if ptp else EVENTPATHTYPE_CONTOUR)
    event.SetUnit(ATTRIB_PERCENT if ptp else ATTRIB_SPEED)
    event.SetSpeed(value)

def compute(operator, prefix, kind):
    getter = operator.GetAttribGetter()
    values = {suffix:getter.GetDouble(prefix+"_"+suffix) for suffix,*_ in fields(prefix,kind)}
    cutting = getter.GetDouble("Speed")
    mode = getter.GetEnumIndex(prefix+"_ApproachMotionType")
    if not all(math.isfinite(v) for v in list(values.values())+[cutting]):
        raise ValueError("Lead-in parameters must be finite")
    if mode not in (0,1) or not 0 < values["PtpSpeed"] <= 100 or min(values["SpeedViaApproach"],values["P2Speed"],cutting) <= 0:
        raise ValueError("Invalid lead-in motion or speed")
    side = (1. if getter.GetBool("Sys_Att_ApproachDirection") else -1.) * (1. if getter.GetBool("Sys_Att_ProcessFlowDirection") else -1.)
    if kind != "angled":
        index = getter.GetEnumIndex(prefix+"_Side")
        if index not in (0,1):
            raise ValueError("Invalid arc side")
        # Lead-in align now controls the local Y sign (mirror across X).
        align_index = getter.GetEnumIndex(prefix+"_LeadInAlign")
        if align_index not in (0,1):
            raise ValueError("Invalid lead-in alignment")
        side *= 1. if align_index==0 else -1.
    direction = getter.GetEnumIndex(prefix+"_ArcDirection") if kind != "angled" else None
    # Lead-in side now controls local X reflection (mirror across Y).
    alignment = index if kind != "angled" else 0
    points = geometry(kind,values,side,direction,alignment=alignment)
    # Construct frames before creating motions. Finish all native accesses on
    # each generated TPE before appending another (avoid stale native handles).
    clearance = _matrix(operator,points["clearance"])
    pierce = _matrix(operator,points["pierce"])
    join = _matrix(operator,points["arc_start"]) if kind=="line_arc" else None
    via = _matrix(operator,points["via"]) if points["via"] is not None else None
    events = operator.GetEventOperator()
    operator.SetTechnologyRequestId(operator.GetRefTpElement(),TPETECHREQUESTID_APPROACHEND)
    tpe = operator.MovePTP(clearance) if mode==0 else operator.MoveLin(clearance)
    operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_APPROACHSTART)
    _speed(events,tpe,TPINSERTPOS_INSERTBEFORE,values["PtpSpeed"] if mode==0 else values["SpeedViaApproach"],mode==0)
    del tpe
    tpe = operator.MoveLin(pierce)
    operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_APPROACHMID)
    _speed(events,tpe,TPINSERTPOS_INSERTBEFORE,values["P2Speed"])
    _speed(events,tpe,TPINSERTPOS_INSERTAFTER,cutting)
    AddP2Accuracy(events,tpe,after_distance=getter.GetDouble("FlybyWelding"))
    MarkAutoTrackingEvent(events.AddEvent(ST_EVENT_UUID,tpe,TPINSERTPOS_INSERTAFTER))  # before Arc On: later INSERTAFTER events sit closer to the tpe
    events.AddEvent(ARC_ON_UUID,tpe,TPINSERTPOS_INSERTAFTER)
    del tpe
    if kind == "line_arc":
        tpe = operator.MoveLin(join)
        operator.SetTechnologyRequestId(tpe,TPETECHREQUESTID_LEADINTPE)
        _speed(events,tpe,TPINSERTPOS_INSERTBEFORE,cutting)
        del tpe
    if via is not None:
        # Reuse the supplied CENIT example's native reference-motion override:
        # the last generated point -> original contour start becomes CIR.
        operator.OverwriteMotion(REFERENCE_TPE,MOTIONTYPE_CIR,via)

