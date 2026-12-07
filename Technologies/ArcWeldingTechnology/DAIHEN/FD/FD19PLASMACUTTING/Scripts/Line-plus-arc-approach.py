# Plasma lead-in event: Line-plus-arc-approach. Registered only by the Welding work method.
from centypes import *
from PlasmaLeadInStrategies import initialize,compute
from StraightPerpendicularSpeedUI import UpdateSpeedVisibility

def PostInitAttributes(Operator):
    initialize(Operator,"LA","line_arc")

def PostProcessAttributes(Operator):
    UpdateSpeedVisibility(Operator)

def PostOnAttribChanged(Operator):
    UpdateSpeedVisibility(Operator)

def PostCompute(Operator):
    compute(Operator,"LA","line_arc")

def GetEventName():
    return "Line-plus-arc-approach"

def GetEventUuId():
    return "7368c173-fdd4-5c51-87a7-76e8607f84f2"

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