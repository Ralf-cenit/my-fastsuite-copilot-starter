"""
COPYRIGHT Cenit AG 2026
   DUCO Core 3.7 arc welding downloader, derived from the base downloader Duco_DC00.

   No DUCO arc welding script functions are verified yet; arc events are logged and
   skipped by the base class until their DUCO mapping is defined.
"""

from cenpydownload import *
from cenpyolpcore import *

import importlib
import sys, inspect, os
sys.dont_write_bytecode = True
sys.path.append(str(os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))))


def ensure_module_is_updated(module_name):
   if module_name in sys.modules:
      importlib.reload(sys.modules[module_name])
   else:
      importlib.import_module(module_name)

# import base class and define class name of the current download
ensure_module_is_updated('Duco_DC00')  # <---- Perform module force-reload in order to apply hot changes

from Duco_DC00 import Duco_DC00
DOWNLOAD_CLASS_NAME = "Duco_DC00_ArcWelding"


class Duco_DC00_ArcWelding(Duco_DC00):
   """DUCO Core 3.7 arc welding downloader."""

   def __init__(self) -> None:
      super().__init__()

   def Initialize(self, operator: DULPythonDownloadOperator):
      super().Initialize(operator)
      self.DevLogging("================= DUCO Arc Welding Download started =================")

   def HandleEvent(self, operator, motion: DULPythonMotion, event: DULPythonEvent):
      super().HandleEvent(operator, motion, event)
