from collections import defaultdict
from enum import Enum
import sys

from prompt_toolkit import Application

#from gui import SchedulerGUI

class SchedulingAlgorithm(Enum):
    FCFS = "FCFS"
    SJF = "SJF"
    PRIORITY = "Priority"
    ROUND_ROBIN = "Round Robin"
    SRTF = "SRTF"
    MLFQ = "MLFQ"

class CPUScheduler:
    def __init__(self,log_callback=None):
        self.log_callback = log_callback
        self.process_list = []
        self.running_processes = []
        self.execution_log = []
        self.current_time = 0
        self.current_algorithm = SchedulingAlgorithm.FCFS
        self.current_process = None
        self.simulation_running = False
        self.time_quantum = 2
        self.remaining_quantum = 0
        self.rr_queue = []
        self.completed_processes = []
        self.stats = defaultdict(lambda: defaultdict(int))
        self.last_switch_time = 0
        self.ready_queue = []
        self.adaptive_mode = False
        # New statistics tracking
        self.total_cpu_idle_time = 0
        self.completion_order = []
        self.algorithm_stats = {}
        self.mlfq_queues = [[], [], []]  # 3 priority queues for MLFQ
        self.mlfq_quantum = [8, 16, 32]  # Default quantum times for each queue
        self.current_queue_level = 0  # Current queue level for MLFQ
        self.current_process_time = 0  # Track current process time in MLFQ
        self.algorithm_changes = []  # Store algorithm changes
        self.process_queue_levels = {}  # Track which queue each process is in
    
    def add_process(self, pid, burst_time, priority, arrival_time=0):
        process = {
            "id": pid,
            "arrival": arrival_time,
            "burst": burst_time,
            "remaining": burst_time,
            "priority": priority,
            "start_time": None,
            "first_run": None,
            "completion_time": None,
            "in_queue": False,
            "waiting_time": 0,
            "running_time": 0,
            "queue_level": 0  # Start in highest priority queue
        }
        self.process_list.append(process)
        return process
    
    def remove_process(self, pid):
        self.process_list = [p for p in self.process_list if p["id"] != pid]
        self.running_processes = [p for p in self.running_processes if p["id"] != pid]
        self.rr_queue = [p for p in self.rr_queue if p["id"] != pid]
        self.completed_processes = [p for p in self.completed_processes if p["id"] != pid]
        
        if self.current_process and self.current_process["id"] == pid:
            self.current_process = None
            self.remaining_quantum = 0
        
        if pid in self.stats["waiting"]:
            del self.stats["waiting"][pid]
        if pid in self.stats["turnaround"]:
            del self.stats["turnaround"][pid]
        if pid in self.stats["response"]:
            del self.stats["response"][pid]
    
    def start_simulation(self):
        self.current_time = 0
        self.execution_log = []
        self.current_process = None
        self.rr_queue = []
        self.completed_processes = []
        self.stats = defaultdict(lambda: defaultdict(int))
        self.simulation_running = True
        self.last_switch_time = 0
        
        self.running_processes = []
        for p in self.process_list:
            process_copy = p.copy()
            process_copy["remaining"] = process_copy["burst"]
            process_copy["start_time"] = None
            process_copy["first_run"] = None
            process_copy["completion_time"] = None
            process_copy["in_queue"] = False
            process_copy["waiting_time"] = 0
            process_copy["running_time"] = 0
            self.running_processes.append(process_copy)
        
        # Initialize queue for Round Robin if that's the initial algorithm
        if self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
            initial_processes = [p for p in self.running_processes if p["arrival"] == 0]
            for p in initial_processes:
                self.rr_queue.append(p)
                p["in_queue"] = True
                
        if self.log_callback:
            self.log_callback(
                self.current_time,
                "-",
                f"Starting simulation with {self.current_algorithm.value} algorithm"
            )
    
    def pause_simulation(self):
        self.simulation_running = not self.simulation_running
    
    def reset_simulation(self):
        self.simulation_running = False
        self.current_time = 0
        self.execution_log = []
        self.current_process = None
        self.remaining_quantum = 0
        self.rr_queue = []
        self.completed_processes = []
        self.stats = defaultdict(lambda: defaultdict(int))
        self.total_cpu_idle_time = 0
        self.completion_order = []
        self.algorithm_stats = {}
        
        for p in self.process_list:
            p["remaining"] = p["burst"]
            p["start_time"] = None
            p["first_run"] = None
            p["completion_time"] = None
            p["in_queue"] = False
            p["waiting_time"] = 0
            p["running_time"] = 0
    
    def update_simulation(self):
        if not self.simulation_running:
            return
        
        self.current_time += 1
        
        # Track CPU idle time
        if not self.current_process:
            self.total_cpu_idle_time += 1
        
        # Check for new arrivals and modified processes
        new_arrivals = [p for p in self.process_list 
                      if p["arrival"] == self.current_time and 
                      not any(rp["id"] == p["id"] for rp in self.running_processes) and
                      not any(cp["id"] == p["id"] for cp in self.completed_processes)]
        
        # Update waiting time
        for p in self.running_processes:
            if p["arrival"] < self.current_time and p != self.current_process and p["remaining"] > 0:
                p["waiting_time"] += 1
        
        # Add new arrivals
        for p in new_arrivals:
            new_p = p.copy()
            new_p["remaining"] = new_p["burst"]
            new_p["waiting_time"] = 0
            new_p["running_time"] = 0
            new_p["in_queue"] = False
            self.running_processes.append(new_p)
            
            if self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
                new_p["in_queue"] = True
                self.rr_queue.append(new_p)
            
            if self.current_process:
                if (self.current_algorithm == SchedulingAlgorithm.SRTF and 
                    new_p["remaining"] < self.current_process["remaining"]):
                    self.current_process = None
                elif (self.current_algorithm == SchedulingAlgorithm.PRIORITY and 
                      new_p["priority"] < self.current_process["priority"]):
                    self.current_process = None
        
        # Get ready processes and update ready_queue for analysis
        self.ready_queue = [p for p in self.running_processes 
                          if p["remaining"] > 0 and p["arrival"] <= self.current_time]
        
        if not self.ready_queue:
            return
        
        # Adaptive algorithm switching (only if adaptive mode is enabled and after initial delay)
        if (self.adaptive_mode and 
            self.current_time >= 5 and  # Start checking after 5 time units
            self.current_time % 5 == 0 and  # Check every 5 time units
            self.current_time - self.last_switch_time >= 10):  # Ensure 10 time units between switches
            
            suggested_algo = self.analyze_workload()
            if suggested_algo and suggested_algo != self.current_algorithm:
                # Only switch if the suggested algorithm would be better
                should_switch = False
                
                # Define switching conditions
                if suggested_algo == SchedulingAlgorithm.SJF:
                    # Switch to SJF if many short processes are waiting
                    should_switch = sum(1 for p in self.ready_queue if p["remaining"] <= 3) >= 2
                elif suggested_algo == SchedulingAlgorithm.PRIORITY:
                    # Switch to Priority if high priority processes are waiting
                    should_switch = any(p["priority"] < 2 for p in self.ready_queue)
                elif suggested_algo == SchedulingAlgorithm.ROUND_ROBIN:
                    # Switch to RR if multiple long processes are waiting
                    should_switch = sum(1 for p in self.ready_queue if p["remaining"] > 4) >= 2
                
                if should_switch:
                    if self.log_callback:
                        self.log_callback(
                            self.current_time,
                            "-",
                            f"⚡ Adaptive switch from {self.current_algorithm.value} to {suggested_algo.value} - "
                            f"Workload analysis triggered change after {self.current_time - self.last_switch_time} time units"
                        )
                    
                    # Switch algorithm
                    self.current_algorithm = suggested_algo
                    self.last_switch_time = self.current_time
                    
                    # Reset state for new algorithm
                    self.current_process = None
                    self.remaining_quantum = self.time_quantum
                    
                    # If Round Robin, rebuild queue
                    if self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
                        self.rr_queue = [p for p in self.ready_queue]
                        for p in self.rr_queue:
                            p["in_queue"] = True
        
        # Process selection based on current algorithm
        if self.current_algorithm == SchedulingAlgorithm.MLFQ:
            self._mlfq_scheduling(self.ready_queue)
        elif self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
            self._round_robin_scheduling(self.ready_queue)
        elif self.current_algorithm == SchedulingAlgorithm.FCFS:
            self._fcfs_scheduling(self.ready_queue)
        elif self.current_algorithm == SchedulingAlgorithm.SJF:
            self._sjf_scheduling(self.ready_queue)
        elif self.current_algorithm == SchedulingAlgorithm.PRIORITY:
            self._priority_scheduling(self.ready_queue)
        elif self.current_algorithm == SchedulingAlgorithm.SRTF:
            self._srtf_scheduling(self.ready_queue)
        
        # Execute current process
        if self.current_process:
            self._execute_process()
    
    def _round_robin_scheduling(self, ready_processes):
        # Check if we need a new process (current finished or quantum expired)
        need_new_process = False
        
        if not self.current_process:
            need_new_process = True
        elif self.current_process["remaining"] == 0:
            # Process completed
            need_new_process = True
        elif self.remaining_quantum == 0:
            # Quantum expired, put current process back in queue if it has work left
            if self.current_process["remaining"] > 0:
                self.current_process["in_queue"] = True
                self.rr_queue.append(self.current_process)
                if self.log_callback:
                    self.log_callback(
                        self.current_time,
                        self.current_process["id"],
                        f"quantum expired - moving to back of queue (Round Robin)"
                    )
            need_new_process = True
        
        # Add any newly arrived ready processes to the end of the queue
        for p in ready_processes:
            if not p["in_queue"] and p not in self.rr_queue and p != self.current_process:
                p["in_queue"] = True
                self.rr_queue.append(p)
        
        if need_new_process:
            self.current_process = None
            if self.rr_queue:
                # Get next process from front of queue
                next_process = self.rr_queue.pop(0)
                next_process["in_queue"] = False
                self.current_process = next_process
                self.remaining_quantum = self.time_quantum - 1
                
                # Record first run time if this is the first time running
                if self.current_process["first_run"] is None:
                    self.current_process["first_run"] = self.current_time
                    
                if self.log_callback:
                    self.log_callback(
                        self.current_time,
                        self.current_process["id"],
                        f"selected - Next in Round Robin queue (Quantum: {self.time_quantum})"
                    )
        else:
            # Continue running current process
            self.remaining_quantum -= 1
    
    def _fcfs_scheduling(self, ready_processes):
        if not self.current_process or self.current_process["remaining"] == 0:
            self.current_process = min(ready_processes, key=lambda x: x["arrival"])
            if self.current_process["first_run"] is None:
                self.current_process["first_run"] = self.current_time
            if self.log_callback:
                self.log_callback(
                    self.current_time,
                    self.current_process["id"],
                    "selected - First in the queue (FCFS)"
                )
    
    def _sjf_scheduling(self, ready_processes):
        if not self.current_process or self.current_process["remaining"] == 0:
            self.current_process = min(ready_processes, key=lambda x: (x["burst"], x["arrival"]))
            if self.current_process["first_run"] is None:
                self.current_process["first_run"] = self.current_time
            if self.log_callback:
                self.log_callback(
                    self.current_time,
                    self.current_process["id"],
                    "selected - Shortest job first (SJF)"
                )
    
    def _priority_scheduling(self, ready_processes):
        highest_priority = min(ready_processes, key=lambda x: (x["priority"], x["arrival"]))
        if (not self.current_process or 
            self.current_process["remaining"] == 0 or 
            highest_priority["priority"] < self.current_process["priority"]):
            self.current_process = highest_priority
            if self.current_process["first_run"] is None:
                self.current_process["first_run"] = self.current_time
            if self.log_callback:
                self.log_callback(
                    self.current_time,
                    self.current_process["id"],
                    "selected - Highest priority process"
                )
    
    def _srtf_scheduling(self, ready_processes):
        shortest = min(ready_processes, key=lambda x: (x["remaining"], x["arrival"]))
        if (not self.current_process or 
            self.current_process["remaining"] == 0 or 
            shortest["remaining"] < self.current_process["remaining"]):
            self.current_process = shortest
            if self.current_process["first_run"] is None:
                self.current_process["first_run"] = self.current_time
            if self.log_callback:
                self.log_callback(
                    self.current_time,
                    self.current_process["id"],
                    "selected - Shortest remaining time"
                )
    
    def _execute_process(self):
        self.current_process["remaining"] -= 1
        self.current_process["running_time"] += 1
        
        # Update execution log
        if self.execution_log and self.execution_log[-1][0] == self.current_process["id"]:
            last = self.execution_log[-1]
            self.execution_log[-1] = (last[0], last[1], last[2] + 1)
        else:
            self.execution_log.append((self.current_process["id"], self.current_time - 1, 1))
        
        # Check for completion
        if self.current_process["remaining"] == 0:
            self._process_completion()
    
    def _process_completion(self):
        pid = self.current_process["id"]
        arrival = self.current_process["arrival"]
        burst = self.current_process["burst"]
        first_run = self.current_process["first_run"]
        completion = self.current_time
        
        # Calculate basic stats with max to prevent negative values
        turnaround_time = max(0, completion - arrival)
        waiting_time = max(0, (completion - arrival) - burst)
        response_time = max(0, first_run - arrival) if first_run is not None else 0
        
        if self.log_callback:
            self.log_callback(
                self.current_time,
                pid,
                f"completed - Turnaround: {turnaround_time}, Waiting: {waiting_time}, Response: {response_time}"
            )
        
        self.stats["turnaround"][pid] = turnaround_time
        self.stats["waiting"][pid] = waiting_time
        self.stats["response"][pid] = response_time
        
        # Track completion order
        self.completion_order.append({
            "pid": pid,
            "completion_time": completion,
            "turnaround_time": turnaround_time,
            "waiting_time": waiting_time,
            "response_time": response_time,
            "algorithm": self.current_algorithm.value
        })
        
        self.completed_processes.append(self.current_process)
        self.running_processes = [p for p in self.running_processes if p["id"] != pid]
        
        if self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
            self.rr_queue = [p for p in self.rr_queue if p["id"] != pid]
        
        self.current_process = None
        self.remaining_quantum = 0
    
    def get_simulation_stats(self):
        if not self.completed_processes:
            return None
            
        total_time = self.current_time
        active_time = total_time - self.total_cpu_idle_time
        
        # Calculate statistics for current algorithm
        current_algo = self.current_algorithm.value
        if current_algo not in self.algorithm_stats:
            self.algorithm_stats[current_algo] = {
                "completed_processes": 0,
                "total_waiting": 0,
                "total_turnaround": 0,
                "total_response": 0
            }
            
        # Update algorithm-specific stats
        for process in self.completion_order:
            algo = process["algorithm"]
            if algo not in self.algorithm_stats:
                self.algorithm_stats[algo] = {
                    "completed_processes": 0,
                    "total_waiting": 0,
                    "total_turnaround": 0,
                    "total_response": 0
                }
            self.algorithm_stats[algo]["completed_processes"] += 1
            self.algorithm_stats[algo]["total_waiting"] += process["waiting_time"]
            self.algorithm_stats[algo]["total_turnaround"] += process["turnaround_time"]
            self.algorithm_stats[algo]["total_response"] += process["response_time"]
        
        # Calculate overall statistics
        stats = {
            "overall": {
                "avg_waiting": sum(self.stats["waiting"].values()) / len(self.completed_processes),
                "avg_turnaround": sum(self.stats["turnaround"].values()) / len(self.completed_processes),
                "avg_response": sum(self.stats["response"].values()) / len(self.completed_processes),
                "cpu_utilization": (active_time / total_time) * 100 if total_time > 0 else 0,
                "throughput": len(self.completed_processes) / total_time if total_time > 0 else 0,
            },
            "algorithms": {},
            "completion_order": self.completion_order,
            "detailed_stats": {
                pid: {
                    "waiting": self.stats["waiting"][pid],
                    "turnaround": self.stats["turnaround"][pid],
                    "response": self.stats["response"][pid]
                } for pid in self.stats["waiting"]
            }
        }
        
        # Calculate per-algorithm statistics
        for algo, algo_stats in self.algorithm_stats.items():
            completed = algo_stats["completed_processes"]
            if completed > 0:
                stats["algorithms"][algo] = {
                    "avg_waiting": algo_stats["total_waiting"] / completed,
                    "avg_turnaround": algo_stats["total_turnaround"] / completed,
                    "avg_response": algo_stats["total_response"] / completed,
                    "completed_processes": completed
                }
        
        return stats

    def analyze_workload(self):
        if not self.ready_queue:
            return None

        # Count processes with different characteristics
        short_burst_count = sum(1 for p in self.ready_queue if p["remaining"] <= 4)
        long_burst_count = len(self.ready_queue) - short_burst_count

        # Calculate I/O bound ratio based on remaining time
        io_bound_ratio = sum(1 for p in self.ready_queue if p["remaining"] <= 3) / len(self.ready_queue)
        
        # Decision logic with more strict conditions
        if io_bound_ratio >= 0.6 and len(self.ready_queue) >= 2:  # At least 60% are I/O bound and have minimum 2 processes
            return SchedulingAlgorithm.SJF  # I/O bound – go for SJF
        elif len(self.ready_queue) >= 3 and any(p["priority"] < 2 for p in self.ready_queue):  # More strict priority condition
            return SchedulingAlgorithm.PRIORITY
        elif long_burst_count >= 2 and long_burst_count > short_burst_count:  # Need at least 2 long processes
            return SchedulingAlgorithm.ROUND_ROBIN  # Fair for long jobs
        else:
            return SchedulingAlgorithm.FCFS

    def set_mlfq_quantum(self, level, quantum):
        if 0 <= level < len(self.mlfq_queues):
            self.mlfq_quantum[level] = quantum
            
    def _mlfq_scheduling(self, ready_processes):
        # Add new ready processes to highest priority queue
        for process in ready_processes:
            if not process["in_queue"] and process["remaining"] > 0 and \
               not any(process in q for q in self.mlfq_queues) and \
               process != self.current_process:
                process["in_queue"] = True
                process["queue_level"] = 0  # Start in highest priority queue
                self.mlfq_queues[0].append(process)
                if self.log_callback:
                    self.log_callback(
                        self.current_time,
                        process["id"],
                        f"Added to Q0 (highest priority)"
                    )

        # If we have a current process, check if its quantum has expired
        if self.current_process:
            self.current_process_time += 1
            if self.current_process_time >= self.mlfq_quantum[self.current_queue_level]:
                # Quantum expired, demote process if not in lowest queue
                if self.current_process["remaining"] > 0:
                    next_level = min(self.current_queue_level + 1, len(self.mlfq_queues) - 1)
                    self.current_process["queue_level"] = next_level
                    self.current_process["in_queue"] = True
                    self.mlfq_queues[next_level].append(self.current_process)
                    if self.log_callback:
                        self.log_callback(
                            self.current_time,
                            self.current_process["id"],
                            f"Quantum expired - demoted to Q{next_level}"
                        )
                self.current_process = None
                self.current_process_time = 0

        # If no current process, select from highest non-empty queue
        if not self.current_process:
            for level in range(len(self.mlfq_queues)):
                if self.mlfq_queues[level]:
                    self.current_process = self.mlfq_queues[level].pop(0)
                    self.current_queue_level = level
                    self.current_process_time = 0
                    self.current_process["in_queue"] = False
                    if self.current_process["first_run"] is None:
                        self.current_process["first_run"] = self.current_time
                    if self.log_callback:
                        self.log_callback(
                            self.current_time,
                            self.current_process["id"],
                            f"Selected from Q{level}"
                        )
                    break

    def set_algorithm(self, algorithm: SchedulingAlgorithm):
        """Store algorithm change with timestamp"""
        if self.current_algorithm != algorithm:
            change = {
                "time": self.current_time,
                "from": self.current_algorithm,
                "to": algorithm,
                "type": "manual"
            }
            self.algorithm_changes.append(change)
            self.current_algorithm = algorithm
            if self.log_callback:
                self.log_callback(self.current_time, "-", f"Algorithm manually changed from {change['from'].value} to {change['to'].value}")

    def get_algorithm_changes(self):
        """Return the list of algorithm changes"""
        return self.algorithm_changes

    def _update_mlfq_queue_level(self, process):
        """Update the queue level of a process in MLFQ scheduling"""
        # Remove from current queue
        for queue in self.mlfq_queues:
            if process in queue:
                queue.remove(process)
                break
            
        # Add to appropriate queue based on priority
        queue_level = min(process["priority"], len(self.mlfq_queues) - 1)
        self.mlfq_queues[queue_level].append(process)
        process["queue_level"] = queue_level

    def modify_process(self, pid, new_burst, new_priority, new_arrival=None):
        """Modify a process's parameters during simulation"""
        # Find the process in running processes
        process = next((p for p in self.running_processes if p["id"] == pid), None)
        if not process:
            return False
            
        # Store old values for logging
        old_burst = process["burst"]
        old_priority = process["priority"]
        
        # Update process parameters
        if new_arrival is not None and process["start_time"] is None:
            process["arrival"] = new_arrival
            
        # Update burst time and remaining time
        if new_burst > process["running_time"]:
            old_burst = process["burst"]
            process["burst"] = new_burst
            # Calculate new remaining time based on progress
            progress_ratio = process["running_time"] / old_burst if old_burst > 0 else 0
            new_remaining = new_burst - (new_burst * progress_ratio)
            process["remaining"] = max(1, int(new_remaining))
            
            # Update completion time estimate
            if process["start_time"] is not None:
                process["completion_time"] = process["start_time"] + process["remaining"]
            
        process["priority"] = new_priority
        
        # Also update the process in process_list to maintain consistency
        original_process = next((p for p in self.process_list if p["id"] == pid), None)
        if original_process:
            original_process["burst"] = new_burst
            original_process["priority"] = new_priority
            original_process["remaining"] = process["remaining"]
            if new_arrival is not None:
                original_process["arrival"] = new_arrival
        
        # If this is the current process, update scheduler state
        if self.current_process and self.current_process["id"] == pid:
            self.current_process = process
            # For Round Robin, update quantum if needed
            if self.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
                self.remaining_quantum = min(self.remaining_quantum, self.time_quantum)
                
            # Update execution log for the current process
            if self.execution_log and self.execution_log[-1][0] == pid:
                last_entry = self.execution_log[-1]
                self.execution_log[-1] = (pid, last_entry[1], process["remaining"])
                
        # Log the modification
        if self.log_callback:
            self.log_callback(
                self.current_time,
                pid,
                f"modified - Burst: {old_burst}->{new_burst}, Priority: {old_priority}->{new_priority}, Remaining: {process['remaining']}"
            )
            
        return True
    