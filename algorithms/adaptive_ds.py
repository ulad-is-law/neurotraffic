from utils import choose_best_phase, measure_queue_for_phase, MIN_PHASE_DURATION, HYSTERESIS, CHECK_INTERVAL
import re
import traci
import traci.constants as tc

def adaptive_ds_logic(tls_id, step, last_switch_time, tls_phase_map):
    """Логика адаптивного DS алгоритма"""
    if step % CHECK_INTERVAL != 0:
        return

    current_phase_index = traci.trafficlight.getPhase(tls_id)
    phase_queues = measure_queue_for_phase(tls_id, tls_phase_map[tls_id])
    program = traci.trafficlight.getCompleteRedYellowGreenDefinition(tls_id)[0]
    num_phases = len(program.phases)

    numeric_phase_queues = {}
    for key, value in phase_queues.items():
        try:
            if isinstance(key, str):
                numbers = re.findall(r'\d+', key)
                numeric_key = int(numbers[0]) % num_phases if numbers else hash(key) % num_phases
            else:
                numeric_key = int(key) % num_phases
            numeric_phase_queues[numeric_key] = value
        except:
            continue

    if numeric_phase_queues:
        max_phase = max(numeric_phase_queues, key=numeric_phase_queues.get)
        max_len = numeric_phase_queues[max_phase]
        current_len = numeric_phase_queues.get(current_phase_index % num_phases, 0)

        if max_phase != current_phase_index and max_len > current_len + HYSTERESIS \
                and step - last_switch_time[tls_id] >= MIN_PHASE_DURATION:
            traci.trafficlight.setPhase(tls_id, max_phase)
            last_switch_time[tls_id] = step

        elif max_len == 0 and step - last_switch_time[tls_id] >= MIN_PHASE_DURATION * 2:
            next_phase = (current_phase_index + 1) % num_phases
            traci.trafficlight.setPhase(tls_id, next_phase)
            last_switch_time[tls_id] = step