# -------------------------------------------------------------------------------------------
# Name: ETEvent
# Description: ET (End Tracking) event, inserted before Arc Off by the retract events.
#              Creates the OTC_ET_* attributes and takes their values from the OTC_ET_*_DEF attributes.
# -------------------------------------------------------------------------------------------
from centypes import *
import sys, inspect, os
sys.dont_write_bytecode = True
sys.path.append(str(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))
from PlasmaCuttingAttribs import *

def GetEventName():
   return "ETEvent"

def GetEventUuId():
   return ET_EVENT_UUID

def GetIconName():
   return "COM_VisuOff"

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
   CreateTrackingEventAttributes(Operator.GetAttribCreator(), ET_ATTRIBS)

def PostProcessAttributes(Operator):
   if Operator.IsEventCreatedAutomatically():
      CopyPlasmaDefaults(Operator.GetAttribGetter(), Operator.GetAttribSetter(), ET_ATTRIBS)

def PostCompute(Operator):
   SetTrackingVisibility(Operator.GetAttribGetter(), "", ET_ATTRIBS)

def PostOnAttribChanged(Operator):
   if Operator.GetChangedAttributeName() == ET_ATTRIBS[0][0]:
      SetTrackingVisibility(Operator.GetAttribGetter(), "", ET_ATTRIBS)
