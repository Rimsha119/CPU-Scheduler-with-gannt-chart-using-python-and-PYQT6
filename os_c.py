from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget, QLabel, QLineEdit, QHBoxLayout, QComboBox
)
import sys
import pyqtgraph as pg
from PyQt6.QtCore import QTimer
from collections import defaultdict
from PyQt6.QtGui import QColor

class SchedulerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interactive Scheduling Simulator")
        self.setGeometry(100, 100, 1000, 800)

        # Initialize data structures
        self.process_list = []
        self.running_processes = []
        self.execution_log = []
        self.current_time = 0
        self.current_algorithm = "FCFS"
        self.current_process = None
        self.simulation_running = False
        self.time_quantum = 2  # For Round Robin
        self.remaining_quantum = 0  # For Round Robin
        self.rr_index = 0  # For Round Robin

        # Setup UI
        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()

        # Process Input Section
        input_layout = QHBoxLayout()
        self.process_id = QLineEdit(placeholderText="Process ID")
        self.burst_time = QLineEdit(placeholderText="Burst Time")
        self.priority = QLineEdit(placeholderText="Priority (lower=higher)")
        self.arrival_time = QLineEdit(placeholderText="Arrival Time (optional)")
        
        input_layout.addWidget(self.process_id)
        input_layout.addWidget(self.burst_time)
        input_layout.addWidget(self.priority)
        input_layout.addWidget(self.arrival_time)

        # Control Buttons
        button_layout = QHBoxLayout()
        self.add_process_btn = QPushButton("Add Process")
        self.add_process_btn.clicked.connect(self.add_process)
        self.remove_process_btn = QPushButton("Remove Selected")
        self.remove_process_btn.clicked.connect(self.remove_process)
        button_layout.addWidget(self.add_process_btn)
        button_layout.addWidget(self.remove_process_btn)

        # Process Table
        self.process_table = QTableWidget()
        self.process_table.setColumnCount(6)
        self.process_table.setHorizontalHeaderLabels(["Queue", "ID", "Arrival", "Burst", "Remaining", "Priority"])
        self.process_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        # Algorithm Selection
        algorithm_layout = QHBoxLayout()
        self.algorithm_label = QLabel("Scheduling Algorithm:")
        self.algorithm_dropdown = QComboBox()
        self.algorithm_dropdown.addItems(["FCFS", "SJF", "Priority", "Round Robin", "SRTF"])
        self.algorithm_dropdown.currentTextChanged.connect(self.set_algorithm)
        
        self.quantum_label = QLabel("Time Quantum:")
        self.quantum_input = QLineEdit("2")
        self.quantum_input.setMaximumWidth(50)
        self.quantum_input.textChanged.connect(self.update_quantum)
        
        algorithm_layout.addWidget(self.algorithm_label)
        algorithm_layout.addWidget(self.algorithm_dropdown)
        algorithm_layout.addWidget(self.quantum_label)
        algorithm_layout.addWidget(self.quantum_input)
        algorithm_layout.addStretch()

        # Simulation Controls
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton("Start Simulation")
        self.start_btn.clicked.connect(self.start_simulation)
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.pause_simulation)
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.clicked.connect(self.reset_simulation)
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.pause_btn)
        control_layout.addWidget(self.reset_btn)

        # Time Display
        self.time_label = QLabel("Current Time: 0")
        
        # Gantt Chart
        self.gantt_chart = pg.PlotWidget()
        self.gantt_chart.setLabels(left="Processes", bottom="Time")
        self.gantt_chart.showGrid(x=True, y=True)
        self.gantt_chart.setMinimumHeight(300)

        # Stats Display
        self.stats_layout = QHBoxLayout()
        self.avg_waiting_label = QLabel("Avg Waiting: -")
        self.avg_turnaround_label = QLabel("Avg Turnaround: -")
        self.avg_response_label = QLabel("Avg Response: -")
        self.stats_layout.addWidget(self.avg_waiting_label)
        self.stats_layout.addWidget(self.avg_turnaround_label)
        self.stats_layout.addWidget(self.avg_response_label)

        # Detailed stats table
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(4)
        self.stats_table.setHorizontalHeaderLabels(["Process", "Waiting", "Turnaround", "Response"])
        self.stats_table.setMaximumHeight(150)

        # Assemble layout
        layout.addLayout(input_layout)
        layout.addLayout(button_layout)
        layout.addWidget(QLabel("Process Queue:"))
        layout.addWidget(self.process_table)
        layout.addLayout(algorithm_layout)
        layout.addLayout(control_layout)
        layout.addWidget(self.time_label)
        layout.addWidget(QLabel("Gantt Chart:"))
        layout.addWidget(self.gantt_chart)
        layout.addLayout(self.stats_layout)
        layout.addWidget(QLabel("Detailed Statistics:"))
        layout.addWidget(self.stats_table)

        central_widget.setLayout(layout)

        # Timer setup
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_simulation)
        self.timer.setInterval(500)  # Update every 500ms for better visualization

    def set_algorithm(self):
        self.current_algorithm = self.algorithm_dropdown.currentText()
        self.quantum_label.setVisible(self.current_algorithm == "Round Robin")
        self.quantum_input.setVisible(self.current_algorithm == "Round Robin")

    def update_quantum(self):
        try:
            self.time_quantum = max(1, int(self.quantum_input.text()))
            self.remaining_quantum = min(self.remaining_quantum, self.time_quantum)
        except ValueError:
            pass

    def add_process(self):
        try:
            pid = self.process_id.text()
            burst = int(self.burst_time.text())
            priority = int(self.priority.text())
            arrival = int(self.arrival_time.text()) if self.arrival_time.text() else self.current_time if self.simulation_running else 0
            
            process = {
                "id": pid,
                "arrival": arrival,
                "burst": burst,
                "remaining": burst,
                "priority": priority,
                "start_time": None,
                "first_run": None,
                "completion_time": None
            }

            self.process_list.append(process)
            self.update_process_table()

            if self.simulation_running:
                self.running_processes.append(process.copy())
                # For SRTF and Priority, check if new process should preempt current
                if (self.current_algorithm == "SRTF" and self.current_process and 
                    process["remaining"] < self.current_process["remaining"]):
                    self.current_process = None
                elif (self.current_algorithm == "Priority" and self.current_process and 
                      process["priority"] < self.current_process["priority"]):
                    self.current_process = None
                # For Round Robin, if new process arrives at same time as quantum expires
                elif self.current_algorithm == "Round Robin" and arrival == self.current_time:
                    if self.remaining_quantum == 0 and self.current_process:
                        self.current_process = None

            self.process_id.clear()
            self.burst_time.clear()
            self.priority.clear()
            self.arrival_time.clear()
        except ValueError:
            print("Please enter valid numbers")

    def remove_process(self):
        selected = self.process_table.selectedItems()
        if not selected:
            return
            
        row = selected[0].row()
        pid = self.process_table.item(row, 1).text()
        
        self.process_list = [p for p in self.process_list if p["id"] != pid]
        self.running_processes = [p for p in self.running_processes if p["id"] != pid]
        
        if self.current_process and self.current_process["id"] == pid:
            self.current_process = None
            self.remaining_quantum = 0
        
        self.update_process_table()

    def update_process_table(self):
        self.process_table.setRowCount(0)
        
        # Combine all processes that should be displayed
        display_processes = []
        if self.simulation_running:
            display_processes = self.running_processes.copy()
            completed = [p for p in self.process_list 
                        if p["remaining"] == 0 and p not in self.running_processes]
            display_processes.extend(completed)
        else:
            display_processes = self.process_list.copy()
        
        # Sort based on current algorithm
        if self.current_algorithm == "FCFS":
            display_processes.sort(key=lambda x: x["arrival"])
        elif self.current_algorithm == "SJF":
            display_processes.sort(key=lambda x: (x["remaining"], x["arrival"]))
        elif self.current_algorithm == "Priority":
            display_processes.sort(key=lambda x: (x["priority"], x["arrival"]))
        elif self.current_algorithm in ["Round Robin", "SRTF"]:
            display_processes.sort(key=lambda x: x["arrival"])
        
        # Highlight the currently running process
        current_pid = self.current_process["id"] if self.current_process else None
        
        for i, p in enumerate(display_processes):
            row = self.process_table.rowCount()
            self.process_table.insertRow(row)
            
            # Queue position
            queue_item = QTableWidgetItem(str(i+1))
            self.process_table.setItem(row, 0, queue_item)
            
            # Process ID
            id_item = QTableWidgetItem(p["id"])
            self.process_table.setItem(row, 1, id_item)
            
            # Arrival time
            arrival_item = QTableWidgetItem(str(p["arrival"]))
            self.process_table.setItem(row, 2, arrival_item)
            
            # Original burst time
            burst_item = QTableWidgetItem(str(p["burst"]))
            self.process_table.setItem(row, 3, burst_item)
            
            # Remaining time
            remaining_item = QTableWidgetItem(str(p["remaining"]))
            self.process_table.setItem(row, 4, remaining_item)
            
            # Priority
            priority_item = QTableWidgetItem(str(p["priority"]))
            self.process_table.setItem(row, 5, priority_item)
            
            # Highlight current process
            if p["id"] == current_pid:
                for col in range(self.process_table.columnCount()):
                    self.process_table.item(row, col).setBackground(QColor(144, 238, 144))  # Light green
            elif p["remaining"] == 0:
                for col in range(self.process_table.columnCount()):
                    self.process_table.item(row, col).setBackground(QColor(173, 216, 230))  # Light blue for completed

    def start_simulation(self):
        if not self.process_list:
            return
            
        self.current_algorithm = self.algorithm_dropdown.currentText()
        self.time_quantum = int(self.quantum_input.text())
        self.remaining_quantum = 0
        self.simulation_running = True
        self.current_time = 0
        self.execution_log = []
        self.current_process = None
        self.rr_index = 0
        
        # Initialize running processes
        self.running_processes = [p.copy() for p in self.process_list]
        for p in self.running_processes:
            p["remaining"] = p["burst"]
            p["start_time"] = None
            p["first_run"] = None
            p["completion_time"] = None
        
        # Sort based on algorithm
        if self.current_algorithm == "FCFS":
            self.running_processes.sort(key=lambda x: x["arrival"])
        elif self.current_algorithm == "SJF":
            self.running_processes.sort(key=lambda x: (x["burst"], x["arrival"]))
        elif self.current_algorithm == "Priority":
            self.running_processes.sort(key=lambda x: (x["priority"], x["arrival"]))
        elif self.current_algorithm in ["Round Robin", "SRTF"]:
            self.running_processes.sort(key=lambda x: x["arrival"])
        
        self.timer.start()
        self.time_label.setText(f"Current Time: {self.current_time}")
        self.update_process_table()

    def pause_simulation(self):
        if self.simulation_running:
            self.timer.stop()
            self.simulation_running = False
            self.pause_btn.setText("Resume")
        else:
            self.timer.start()
            self.simulation_running = True
            self.pause_btn.setText("Pause")
        self.update_process_table()

    def reset_simulation(self):
        self.timer.stop()
        self.simulation_running = False
        self.current_time = 0
        self.execution_log = []
        self.current_process = None
        self.remaining_quantum = 0
        self.rr_index = 0
        self.gantt_chart.clear()
        
        # Reset stats display
        self.avg_waiting_label.setText("Avg Waiting: -")
        self.avg_turnaround_label.setText("Avg Turnaround: -")
        self.avg_response_label.setText("Avg Response: -")
        self.stats_table.setRowCount(0)
        
        self.time_label.setText(f"Current Time: {self.current_time}")
        self.pause_btn.setText("Pause")
        
        # Reset process states
        for p in self.process_list:
            p["remaining"] = p["burst"]
            p["start_time"] = None
            p["first_run"] = None
            p["completion_time"] = None
        
        self.update_process_table()

    def update_simulation(self):
        self.time_label.setText(f"Current Time: {self.current_time}")
        
        # Check for new arrivals
        new_arrivals = [p for p in self.process_list 
                      if p["arrival"] == self.current_time and 
                      p not in self.running_processes and 
                      p["remaining"] > 0]
        
        for p in new_arrivals:
            new_p = p.copy()
            self.running_processes.append(new_p)
            if self.current_algorithm == "Round Robin" and self.remaining_quantum == 0 and self.current_process:
                self.current_process = None

        # Remove completed processes
        self.running_processes = [p for p in self.running_processes if p["remaining"] > 0]
        
        if not any(p["remaining"] > 0 for p in self.running_processes):
            self.timer.stop()
            self.simulation_running = False
            self.calculate_stats()
            self.update_process_table()
            return

        # Get ready processes
        ready_processes = [p for p in self.running_processes 
                         if p["remaining"] > 0 and p["arrival"] <= self.current_time]
        
        if not ready_processes:
            self.current_time += 1
            self.update_process_table()
            return

        # Handle preemption for SRTF and Priority
        if self.current_process:
            if self.current_algorithm == "SRTF":
                # Find if any process has shorter remaining time
                shortest = min(ready_processes, key=lambda x: x["remaining"])
                if shortest["remaining"] < self.current_process["remaining"]:
                    self.current_process = None
            elif self.current_algorithm == "Priority":
                # Find if any process has higher priority (lower number)
                highest = min(ready_processes, key=lambda x: x["priority"])
                if highest["priority"] < self.current_process["priority"]:
                    self.current_process = None

        # Handle Round Robin quantum expiration
        if self.current_algorithm == "Round Robin" and self.current_process:
            if self.remaining_quantum <= 0:
                self.current_process = None
                self.rr_index = (self.rr_index + 1) % len(ready_processes)
            else:
                self.remaining_quantum -= 1

        # Select next process if none is running
        if not self.current_process or self.current_process["remaining"] == 0:
            if self.current_algorithm == "FCFS":
                self.current_process = ready_processes[0]
            elif self.current_algorithm == "SJF":
                self.current_process = min(ready_processes, key=lambda x: x["remaining"])
            elif self.current_algorithm == "Priority":
                self.current_process = min(ready_processes, key=lambda x: x["priority"])
            elif self.current_algorithm == "Round Robin":
                if self.remaining_quantum <= 0 or self.current_process is None:
                    self.current_process = ready_processes[self.rr_index]
                    self.remaining_quantum = self.time_quantum - 1
                else:
                    self.remaining_quantum -= 1
            elif self.current_algorithm == "SRTF":
                self.current_process = min(ready_processes, key=lambda x: x["remaining"])

            # Track first run time for response time calculation
            if self.current_process and self.current_process["first_run"] is None:
                self.current_process["first_run"] = self.current_time

            # Set start time if not set
            if self.current_process and self.current_process["start_time"] is None:
                self.current_process["start_time"] = self.current_time

        # Execute current process
        if self.current_process:
            self.current_process["remaining"] -= 1
            self.current_time += 1

            # Update execution log
            if self.execution_log and self.execution_log[-1][0] == self.current_process["id"]:
                # Extend last execution segment
                last = self.execution_log[-1]
                self.execution_log[-1] = (last[0], last[1], last[2] + 1)
            else:
                # New execution segment
                self.execution_log.append((self.current_process["id"], self.current_time - 1, 1))

            # Check if process completed
            # Check if process completed
            if self.current_process["remaining"] == 0:
                self.current_process["completion_time"] = self.current_time
                self.current_process["completed"] = True  # Mark as completed
                self.calculate_stats()
                if self.current_algorithm in ["FCFS", "SJF", "Priority"]:
                     self.running_processes.remove(self.current_process)
                elif self.current_algorithm == "SRTF":
                     self.running_processes.remove(self.current_process)
                elif self.current_algorithm == "Round Robin":
                      self.rr_index %= max(1, len(ready_processes) - 1)
                self.current_process = None
                self.remaining_quantum = 0

        self.update_process_table()
        self.update_gantt_chart()

    def update_gantt_chart(self):
        self.gantt_chart.clear()
        
        if not self.execution_log:
            return

        # Assign y-positions and colors to processes
        y_pos = {}
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
                 '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
        
        # Get unique process IDs in execution order
        unique_pids = []
        for pid, _, _ in self.execution_log:
            if pid not in unique_pids:
                unique_pids.append(pid)
        
        # Assign y positions
        for i, pid in enumerate(unique_pids):
            y_pos[pid] = i

        # Draw bars
        for pid, start, duration in self.execution_log:
            color = colors[hash(pid) % len(colors)]
            bar = pg.BarGraphItem(
                x0=start, 
                width=duration, 
                y=y_pos[pid], 
                height=0.8, 
                brush=color
            )
            self.gantt_chart.addItem(bar)

        # Set chart properties
        max_time = max([start + duration for _, start, duration in self.execution_log] + [self.current_time])
        self.gantt_chart.setXRange(0, max(10, max_time + 1))
        self.gantt_chart.setYRange(-0.5, len(y_pos) - 0.5)
        
        # Add process labels
        for pid, y in y_pos.items():
            label = pg.TextItem(pid, anchor=(0, 0.5))
            label.setPos(-1, y)
            self.gantt_chart.addItem(label)

    def calculate_stats(self):
         if not self.process_list:
             return

         stats = {
             "waiting": defaultdict(int),
             "turnaround": defaultdict(int),
             "response": defaultdict(int)
            }

    # Calculate turnaround and response times
         for p in self.process_list:
             if p["first_run"] is not None:
                 stats["response"][p["id"]] = p["first_run"] - p["arrival"]
             if p.get("completion_time") is not None:  # Process has completed
                 stats["turnaround"][p["id"]] = p["completion_time"] - p["arrival"]
                 stats["waiting"][p["id"]] = stats["turnaround"][p["id"]] - p["burst"]

    # Calculate averages
         completed_processes = [p for p in self.process_list if p.get("completion_time") is not None]
         if completed_processes:
             avg_waiting = sum(stats["waiting"].values()) / len(completed_processes)
             avg_turnaround = sum(stats["turnaround"].values()) / len(completed_processes)
             avg_response = sum(stats["response"].values()) / len(completed_processes)
         else:
             avg_waiting = avg_turnaround = avg_response = 0

         # Update average stats labels
         self.avg_waiting_label.setText(f"Avg Waiting: {avg_waiting:.1f}")
         self.avg_turnaround_label.setText(f"Avg Turnaround: {avg_turnaround:.1f}")
         self.avg_response_label.setText(f"Avg Response: {avg_response:.1f}")

         # Update detailed stats table
         self.stats_table.setRowCount(0)
         for p in self.process_list:
             row = self.stats_table.rowCount()
             self.stats_table.insertRow(row)
    
        # Process ID
             id_item = QTableWidgetItem(p["id"])
             self.stats_table.setItem(row, 0, id_item)
    
        # Waiting time (only for completed processes)
             if p.get("completion_time") is not None:
                 waiting = stats["waiting"].get(p["id"], 0)
                 waiting_item = QTableWidgetItem(str(waiting))
             else:
                 waiting_item = QTableWidgetItem("-")
                 self.stats_table.setItem(row, 1, waiting_item)
    
        # Turnaround time (only for completed processes)
             if p.get("completion_time") is not None:
                 turnaround = stats["turnaround"].get(p["id"], 0)
                 turnaround_item = QTableWidgetItem(str(turnaround))
             else:
                 turnaround_item = QTableWidgetItem("-")
                 self.stats_table.setItem(row, 2, turnaround_item)
    
        # Response time (available once process has run at least once)
             if p["first_run"] is not None:
                 response = stats["response"].get(p["id"], 0)
                 response_item = QTableWidgetItem(str(response))
             else:
                 response_item = QTableWidgetItem("-")
                 self.stats_table.setItem(row, 3, response_item)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SchedulerGUI()
    window.show()
    sys.exit(app.exec())