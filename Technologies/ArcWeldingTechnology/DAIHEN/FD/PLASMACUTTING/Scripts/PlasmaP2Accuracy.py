"""Accuracy autoevents shared by plasma approach and retract P2 points."""
from centypes import *
import math

def AddP2Accuracy(events, tpe, after_distance):
    if not math.isfinite(after_distance) or after_distance < 0:
        raise ValueError("Invalid Flyby distance")
    event = events.AddAccuracyEvent(tpe, TPINSERTPOS_INSERTBEFORE)
    event.SetPathType(EVENTPATHTYPE_CONTOUR)
    event.SetCriteria(ACCURACY_OFF)
    event.SetAccuracy(0.0)
    event = events.AddAccuracyEvent(tpe, TPINSERTPOS_INSERTAFTER)
    event.SetPathType(EVENTPATHTYPE_CONTOUR)
    event.SetCriteria(ACCURACY_DISTANCE)
    event.SetAccuracy(after_distance)
