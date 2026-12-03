# -------------------------------------------------------------------------------------------
# Name: ArcOnEvent
# Description: Adds ArcOn program number to standard event
# Debugg info: E2@localhost:5254
# Author: Schoppenhauer
# Changelog:
#     Version: 1.0
#        Changed by: 
#        Date: 
# -------------------------------------------------------------------------------------------

from centypes import *
from cenpylib import *
import inspect, os, json
import sys
sys.dont_write_bytecode = True
sys.path.append(str(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))
import importlib
import PlasmaCuttingAttribs
importlib.reload(PlasmaCuttingAttribs)
from PlasmaCuttingAttribs import *

# -------------------------------------------------------------------------------------------
# general global definitions.
FILE_NAME = "ArcOnEvent.py: "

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

# Rule event attributes in tech
OTC_WELD_PRGNR_DEF = "OTC_WELD_PRGNR_DEF"
OTC_WELD_OFF_PRGNR_DEF = "OTC_WELD_OFF_PRGNR_DEF"
# event attributes
OTC_WELD_PRGNR = "OTC_WELD_PRGNR"
OTC_WELD_OFF_PRGNR = "OTC_WELD_OFF_PRGNR"
AW_SEAMTRACKING = "SeamTracking"

AW_SEAM_CALIBRATION_METHOD = "SeamCalibrationMethod"
AW_SEAMSEARCHING = "SeamSearching"
AW_SEAMFINDING = "SeamFinding"   
AW_SEAMTRACKING = "SeamTracking"

OTC_ARCON_JSON = "OTC_ARCON_JSON"

def GetEventName():
   return "ArcOnEvent"

# -------------------------------------------------------------------------------------------
# Event post init attributes

def PostInitAttributes(Operator: CENPyOlpEvent_AttribInitOperator):
   # get logger
   logging = Operator.GetLoggerOperator()
   # debug logging: create attributes
   logging.LogDebug(FILE_NAME + DEBUG_INIT_ATTRIBS_START)
   # get setter
   #attribSetter = Operator.GetAttribSetter()
   # get creator
   attribCreator = Operator.GetAttribCreator()
   # get getter
   attribGetter = Operator.GetAttribGetter()

   # Hide unused default event attributes ProgNumber
   w0 = attribGetter.GetAttributeByName("ProgNumber").SetVisibility(False)
   w1 = attribGetter.GetAttributeByName("WeaveFrequenz").SetVisibility(False)
   w2 = attribGetter.GetAttributeByName("WeaveWidth").SetVisibility(False)
   w3 = attribGetter.GetAttributeByName("WeaveTime1").SetVisibility(False)
   w4 = attribGetter.GetAttributeByName("WeaveTime2").SetVisibility(False)
   w5 = attribGetter.GetAttributeByName("WeaveOnOff").SetVisibility(False)

   weldOnProg = attribCreator.AddInteger(OTC_WELD_PRGNR, 1, 0, 999, GLOBAL_ATTRIBUTE | OPERATION_GROUP_ATTRIBUTE | OPERATION_ATTRIBUTE | PROCESS_ATTRIBUTE | USER_ATTRIBUTE, OTC_WELD_PRGNR)
   weldOffProg = attribCreator.AddInteger(OTC_WELD_OFF_PRGNR, 1, 0, 999, GLOBAL_ATTRIBUTE | OPERATION_GROUP_ATTRIBUTE | OPERATION_ATTRIBUTE | PROCESS_ATTRIBUTE | USER_ATTRIBUTE, OTC_WELD_OFF_PRGNR)
   CreatePlasmaAttributes(attribCreator, visible=False)
   arcOnJson = attribCreator.AddString(OTC_ARCON_JSON,'', USER_ATTRIBUTE | PROCESS_ATTRIBUTE, OTC_ARCON_JSON)
   arcOnJson.SetVisibility(False)
   logging.LogDebug(FILE_NAME + DEBUG_INIT_ATTRIBS_END)   

def PostProcessAttributes(Operator: CENPyOlpEvent_PEOperator):
   # get logger
   logging = Operator.GetLoggerOperator()
   # debug logging
   logging.LogDebug(FILE_NAME + DEBUG_POST_PROCESS_ATTRIB_START)
   try:
      # get attribute setter
      attribSetter = Operator.GetAttribSetter()
      # get attribute getter
      attribGetter = Operator.GetAttribGetter()
   except:
      logging.LogError(FILE_NAME + ERROR_ATTRIB_SETTER_GETTER)

   # YOUR CODE
   if (Operator.IsEventCreatedAutomatically() == True):
      attribSetter.SetInteger(OTC_WELD_PRGNR, attribGetter.GetInteger(OTC_WELD_PRGNR_DEF))
      attribSetter.SetInteger(OTC_WELD_OFF_PRGNR, attribGetter.GetInteger(OTC_WELD_OFF_PRGNR_DEF))
      CopyPlasmaDefaults(attribGetter, attribSetter)

   # put all ArcOn attribs in a dictionary and store it in a JSON string attrib for easy download
   arcOnInfo = {
      OTC_WELD_PRGNR: str(attribGetter.GetInteger(OTC_WELD_PRGNR)),
      OTC_WELD_OFF_PRGNR: str(attribGetter.GetInteger(OTC_WELD_OFF_PRGNR))
   }
   arcOnInfo.update(PlasmaJsonValues(attribGetter))
   attribSetter.SetString(OTC_ARCON_JSON, json.dumps(arcOnInfo))
   logging.LogDebug(FILE_NAME + attribGetter.GetString(OTC_ARCON_JSON))   
   pass

def PostOnAttribChanged(Operator: CENPyOlpEvent_AttribChangedOperator):
   # get logger
   logging = Operator.GetLoggerOperator()
   # debug logging
   logging.LogDebug(FILE_NAME + DEBUG_POST_PROCESS_ATTRIB_START)
   # get getter
   attribGetter = Operator.GetAttribGetter()
   # get setter
   attribSetter = Operator.GetAttribSetter()
   # get changed attribute
   changedAttrib = Operator.GetChangedAttributeName()

   ArcOnVisualize(Operator, changedAttrib)
   pass

#def ArcOnVisualize(Operator: CENPyOlpEvent_AttribChangedOperator, changedAttrib: str):   # Hide unused default event attributes
def ArcOnVisualize(Operator: CENPyOlpEvent_AttribChangedOperator, changedAttrib: str):   # Hide unused default event attributes
   # get attribute getter
   attribGetter = Operator.GetAttribGetter()
   # get changed attribute
   # changedAttrib = Operator.GetChangedAttributeName()

   # Hide unused default attributes
   attribGetter.GetAttributeByName("WeaveFrequenz").SetVisibility(False)
   attribGetter.GetAttributeByName("WeaveWidth").SetVisibility(False)
   attribGetter.GetAttributeByName("WeaveTime1").SetVisibility(False)
   attribGetter.GetAttributeByName("WeaveTime2").SetVisibility(False)

   # Mapped AS/AE parameters are only used without a condition file number
   if (changedAttrib == OTC_WELD_PRGNR) or (changedAttrib == ""):
      SetPlasmaVisibility(attribGetter, "", attribGetter.GetInteger(OTC_WELD_PRGNR) == 0)

# -------------------------------------------------------------------------------------------
# post event compute    
def PostCompute(Operator: CENPyOlpEvent_EventComputeOperator):
   # get logger
   logging = Operator.GetLoggerOperator()
   # debug logging: create attributes
   #logging.LogDebug(FILE_NAME + DEBUG_POST_EVENT_COMPUTE_START)
   # get getter
   attribGetter = Operator.GetAttribGetter()

   ArcOnVisualize(Operator, "")
   pass
