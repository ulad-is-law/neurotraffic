import traci
import traci.constants as tc

# Параметры
SUMO_BINARY = "sumo"   # или "sumo" для без GUI
SUMONETWORK = r"Novgorod1.net.xml"
STEP_DELTA = 1              # секунды симуляции за шаг
CHECK_INTERVAL = 1          # проверять очереди каждые N шагов
MIN_PHASE_DURATION = 17      # минимальная длительность фазы (сек)
HYSTERESIS = 3              # порог для смены фазы (машин)

def build_phase_map(tls_id):
    """
    Возвращает mapping: phase_index -> список входных полос,
    которые идут на зелёный в этой фазе.
    """

    # 1. берём всю программу светофора
    logic = traci.trafficlight.getAllProgramLogics(tls_id)[0]
    phases = logic.phases

    # 2. связи (каждая связь соответствует сигналу)
    controlled_links = traci.trafficlight.getControlledLinks(tls_id)

    # controlled_links — список списков, каждый внутренний список
    # содержит переходы с одинаковым signalIndex

    phase_map = {}

    for phase_idx, ph in enumerate(phases):
        state = ph.state  # строка из G/y/r…

        lanes = set()

        for signalIndex, links in enumerate(controlled_links):
            # если сигналIndex в state = G или g — добавляем полосы
            if signalIndex < len(state) and state[signalIndex] in ("G", "g"):

                for (inLane, outLane, sigIdx) in links:
                    lanes.add(inLane)

        phase_map[phase_idx] = list(lanes)

    return phase_map

def measure_queue_for_phase(tls_id, phase_map):
    """
    Возвращает dict phase_index->queue_length (сумма машин на входных полосах)
    Теперь возвращает числовые индексы вместо строковых
    """
    q = {}
    for phase_idx, lanes in phase_map.items():
        total = 0
        for lane in lanes:
            try:
                total += traci.lane.getLastStepVehicleNumber(lane)
            except traci.TraCIException:
                # если lane неизвестна — игнорируем
                pass
        
        # Преобразуем строковый ключ в числовой если нужно
        if isinstance(phase_idx, str):
            # Пытаемся извлечь число из строки
            import re
            numbers = re.findall(r'\d+', phase_idx)
            if numbers:
                numeric_idx = int(numbers[0])
            else:
                # Используем хэш
                numeric_idx = abs(hash(phase_idx)) % 100
        else:
            numeric_idx = int(phase_idx)
            
        q[numeric_idx] = total
    return q

def choose_best_phase(tls_id, tls_phase_map):
    """Возвращает фазу с максимальной очередью и длину очереди"""
    q = measure_queue_for_phase(tls_id, tls_phase_map[tls_id])
    if not q:
        return None, 0
    best_phase = max(q, key=q.get)
    best_q = q[best_phase]
    return best_phase, best_q









