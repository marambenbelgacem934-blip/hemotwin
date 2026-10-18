from dataclasses import dataclass
from typing import Tuple, Dict, Any
@dataclass
class AlertState:
    current: str = "GREEN"
    since_h: float = 0.0

def evaluate(
    state: AlertState,
    t_h: float,
    p48: float,
    in_window: bool,
    fever_flag: bool,
    signal_quality: str,
    ess: float,
    marker: bool = False
) -> Tuple[AlertState, Dict[str, Any]]:
    """Evaluates twin nadir window + hardware fever state to determine clinical urgency."""
    
    
    if signal_quality == "poor" or ess < 50:
        alert_state = "UNKNOWN"
        patient_text = "Sensor quality low or model calibrating. If you feel unwell, contact your clinic."
        reason = f"UNKNOWN: quality={signal_quality}, ess={ess:.0f}"
        
    
    elif fever_flag and (p48 >= 0.10 or in_window):
        alert_state = "RED"
        patient_text = "EMERGENCY: Suspected Febrile Neutropenia. Proceed to Emergency Department for IV antibiotics."
        reason = f"RED: p48={p48:.2f}, in_window={in_window}, fever_flag=True"
        
    
    elif fever_flag and not in_window and p48 < 0.10:
        alert_state = "YELLOW"
        patient_text = "Mild temperature elevation detected. Hydrate and re-check in 30 minutes."
        reason = f"YELLOW: isolated fever, p48={p48:.2f}"
        
   
    elif not fever_flag and (p48 >= 0.10 or in_window):
        alert_state = "AMBER"
        patient_text = "You are entering your high-risk nadir window. Avoid crowds and keep sensor attached."
        reason = f"AMBER: nadir window active (p48={p48:.2f}), no fever"
        
   
    else:
        alert_state = "GREEN"
        patient_text = "Parameters normal. Lower-risk period."
        reason = "GREEN: normal baseline"

    state.current = alert_state
    info = {
        "state": alert_state,
        "patient_text": patient_text,
        "reason": reason
    }
    return state, info