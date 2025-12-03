from utils import choose_best_phase, measure_queue_for_phase, MIN_PHASE_DURATION, HYSTERESIS
import traci
import traci.constants as tc

def adaptive_gpt_logic(tls, step, last_switch_time, tls_phase_map):
    best_phase, best_q = choose_best_phase(tls, tls_phase_map)
    current_phase = traci.trafficlight.getPhase(tls)
    phase_duration = step - last_switch_time[tls]
    current_q = measure_queue_for_phase(tls, tls_phase_map[tls]).get(current_phase, 0)
    if phase_duration >= MIN_PHASE_DURATION and best_q > current_q + HYSTERESIS:
        traci.trafficlight.setPhase(tls, best_phase)
        last_switch_time[tls] = step