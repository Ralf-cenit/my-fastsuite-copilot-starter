# -------------------------------------------------------------------------------------------
# Name: STEvent
# Description: ST (Start Tracking) event, inserted after Arc On by the approach events.
#              Creates the OTC_ST_* attributes and takes their values from the OTC_ST_*_DEF attributes.
# -------------------------------------------------------------------------------------------
from centypes import *
import sys, inspect, os
sys.dont_write_bytecode = True
sys.path.append(str(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))
from PlasmaCuttingAttribs import *

def GetEventName():
   return "STEvent"

def GetEventUuId():
   return ST_EVENT_UUID

def GetIconName():
   return "COM_VisuOn"

def GetExplodeCycle():
   return 0

def IsMachiningCycle():
   return 0

def GetCycleExplodeBehavior():
   return CYCLE_EXPLODEFORBIDDEN

def GetCycleReferenceBehavior():
   return CYCLEREFBEHAVIOR_HIDDEN

def GetMultipleCreationIsPossible():
   return 1

def GetEventType():
   return OLPEVENT_OLP

def GetCycleTranslationAutoFlag():
   return CYCLETRANSLATION_TRANSNO

def GetCycleTranslationManualFlag():
   return CYCLETRANSLATION_TRANSNO

def GetCycleRotationAutoFlag():
   return CYCLEROTATION_ROTNO

def GetCycleRotationManualFlag():
   return CYCLEROTATION_ROTNO

def GetGroupName():
   return "OlpEvent"

def IsEnabled():
   return True

# -------------------------------------------------------------------------------------------
def PostInitAttributes(Operator):
   CreateTrackingEventAttributes(Operator.GetAttribCreator(), ST_ATTRIBS)

def PostProcessAttributes(Operator):
   if Operator.IsEventCreatedAutomatically():
      CopyPlasmaDefaults(Operator.GetAttribGetter(), Operator.GetAttribSetter(), ST_ATTRIBS)

def PostCompute(Operator):
   SetTrackingVisibility(Operator.GetAttribGetter(), "", ST_ATTRIBS)

def PostOnAttribChanged(Operator):
   if Operator.GetChangedAttributeName() == ST_ATTRIBS[0][0]:
      SetTrackingVisibility(Operator.GetAttribGetter(), "", ST_ATTRIBS)
