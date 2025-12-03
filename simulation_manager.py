
from algorithms import *
from utils import *
import traci
import traci.constants as tc
import sys
import os
import time


class SimulationManager:
    def __init__(self, sumo_config="sumo_config.sumocfg"):
        self.sumo_config = sumo_config
        self.is_running = False
        self.stats = []
        self.sumo_process = None
        self.traci_connection_label = 0  # Для уникальных имен соединений
        
    def start_simulation(self, algorithm="standart", debug=False, gui=True):
        """Запускает новую симуляцию"""
        if self.is_running:
            print("Simulation is already running. Stop it first.")
            return
        
        # Добавляем задержку для завершения предыдущего соединения
        time.sleep(0.5)
            
        self.is_running = True
        self.algorithm = algorithm
        self.debug = debug
        self.gui_enabled = gui  # Сохраняем информацию о GUI
        
        # Запускаем SUMO
        self._start_sumo(gui=gui)
        
        # Инициализация
        self.tls_list, self.tls_phase_map, self.last_switch_time = self._init_tls()
        self.step = 0
        
        print(f"Simulation started with {algorithm} algorithm, GUI: {gui}")
        
    def run_step(self, steps=1):
        """Выполняет указанное количество шагов симуляции"""
        if not self.is_running:
            print("Simulation is not running")
            return
            
        for _ in range(steps):
            try:
                if traci.simulation.getMinExpectedNumber() <= 0:
                    print("No more vehicles in simulation - closing SUMO")
                    self._close_sumo_gui()
                    self.stop_simulation()
                    return
                    
                traci.simulationStep()
                self.step += 1
                
                # Применяем алгоритм управления светофорами
                self._apply_algorithm()
                
                if self.debug:
                    self._debug_print()
            except traci.exceptions.TraCIException as e:
                print(f"TraCI error: {e}")
                self.stop_simulation()
                return
            except Exception as e:
                print(f"Unexpected error: {e}")
                self.stop_simulation()
                return
    
    def stop_simulation(self):
        """Останавливает симуляцию"""
        if self.is_running:
            try:
                traci.close()
                time.sleep(0.1)  # Небольшая задержка для закрытия соединения
            except:
                pass
            finally:
                self.is_running = False
                self.traci_connection_label += 1  # Увеличиваем для следующего соединения
                print(f"Simulation stopped at step {self.step}")
                
                # Если GUI было открыто, дополнительно проверяем закрытие
                if self.gui_enabled:
                    self._close_sumo_gui()
    
    def _close_sumo_gui(self):
        """Закрывает SUMO GUI окно, если оно открыто"""
        pass
        # try:
        #     # Для Windows
        #     if os.name == 'nt':
        #         os.system('taskkill /f /im sumo-gui.exe >nul 2>nul & taskkill /f /im sumo.exe >nul 2>nul')
        #     # Для Linux/Mac
        #     else:
        #         os.system('pkill -f sumo-gui >/dev/null 2>&1; pkill -f sumo >/dev/null 2>&1')
        #     time.sleep(1)  # Даем время на закрытие
        # except Exception as e:
        #     print(f"Warning: Could not close SUMO GUI: {e}")
    
    def restart_simulation(self, new_algorithm=None):
        """Перезапускает симуляцию"""
        print("Restarting simulation...")
        self.stop_simulation()
        
        time.sleep(1)  # Даем время на полное закрытие
        
        algorithm = new_algorithm if new_algorithm else self.algorithm
        self.start_simulation(algorithm=algorithm, debug=self.debug, gui=self.gui_enabled)
    
    def _apply_algorithm(self):
        """Применяет выбранный алгоритм управления светофорами"""
        for tls in self.tls_list:
            if self.algorithm == "adaptive_ds":
                adaptive_ds_logic(tls, self.step, self.last_switch_time, self.tls_phase_map)
            elif self.algorithm == "adaptive_gpt":
                adaptive_gpt_logic(tls, self.step, self.last_switch_time, self.tls_phase_map)
            # ... другие алгоритмы
    
    def _start_sumo(self, gui=True, route='generated_trips\\routes_1.rou.xml'):
        """Запуск SUMO и TraCI"""
        if gui:
            sumo_binary = 'sumo-gui'
        else:
            sumo_binary = 'sumo'
        
        # Создаем уникальное имя соединения
        connection_label = f"sumo_{self.traci_connection_label}"
        
        cmd = [
            sumo_binary, 
            "-n", SUMONETWORK, 
            "-r", route,
            "--step-length", str(STEP_DELTA), 
            "-W", 
            "--delay", "20", 
            "--gui-settings-file", "viewsettings.xml"
        ]
        
        if gui and sumo_binary.endswith("-gui"):
            cmd.append("--start")
        
        try:
            # Используем unique label для соединения
            traci.start(cmd, label=connection_label)
            traci.switch(connection_label)  # Переключаемся на это соединение
            print(f"TraCI connection established with label: {connection_label}")
        except traci.exceptions.TraCIException as e:
            if "already active" in str(e):
                print("Previous connection still active, forcing cleanup...")
                try:
                    traci.close()
                    time.sleep(0.5)
                    # Пробуем еще раз
                    traci.start(cmd, label=connection_label)
                    traci.switch(connection_label)
                except Exception as e2:
                    print(f"Error restarting SUMO after cleanup: {e2}")
                    self.is_running = False
                    raise
            else:
                print(f"Error starting SUMO: {e}")
                self.is_running = False
                raise
        except Exception as e:
            print(f"Error starting SUMO: {e}")
            self.is_running = False
            raise

    def _init_tls(self):
        """Получаем список светофоров и phase_map"""
        tls_list = traci.trafficlight.getIDList()
        tls_phase_map = {tls: build_phase_map(tls) for tls in tls_list}
        last_switch_time = {tls: -999 for tls in tls_list}
        return tls_list, tls_phase_map, last_switch_time
    
    def _debug_print(self):
        """Отладочный вывод информации о состоянии TLS"""
        print('================ОТЛАДКА================')
        print(self.last_switch_time)
        for tls in self.tls_list:
            current_phase = traci.trafficlight.getPhase(tls)
            phase_duration = self.step - self.last_switch_time[tls]
            q = measure_queue_for_phase(tls, self.tls_phase_map[tls])
            q_str = ", ".join([f"{ph}: {q_val}" for ph, q_val in q.items()])
            best_phase = max(q, key=q.get)
            best_q = q[best_phase]
            print(f"{tls}\n  Текущая фаза: {current_phase}\n  Длительность текущей фазы: {phase_duration} шагов\n"
                f"  Очереди по фазам: {q_str}\n  Лучшая фаза (макс. очередь): {best_phase} (очередь={best_q})")
            print("-" * 40)
        print('=============КОНЕЦ_ОТЛАДКИ=============')

# Обновленный пример использования
if __name__ == "__main__":
    manager = SimulationManager()
    
    # Запускаем несколько симуляций подряд
    algorithms = ["standart", "adaptive_ds", "adaptive_gpt", "neuro"]
    
    for algo in algorithms:
        print(f"\n{'='*50}")
        print(f"Testing {algo} algorithm")
        print('='*50)
        
        try:
            manager.start_simulation(algorithm=algo, debug=False, gui=True)
            
            # Запускаем на определенное количество шагов или до завершения
            max_steps = 9999
            for _ in range(max_steps):
                manager.run_step(steps=100)  # Выполняем по 100 шагов за раз
                if not manager.is_running:
                    break
            
            # Добавляем паузу между симуляциями
            if algo != algorithms[-1]:  # Если не последний алгоритм
                print("Waiting before next simulation...")
                time.sleep(2)
                
        except Exception as e:
            print(f"Error during {algo} simulation: {e}")
            manager.stop_simulation()
            time.sleep(2)  # Даем время на восстановление
            continue
                
    print("All simulations completed")
