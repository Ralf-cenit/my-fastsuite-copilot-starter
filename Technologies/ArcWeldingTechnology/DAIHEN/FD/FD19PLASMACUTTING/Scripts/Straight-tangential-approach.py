# Plasma lead-in event: Straight-tangential-approach. Registered only by the Welding work method.
from centypes import *
from PlasmaLeadInStrategies import initialize,compute
from StraightPerpendicularSpeedUI import UpdateSpeedVisibility

def PostInitAttributes(Operator):
    initialize(Operator,"SA","angled")

def PostProcessAttributes(Operator):
    UpdateSpeedVisibility(Operator)

def PostOnAttribChanged(Operator):
    UpdateSpeedVisibility(Operator)

def PostCompute(Operator):
    compute(Operator,"SA","angled")

def GetEventName():
    return "Straight-tangential-approach"

def GetEventUuId():
    return "28724dc8-a49e-5621-bfce-e1f2e23bf1f1"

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