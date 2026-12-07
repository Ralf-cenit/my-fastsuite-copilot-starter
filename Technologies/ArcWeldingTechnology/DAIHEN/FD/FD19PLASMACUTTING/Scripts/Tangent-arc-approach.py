# Plasma lead-in event: Tangent-arc-approach. Registered only by the Welding work method.
from centypes import *
from PlasmaLeadInStrategies import initialize,compute
from StraightPerpendicularSpeedUI import UpdateSpeedVisibility

def PostInitAttributes(Operator):
    initialize(Operator,"TA","arc")

def PostProcessAttributes(Operator):
    UpdateSpeedVisibility(Operator)

def PostOnAttribChanged(Operator):
    UpdateSpeedVisibility(Operator)

def PostCompute(Operator):
    compute(Operator,"TA","arc")

def GetEventName():
    return "Tangent-arc-approach"

def GetEventUuId():
    return "0da7ec1f-33a4-5ce8-852a-92945a260b6f"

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