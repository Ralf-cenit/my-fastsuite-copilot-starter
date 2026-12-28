# Shared, idempotent visibility handling for event/defaults callbacks.
def UpdateSpeedVisibility(Operator):
    UpdateSpeedVisibilityFromGetter(Operator.GetAttribGetter())

def UpdateSpeedVisibilityFromGetter(getter):
    if getter is None:
        return
    for prefix in ("SI","SP","SA","TA","LA","HA"):
        motion = getter.GetAttributeEnumByName(prefix+"_ApproachMotionType")
        if not motion.IsValid():
            continue
        value = motion.GetValue()
        if value not in ("PTP", "LIN"):
            continue
        for name, visible in ((prefix+"_PtpSpeed",value=="PTP"),(prefix+"_SpeedViaApproach",value=="LIN")):
            attribute = getter.GetAttributeByName(name)
            if attribute.IsValid() and attribute.GetVisibility() != visible:
                attribute.SetVisibility(visible)
