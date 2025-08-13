from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget, QLabel, QLineEdit, QHBoxLayout, QComboBox,QTabWidget,QWidget, QVBoxLayout, QLabel, QTextEdit, QToolBox, QCheckBox, QGroupBox,
    QDialog, QDialogButtonBox
)
from PyQt6.QtCore import QTimer,Qt
from PyQt6.QtGui import QColor
import pyqtgraph as pg
from scheduler import CPUScheduler, SchedulingAlgorithm

class SchedulerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interactive Scheduling Simulator")
        self.setGeometry(100, 100, 1000, 800)
        
        # Setup UI first so log_decision method is available
        self.setup_ui()
        
        # Initialize scheduler logic with log callback
        self.scheduler = CPUScheduler(log_callback=self.log_decision)
        
        # Timer setup
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_simulation)
        self.timer.setInterval(500)
    
    def setup_ui(self):
        from PyQt6.QtWidgets import (
        QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, QLineEdit, QPushButton,
        QTableWidget, QComboBox, QTextEdit, QScrollArea, QFrame
        )
        from PyQt6.QtCore import Qt
        import pyqtgraph as pg
        from enum import Enum  # Assuming SchedulingAlgorithm is an Enum

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        tabs = QTabWidget()

        # ========== SIMULATION TAB ==========
        simulation_tab = QWidget()
        sim_layout = QVBoxLayout()

        input_layout = QHBoxLayout()
        self.process_id = QLineEdit(placeholderText="Process ID")
        self.burst_time = QLineEdit(placeholderText="Burst Time")
        self.priority = QLineEdit(placeholderText="Priority (lower=higher)")
        self.arrival_time = QLineEdit(placeholderText="Arrival Time (optional)")
        input_layout.addWidget(self.process_id)
        input_layout.addWidget(self.burst_time)
        input_layout.addWidget(self.priority)
        input_layout.addWidget(self.arrival_time)

        button_layout = QHBoxLayout()
        self.add_process_btn = QPushButton("Add Process")
        self.add_process_btn.clicked.connect(self.add_process)
        self.remove_process_btn = QPushButton("Remove Selected")
        self.remove_process_btn.clicked.connect(self.remove_process)
        self.modify_process_btn = QPushButton("Modify Process")
        self.modify_process_btn.clicked.connect(self.modify_process)
        button_layout.addWidget(self.add_process_btn)
        button_layout.addWidget(self.remove_process_btn)
        button_layout.addWidget(self.modify_process_btn)

        self.process_table = QTableWidget()
        self.process_table.setColumnCount(6)
        self.process_table.setHorizontalHeaderLabels(["Queue", "ID", "Arrival", "Burst", "Remaining", "Priority"])
        self.process_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        algorithm_layout = QHBoxLayout()
        self.algorithm_label = QLabel("Scheduling Algorithm:")
        self.algorithm_dropdown = QComboBox()
        self.algorithm_dropdown.addItems([alg.value for alg in SchedulingAlgorithm])
        self.algorithm_dropdown.currentTextChanged.connect(self.set_algorithm)
        self.quantum_label = QLabel("Time Quantum:")
        self.quantum_input = QLineEdit("2")
        self.quantum_input.setMaximumWidth(50)
        self.quantum_input.textChanged.connect(self.update_quantum)
        
        # Add adaptive mode toggle
        self.adaptive_mode_checkbox = QCheckBox("Adaptive Mode")
        self.adaptive_mode_checkbox.stateChanged.connect(self.toggle_adaptive_mode)
        
        # Add MLFQ settings section
        self.mlfq_settings = QGroupBox("MLFQ Settings")
        self.mlfq_settings.setVisible(False)
        mlfq_layout = QVBoxLayout()
        
        # Create quantum settings for each MLFQ queue
        self.mlfq_quantum_inputs = []
        for i in range(3):
            quantum_layout = QHBoxLayout()
            quantum_layout.addWidget(QLabel(f"Queue {i} Quantum:"))
            quantum_input = QLineEdit(str(2 ** (i + 3)))  # Default values: 8, 16, 32
            quantum_input.setMaximumWidth(50)
            quantum_input.textChanged.connect(lambda text, level=i: self.update_mlfq_quantum(level, text))
            self.mlfq_quantum_inputs.append(quantum_input)
            quantum_layout.addWidget(quantum_input)
            quantum_layout.addStretch()
            mlfq_layout.addLayout(quantum_layout)
        
        self.mlfq_settings.setLayout(mlfq_layout)
        algorithm_layout.addWidget(self.mlfq_settings)
        
        algorithm_layout.addWidget(self.algorithm_label)
        algorithm_layout.addWidget(self.algorithm_dropdown)
        algorithm_layout.addWidget(self.quantum_label)
        algorithm_layout.addWidget(self.quantum_input)
        algorithm_layout.addWidget(self.adaptive_mode_checkbox)
        algorithm_layout.addStretch()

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

        self.time_label = QLabel("Current Time: 0")
        self.gantt_chart = pg.PlotWidget()
        self.gantt_chart.setLabels(left="Processes", bottom="Time")
        self.gantt_chart.showGrid(x=True, y=True)
        self.gantt_chart.setMinimumHeight(300)

        sim_layout.addLayout(input_layout)
        sim_layout.addLayout(button_layout)
        sim_layout.addWidget(QLabel("Process Queue:"))
        sim_layout.addWidget(self.process_table)
        sim_layout.addLayout(algorithm_layout)
        sim_layout.addLayout(control_layout)
        sim_layout.addWidget(self.time_label)
        sim_layout.addWidget(QLabel("Gantt Chart:"))
        sim_layout.addWidget(self.gantt_chart)
        
        # Add decision log with proper styling
        decision_section = QWidget()
        decision_layout = QVBoxLayout(decision_section)
        self.decision_label = QLabel("📌 Scheduling Decisions:")
        self.decision_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.decision_log = QTextEdit()
        self.decision_log.setReadOnly(True)
        self.decision_log.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 5px;
            }
        """)
        self.decision_log.setMaximumHeight(150)
        self.decision_log.setPlaceholderText("Scheduling decisions will appear here...")
        
        decision_layout.addWidget(self.decision_label)
        decision_layout.addWidget(self.decision_log)
        sim_layout.addWidget(decision_section)
        
        simulation_tab.setLayout(sim_layout)

    # ========== STATISTICS TAB ==========
        stats_tab = QWidget()
        stats_layout = QVBoxLayout()
        stats_layout.setContentsMargins(10, 10, 10, 10)
        stats_layout.setSpacing(10)

        # Overall Statistics Section
        overall_group = QGroupBox("Overall Statistics")
        overall_layout = QVBoxLayout()
        
        # Add report button
        report_layout = QHBoxLayout()
        self.generate_report_btn = QPushButton("Generate Performance Report")
        self.generate_report_btn.clicked.connect(self.show_performance_report)
        report_layout.addWidget(self.generate_report_btn)
        report_layout.addStretch()
        overall_layout.addLayout(report_layout)
        
        self.stats_label_layout = QHBoxLayout()
        self.avg_waiting_label = QLabel("Avg Waiting: -")
        self.avg_turnaround_label = QLabel("Avg Turnaround: -")
        self.avg_response_label = QLabel("Avg Response: -")
        self.cpu_utilization_label = QLabel("CPU Utilization: -")
        self.throughput_label = QLabel("Throughput: -")
        
        self.stats_label_layout.addWidget(self.avg_waiting_label)
        self.stats_label_layout.addWidget(self.avg_turnaround_label)
        self.stats_label_layout.addWidget(self.avg_response_label)
        self.stats_label_layout.addWidget(self.cpu_utilization_label)
        self.stats_label_layout.addWidget(self.throughput_label)
        overall_layout.addLayout(self.stats_label_layout)
        
        # Add performance report display area
        self.performance_report = QTextEdit()
        self.performance_report.setReadOnly(True)
        self.performance_report.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 10px;
                margin-top: 10px;
            }
        """)
        self.performance_report.setMinimumHeight(200)
        self.performance_report.setPlaceholderText("Performance report will appear here...")
        overall_layout.addWidget(self.performance_report)
        
        overall_group.setLayout(overall_layout)
        
        # Per-Algorithm Statistics Section
        algo_group = QGroupBox("Algorithm Statistics")
        algo_layout = QVBoxLayout()
        
        self.algo_stats_table = QTableWidget()
        self.algo_stats_table.setColumnCount(5)
        self.algo_stats_table.setHorizontalHeaderLabels([
            "Algorithm", "Avg Waiting", "Avg Turnaround", 
            "Avg Response", "Completed"
        ])
        algo_layout.addWidget(self.algo_stats_table)
        algo_group.setLayout(algo_layout)
        
        # Process Completion Order Section
        completion_group = QGroupBox("Process Completion Order")
        completion_layout = QVBoxLayout()
        
        self.completion_table = QTableWidget()
        self.completion_table.setColumnCount(6)
        self.completion_table.setHorizontalHeaderLabels([
            "Process ID", "Completion Time", "Turnaround Time",
            "Waiting Time", "Response Time", "Algorithm"
        ])
        completion_layout.addWidget(self.completion_table)
        completion_group.setLayout(completion_layout)
        
        # Add all sections to main layout
        stats_layout.addWidget(overall_group)
        stats_layout.addWidget(algo_group)
        stats_layout.addWidget(completion_group)
        
        stats_tab.setLayout(stats_layout)

    # ========== EDUCATION TAB ==========
        def create_education_tab():
            education_tab = QWidget()
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)

            education_content = QWidget()
            education_layout = QVBoxLayout(education_content)

            title_label = QLabel("🧠 <b>Interactive Learning Mode</b>")
            title_label.setStyleSheet("font-size: 22px; margin-bottom: 10px;")
            title_label.setTextFormat(Qt.TextFormat.RichText)
            education_layout.addWidget(title_label)

            def create_section(title: str, content: str) -> QWidget:
                section = QWidget()
                layout = QVBoxLayout(section)
                toggle_button = QPushButton(title)
                toggle_button.setCheckable(True)
                toggle_button.setChecked(True)
                toggle_button.setStyleSheet("""
                    QPushButton {
                    text-align: left;
                    background-color: #e1e1e1;
                    font-size: 17px;
                    padding: 10px;
                    border: none;
                }
                    QPushButton:checked {
                    background-color: #d0d0d0;
                }
                """)
                content_widget = QTextEdit()
                content_widget.setReadOnly(True)
                content_widget.setPlainText(content)
                content_widget.setStyleSheet("font-size: 15px; padding: 8px;")
                content_widget.setFrameStyle(QFrame.Shape.NoFrame)
                content_widget.setFixedHeight(content.count('\n') * 22 + 50)

                def toggle_content():
                    content_widget.setVisible(toggle_button.isChecked())
                toggle_button.clicked.connect(toggle_content)

                layout.addWidget(toggle_button)
                layout.addWidget(content_widget)
                return section

            section1 = (
                "📌 I/O-bound processes:\n"
            "These spend more time doing I/O than computation, usually with short CPU bursts.\n\n"
            "💻 CPU-bound processes:\n"
            "These spend most of their time in computation, usually involving long CPU bursts.\n\n"
            "👉 Different algorithms behave differently based on the workload type."
        )
            section2 = (
            "🔸 FCFS:\n"
            "- Simple and fair.\n"
            "- Can cause convoy effect if long process comes first.\n\n"
            "🔸 SJF:\n"
            "- Optimal for average waiting time.\n"
            "- Starves longer processes if they keep getting bypassed.\n\n"
            "🔸 Priority Scheduling:\n"
            "- Prioritizes important tasks.\n"
            "- May starve low-priority processes.\n\n"
            "🔸 Round Robin:\n"
            "- Each process gets a time slice.\n"
            "- Great for time-sharing but poor for throughput.\n\n"
            "🔸 MLFQ:\n"
            "- Adapts to process behavior.\n"
            "- Promotes I/O-bound and demotes CPU-bound tasks."
        )
            section3 = (
            "🔸 FCFS (First-Come-First-Serve):\n"
            "- Processes are scheduled in the order they arrive.\n"
            "- Non-preemptive and simple to implement.\n\n"
            "🔸 SJF (Shortest Job First):\n"
            "- Selects the process with the smallest burst time.\n"
            "- Can be preemptive or non-preemptive.\n\n"
            "🔸 Priority Scheduling:\n"
            "- Each process is assigned a priority number.\n"
            "- Preemptive version interrupts lower priority tasks.\n\n"
            "🔸 Round Robin:\n"
            "- Each process gets a fixed quantum.\n"
            "- Preemptive by nature.\n\n"
            "🔸 MLFQ (Multi-Level Feedback Queue):\n"
            "- Maintains multiple queues with different priorities.\n"
            "- Processes move between queues based on behavior.\n"
            "- Designed to favor I/O-bound and penalize CPU-bound tasks for fairness."
        )
            education_layout.addWidget(create_section("⚙️ Workload Types: CPU vs I/O Bound", section1))
            education_layout.addWidget(create_section("🧮 Algorithm Behavior under Workload", section2))
            education_layout.addWidget(create_section("📖 Full Algorithm Descriptions", section3))
            education_layout.addStretch()

            scroll_area.setWidget(education_content)
            layout = QVBoxLayout(education_tab)
            layout.addWidget(scroll_area)
            return education_tab

    # Add tabs
        tabs.addTab(simulation_tab, "Simulation")
        tabs.addTab(stats_tab, "Statistics")
        tabs.addTab(create_education_tab(), "Education")

    # Refresh gantt chart on tab switch
        tabs.currentChanged.connect(lambda i: self.gantt_chart.repaint())

        main_layout = QVBoxLayout()
        main_layout.addWidget(tabs)
        central_widget.setLayout(main_layout)

    def log_decision(self, time: int, process_id: str, reason: str):
        message = f"⏱️ Time {time}: "
        if process_id != "-":
            message += f"Process {process_id} "
        message += f"{reason}\n"
        self.decision_log.append(message)
        # Ensure the latest message is visible
        self.decision_log.verticalScrollBar().setValue(
            self.decision_log.verticalScrollBar().maximum()
        )
        # Force update the UI
        self.decision_log.repaint()

    def set_algorithm(self):
        algorithm = self.algorithm_dropdown.currentText()
        previous_algorithm = self.scheduler.current_algorithm
        self.scheduler.current_algorithm = SchedulingAlgorithm(algorithm)
        
        # Record the algorithm change in the decision log with current time
        if self.scheduler.simulation_running:
            self.log_decision(
                self.scheduler.current_time,
                "-",
                f"Algorithm manually changed from {previous_algorithm.value} to {algorithm}"
            )
        
        # Show/hide relevant controls based on algorithm
        is_mlfq = algorithm == SchedulingAlgorithm.MLFQ.value
        is_rr = algorithm == SchedulingAlgorithm.ROUND_ROBIN.value
        
        self.quantum_label.setVisible(is_rr)
        self.quantum_input.setVisible(is_rr)
        self.mlfq_settings.setVisible(is_mlfq)
    
    def update_quantum(self):
        try:
            self.scheduler.time_quantum = max(1, int(self.quantum_input.text()))
            self.scheduler.remaining_quantum = min(self.scheduler.remaining_quantum, self.scheduler.time_quantum)
        except ValueError:
            pass
    
    def add_process(self):
        try:
            pid = self.process_id.text()
            if not pid:
                print("Process ID is required")
                return
                
            if any(p["id"] == pid for p in self.scheduler.process_list + self.scheduler.running_processes):
                print(f"Process ID {pid} already exists")
                return
                
            burst = int(self.burst_time.text())
            priority = int(self.priority.text())
            arrival = int(self.arrival_time.text()) if self.arrival_time.text() else self.scheduler.current_time
            
            # Add to both process list and running processes if simulation is running
            process = self.scheduler.add_process(pid, burst, priority, arrival)
            if self.scheduler.simulation_running:
                process_copy = process.copy()
                process_copy["remaining"] = burst
                process_copy["start_time"] = None
                process_copy["first_run"] = None
                process_copy["completion_time"] = None
                process_copy["in_queue"] = False
                process_copy["waiting_time"] = 0
                process_copy["running_time"] = 0
                self.scheduler.running_processes.append(process_copy)
                
                if self.scheduler.current_algorithm == SchedulingAlgorithm.ROUND_ROBIN:
                    process_copy["in_queue"] = True
                    self.scheduler.rr_queue.append(process_copy)
            
            self.process_id.clear()
            self.burst_time.clear()
            self.priority.clear()
            self.arrival_time.clear()
            
            self.update_process_table()
        except ValueError:
            print("Please enter valid numbers")
    
    def remove_process(self):
        selected = self.process_table.selectedItems()
        if not selected:
            return
            
        row = selected[0].row()
        pid = self.process_table.item(row, 1).text()
        self.scheduler.remove_process(pid)
        self.update_process_table()
        self.update_stats_display()
    
    def update_process_table(self):
        # Get the most up-to-date process list
        if self.scheduler.simulation_running:
            # When simulation is running, use running_processes
            processes = self.scheduler.running_processes.copy()
            processes.extend([p for p in self.scheduler.process_list if p["remaining"] > 0 and p["arrival"] > self.scheduler.current_time])
        else:
            # When simulation hasn't started, use the main process_list
            processes = self.scheduler.process_list.copy()
        
        # Sort processes based on algorithm
        if self.scheduler.current_algorithm == SchedulingAlgorithm.MLFQ:
            def mlfq_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, self.scheduler.current_queue_level)
                if p["remaining"] == 0:
                    return (999, 0)
                # Find process queue level
                for level, queue in enumerate(self.scheduler.mlfq_queues):
                    if any(q["id"] == p["id"] for q in queue):
                        return (level, p["arrival"])
                return (998, p["arrival"])  # For processes not in any queue
        
            processes.sort(key=mlfq_sort_key)
        elif self.scheduler.current_algorithm == SchedulingAlgorithm.FCFS:
            def fcfs_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, p["arrival"])
                if p["remaining"] == 0:
                    return (999, p["completion_time"])
                return (1, p["arrival"])
            
            processes.sort(key=fcfs_sort_key)
        elif self.scheduler.current_algorithm == SchedulingAlgorithm.SJF:
            def sjf_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, 0, p["burst"])
                if p["remaining"] == 0:
                    return (999, p["completion_time"], p["burst"])
                if p["arrival"] > self.scheduler.current_time:
                    return (2, p["arrival"], p["burst"])
                return (1, p["burst"], p["arrival"])
            
            processes.sort(key=sjf_sort_key)
        elif self.scheduler.current_algorithm == SchedulingAlgorithm.SRTF:
            def srtf_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, 0, p["remaining"])
                if p["remaining"] == 0:
                    return (999, p["completion_time"], 0)
                if p["arrival"] > self.scheduler.current_time:
                    return (2, p["arrival"], p["remaining"])
                return (1, p["remaining"], p["arrival"])
            
            processes.sort(key=srtf_sort_key)
        elif self.scheduler.current_algorithm == SchedulingAlgorithm.PRIORITY:
            def priority_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, 0, p["priority"])
                if p["remaining"] == 0:
                    return (999, p["completion_time"], p["priority"])
                if p["arrival"] > self.scheduler.current_time:
                    return (2, p["arrival"], p["priority"])
                return (1, p["priority"], p["arrival"])
            
            processes.sort(key=priority_sort_key)
        else:  # Round Robin
            def rr_sort_key(p):
                if self.scheduler.current_process and p["id"] == self.scheduler.current_process["id"]:
                    return (-1, p["arrival"])
                if p["remaining"] == 0:
                    return (999, p["completion_time"])
                if p["arrival"] > self.scheduler.current_time:
                    return (2, p["arrival"])
                return (1, p["arrival"])
            
            processes.sort(key=rr_sort_key)

        # Update table with sorted processes
        self.process_table.setRowCount(len(processes))
        
        # Define colors for MLFQ queues
        mlfq_colors = {
            0: QColor(144, 238, 144),  # Light green for Q0
            1: QColor(255, 255, 153),  # Light yellow for Q1
            2: QColor(255, 204, 153),  # Light orange for Q2
        }
        
        for row, process in enumerate(processes):
            # Create all items first
            queue_item = QTableWidgetItem()
            id_item = QTableWidgetItem(str(process["id"]))
            arrival_item = QTableWidgetItem(str(process["arrival"]))
            burst_item = QTableWidgetItem(str(process["burst"]))
            remaining_item = QTableWidgetItem(str(process["remaining"]))
            priority_item = QTableWidgetItem(str(process["priority"]))
            
            # Set queue text based on algorithm
            if self.scheduler.current_algorithm == SchedulingAlgorithm.MLFQ:
                if process["remaining"] == 0:
                    queue_text = "Done"
                elif self.scheduler.current_process and process["id"] == self.scheduler.current_process["id"]:
                    queue_text = f"Q{self.scheduler.current_queue_level}"
                    color = mlfq_colors[self.scheduler.current_queue_level]
                    queue_item.setBackground(color)
                    id_item.setBackground(color)
                    arrival_item.setBackground(color)
                    burst_item.setBackground(color)
                    remaining_item.setBackground(color)
                    priority_item.setBackground(color)
                else:
                    # Find process in MLFQ queues
                    found = False
                    for level, queue in enumerate(self.scheduler.mlfq_queues):
                        if any(p["id"] == process["id"] for p in queue):
                            queue_text = f"Q{level}"
                            color = mlfq_colors[level]
                            queue_item.setBackground(color)
                            id_item.setBackground(color)
                            arrival_item.setBackground(color)
                            burst_item.setBackground(color)
                            remaining_item.setBackground(color)
                            priority_item.setBackground(color)
                            found = True
                            break
                    if not found:
                        if process["arrival"] > self.scheduler.current_time:
                            queue_text = "New"
                        else:
                            queue_text = "Ready"
            else:
                if process["remaining"] == 0:
                    queue_text = "Done"
                elif process["arrival"] > self.scheduler.current_time:
                    queue_text = "New"
                elif self.scheduler.current_process and process["id"] == self.scheduler.current_process["id"]:
                    queue_text = "Running"
                    color = QColor(144, 238, 144)  # Light green for running process
                    queue_item.setBackground(color)
                    id_item.setBackground(color)
                    arrival_item.setBackground(color)
                    burst_item.setBackground(color)
                    remaining_item.setBackground(color)
                    priority_item.setBackground(color)
                else:
                    queue_text = "Ready"
            
            queue_item.setText(queue_text)
            
            # Set all items in the table
            self.process_table.setItem(row, 0, queue_item)
            self.process_table.setItem(row, 1, id_item)
            self.process_table.setItem(row, 2, arrival_item)
            self.process_table.setItem(row, 3, burst_item)
            self.process_table.setItem(row, 4, remaining_item)
            self.process_table.setItem(row, 5, priority_item)
    
    def start_simulation(self):
        if not self.scheduler.process_list:
            print("No processes to simulate")
            return
            
        self.scheduler.time_quantum = int(self.quantum_input.text())
        # Clear previous logs when starting new simulation
        self.decision_log.clear()
        self.scheduler.start_simulation()
        
        if self.scheduler.simulation_running:
            self.timer.start()
            self.log_decision(0, "-", f"Starting simulation with {self.scheduler.current_algorithm.value}")
        
        self.time_label.setText(f"Current Time: {self.scheduler.current_time}")
        self.update_process_table()
    
    def pause_simulation(self):
        self.scheduler.pause_simulation()
        if self.scheduler.simulation_running:
            self.timer.start()
            self.pause_btn.setText("Pause")
        else:
            self.timer.stop()
            self.pause_btn.setText("Resume")
        self.update_process_table()
    
    def reset_simulation(self):
        self.timer.stop()
        self.scheduler.reset_simulation()
        self.gantt_chart.clear()
        
        self.avg_waiting_label.setText("Avg Waiting: -")
        self.avg_turnaround_label.setText("Avg Turnaround: -")
        self.avg_response_label.setText("Avg Response: -")
        self.cpu_utilization_label.setText("CPU Utilization: -")
        self.throughput_label.setText("Throughput: -")
        self.algo_stats_table.setRowCount(0)
        self.completion_table.setRowCount(0)
        
        self.time_label.setText(f"Current Time: {self.scheduler.current_time}")
        self.pause_btn.setText("Pause")
        
        # Clear the scheduling decisions box
        self.decision_log.clear()
        
        self.update_process_table()
    
    def update_simulation(self):
        self.scheduler.update_simulation()
        self.time_label.setText(f"Current Time: {self.scheduler.current_time}")
        
        # Update process table immediately after simulation update
        self.update_process_table()
        
        if not any(p["remaining"] > 0 for p in self.scheduler.running_processes):
            self.timer.stop()
            self.scheduler.simulation_running = False
            print("Simulation completed")
        
        self.update_gantt_chart()
        self.update_stats_display()
    
    def update_gantt_chart(self):
        self.gantt_chart.clear()
        
        if not self.scheduler.execution_log:
            return

        y_pos = {}
        colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
                 '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
        
        unique_pids = []
        for pid, _, _ in self.scheduler.execution_log:
            if pid not in unique_pids:
                unique_pids.append(pid)
        
        for i, pid in enumerate(unique_pids):
            y_pos[pid] = i

        for pid, start, duration in self.scheduler.execution_log:
            color = colors[hash(pid) % len(colors)]
            bar = pg.BarGraphItem(
                x0=start, 
                width=duration, 
                y=y_pos[pid], 
                height=0.8, 
                brush=color
            )
            self.gantt_chart.addItem(bar)
            
            if duration > 1:
                text = pg.TextItem(pid, anchor=(0.5, 0.5), color='white')
                text.setPos(start + duration/2, y_pos[pid])
                self.gantt_chart.addItem(text)

        max_time = max([start + duration for _, start, duration in self.scheduler.execution_log] + [self.scheduler.current_time])
        self.gantt_chart.setXRange(-1, max(10, max_time + 1))
        self.gantt_chart.setYRange(-0.5, len(y_pos) - 0.5)
        
        for pid, y in y_pos.items():
            label = pg.TextItem(pid, anchor=(1, 0.5))
            label.setPos(-0.2, y)
            self.gantt_chart.addItem(label)
    
    def update_stats_display(self):
        stats = self.scheduler.get_simulation_stats()
        
        if stats:
            # Update overall statistics
            self.avg_waiting_label.setText(f"Avg Waiting: {stats['overall']['avg_waiting']:.2f}")
            self.avg_turnaround_label.setText(f"Avg Turnaround: {stats['overall']['avg_turnaround']:.2f}")
            self.avg_response_label.setText(f"Avg Response: {stats['overall']['avg_response']:.2f}")
            self.cpu_utilization_label.setText(f"CPU Utilization: {stats['overall']['cpu_utilization']:.2f}%")
            self.throughput_label.setText(f"Throughput: {stats['overall']['throughput']:.2f} proc/unit")
            
            # Update algorithm statistics
            self.algo_stats_table.setRowCount(0)
            for algo, algo_stats in stats["algorithms"].items():
                row = self.algo_stats_table.rowCount()
                self.algo_stats_table.insertRow(row)
                
                self.algo_stats_table.setItem(row, 0, QTableWidgetItem(algo))
                self.algo_stats_table.setItem(row, 1, QTableWidgetItem(f"{algo_stats['avg_waiting']:.2f}"))
                self.algo_stats_table.setItem(row, 2, QTableWidgetItem(f"{algo_stats['avg_turnaround']:.2f}"))
                self.algo_stats_table.setItem(row, 3, QTableWidgetItem(f"{algo_stats['avg_response']:.2f}"))
                self.algo_stats_table.setItem(row, 4, QTableWidgetItem(str(algo_stats['completed_processes'])))
            
            # Update completion order
            self.completion_table.setRowCount(0)
            for process in stats["completion_order"]:
                row = self.completion_table.rowCount()
                self.completion_table.insertRow(row)
                
                self.completion_table.setItem(row, 0, QTableWidgetItem(str(process["pid"])))
                self.completion_table.setItem(row, 1, QTableWidgetItem(str(process["completion_time"])))
                self.completion_table.setItem(row, 2, QTableWidgetItem(f"{process['turnaround_time']:.2f}"))
                self.completion_table.setItem(row, 3, QTableWidgetItem(f"{process['waiting_time']:.2f}"))
                self.completion_table.setItem(row, 4, QTableWidgetItem(f"{process['response_time']:.2f}"))
                self.completion_table.setItem(row, 5, QTableWidgetItem(process["algorithm"]))
        else:
            # Reset labels if no statistics available
            self.avg_waiting_label.setText("Avg Waiting: -")
            self.avg_turnaround_label.setText("Avg Turnaround: -")
            self.avg_response_label.setText("Avg Response: -")
            self.cpu_utilization_label.setText("CPU Utilization: -")
            self.throughput_label.setText("Throughput: -")
            self.algo_stats_table.setRowCount(0)
            self.completion_table.setRowCount(0)

    def toggle_adaptive_mode(self, state):
        self.scheduler.adaptive_mode = state == Qt.CheckState.Checked.value
        if self.scheduler.adaptive_mode:
            self.log_decision(
                self.scheduler.current_time,
                "-",
                "Adaptive mode enabled - Will analyze workload every 5 time units"
            )
        else:
            self.log_decision(
                self.scheduler.current_time,
                "-",
                "Adaptive mode disabled - Using fixed algorithm"
            )

    def update_mlfq_quantum(self, level, text):
        try:
            quantum = int(text)
            if quantum > 0:
                self.scheduler.set_mlfq_quantum(level, quantum)
        except ValueError:
            pass

    def show_performance_report(self):
        """Show the performance report in a separate dialog window."""
        # Create the report dialog
        report_dialog = PerformanceReportDialog(self)
        
        # Generate the report content
        report_html = self.generate_performance_report_html()
        
        # Set the report content in the dialog
        report_dialog.set_report(report_html)
        
        # Show the dialog
        report_dialog.exec()

    def generate_performance_report_html(self):
        """Generate the HTML content for the performance report with detailed scheduling analysis."""
        stats = self.scheduler.get_simulation_stats()
        if not stats:
            return "<h2>No simulation data available</h2><p>Please run a simulation first.</p>"
        
        # Get simulation metadata
        current_algo = self.scheduler.current_algorithm.value
        total_processes = len(self.scheduler.completed_processes)
        total_time = self.scheduler.current_time
        cpu_utilization = (total_time - self.scheduler.total_cpu_idle_time) / total_time * 100 if total_time > 0 else 0
        
        # Parse the decision log for algorithm switches
        log_text = self.decision_log.toPlainText()
        algorithm_switches = []
        
        # First, find the initial algorithm from the first line
        initial_algo = None
        for line in log_text.split('\n'):
            if "Starting simulation with" in line:
                initial_algo = line.split("with ")[1].strip()
                algorithm_switches.append({
                    "time": 0,
                    "description": f"Starting simulation with {initial_algo}",
                    "from": None,
                    "to": initial_algo,
                    "type": "initial"
                })
                break
        
        # Then parse all algorithm changes from the decision log
        for line in log_text.split('\n'):
            if "Algorithm manually changed from" in line:
                parts = line.split(": ")
                if len(parts) >= 2:
                    time_part = parts[0].replace("⏱️ Time", "").strip()
                    try:
                        time = int(time_part)
                        description = parts[1]
                        
                        # Parse the algorithm change
                        from_algo = description.split("from ")[1].split(" to ")[0].strip()
                        to_algo = description.split(" to ")[1].split(" -")[0].strip()
                        
                        algorithm_switches.append({
                            "time": time,
                            "description": description,
                            "from": from_algo,
                            "to": to_algo,
                            "type": "manual"
                        })
                    except (IndexError, ValueError) as e:
                        print(f"Error parsing line: {line}")
                        print(f"Error details: {str(e)}")
                        continue
        
        # Sort switches by time to ensure correct order
        algorithm_switches.sort(key=lambda x: x["time"])
        
        # Debug output
        print("Algorithm switches found:", algorithm_switches)
        
        # Reconstruct the complete algorithm timeline
        algorithm_periods = []
        
        if not algorithm_switches:
            # Single algorithm used throughout
            algorithm_periods.append({
                "start": 0,
                "end": total_time,
                "algorithm": current_algo,
                "completed": total_processes,
                "avg_waiting": stats["overall"]["avg_waiting"],
                "avg_turnaround": stats["overall"]["avg_turnaround"],
                "avg_response": stats["overall"]["avg_response"],
                "switch_type": "initial"
            })
        else:
            # Create periods for each algorithm switch
            for i in range(len(algorithm_switches)):
                switch = algorithm_switches[i]
                next_switch = algorithm_switches[i+1] if i+1 < len(algorithm_switches) else None
                
                period_start = switch["time"]
                period_end = next_switch["time"] if next_switch else total_time
                
                # Find processes completed during this period
                period_processes = [p for p in stats["completion_order"] 
                                  if period_start <= p["completion_time"] < period_end]
                
                # Calculate metrics for this period
                period_metrics = {
                    "start": period_start,
                    "end": period_end,
                    "algorithm": switch["to"],
                    "completed": len(period_processes),
                    "avg_waiting": sum(p["waiting_time"] for p in period_processes)/len(period_processes) if period_processes else 0,
                    "avg_turnaround": sum(p["turnaround_time"] for p in period_processes)/len(period_processes) if period_processes else 0,
                    "avg_response": sum(p["response_time"] for p in period_processes)/len(period_processes) if period_processes else 0,
                    "switch_reason": switch["description"],
                    "switch_type": switch["type"]
                }
                
                algorithm_periods.append(period_metrics)
        
        # Debug output
        print("Algorithm periods:", algorithm_periods)
        
        # Calculate overall statistics
        overall_stats = {
            "total_processes": total_processes,
            "avg_waiting": stats["overall"]["avg_waiting"],
            "avg_turnaround": stats["overall"]["avg_turnaround"],
            "avg_response": stats["overall"]["avg_response"],
            "cpu_utilization": cpu_utilization,
            "throughput": stats["overall"]["throughput"]
        }
        
        # Generate algorithm comparison data
        algorithm_comparison = {}
        for period in algorithm_periods:
            algo = period["algorithm"]
            if algo not in algorithm_comparison:
                algorithm_comparison[algo] = {
                    "total_processes": 0,
                    "total_waiting": 0,
                    "total_turnaround": 0,
                    "total_response": 0,
                    "periods": 0
                }
            
            algorithm_comparison[algo]["total_processes"] += period["completed"]
            algorithm_comparison[algo]["total_waiting"] += period["avg_waiting"] * period["completed"]
            algorithm_comparison[algo]["total_turnaround"] += period["avg_turnaround"] * period["completed"]
            algorithm_comparison[algo]["total_response"] += period["avg_response"] * period["completed"]
            algorithm_comparison[algo]["periods"] += 1
        
        # Calculate switch comparisons
        switch_comparisons = []
        for i in range(1, len(algorithm_periods)):
            prev_period = algorithm_periods[i-1]
            curr_period = algorithm_periods[i]
            
            comparison = {
                "switch_time": curr_period["start"],
                "from_algorithm": prev_period["algorithm"],
                "to_algorithm": curr_period["algorithm"],
                "waiting_diff": curr_period["avg_waiting"] - prev_period["avg_waiting"],
                "turnaround_diff": curr_period["avg_turnaround"] - prev_period["avg_turnaround"],
                "response_diff": curr_period["avg_response"] - prev_period["avg_response"],
                "processes_before": prev_period["completed"],
                "processes_after": curr_period["completed"]
            }
            switch_comparisons.append(comparison)
        
        # Generate the report HTML
        report = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 20px; }}
                h2 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 5px; }}
                h3 {{ color: #2980b9; margin-top: 25px; }}
                .metric {{ margin-bottom: 15px; }}
                .metric-value {{ font-weight: bold; color: #e74c3c; }}
                .period {{ background-color: #f8f9fa; padding: 10px; margin-bottom: 10px; border-left: 4px solid #3498db; }}
                .period-algo {{ font-weight: bold; color: #2980b9; }}
                .improvement {{ color: #27ae60; font-weight: bold; }}
                .worsening {{ color: #e74c3c; font-weight: bold; }}
                table {{ border-collapse: collapse; width: 100%; margin-bottom: 20px; }}
                th {{ background-color: #3498db; color: white; padding: 8px; text-align: left; }}
                td {{ padding: 8px; border-bottom: 1px solid #ddd; }}
                tr:nth-child(even) {{ background-color: #f2f2f2; }}
                .highlight {{ background-color: #e8f5e9; }}
                .summary-card {{
                    background-color: #f8f9fa;
                    border-radius: 5px;
                    padding: 15px;
                    margin-bottom: 20px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}
                .summary-title {{
                    font-weight: bold;
                    margin-bottom: 10px;
                    color: #2c3e50;
                }}
                .timeline {{
                    position: relative;
                    padding: 20px;
                    background: #f8f9fa;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .timeline-item {{
                    position: relative;
                    padding: 10px;
                    margin-bottom: 10px;
                    border-left: 3px solid #3498db;
                }}
                .timeline-time {{
                    font-weight: bold;
                    color: #2c3e50;
                }}
                .timeline-algo {{
                    color: #2980b9;
                    font-weight: bold;
                }}
                .switch-type {{
                    font-style: italic;
                    color: #7f8c8d;
                }}
                .manual-switch {{
                    color: #e67e22;
                }}
                .adaptive-switch {{
                    color: #27ae60;
                }}
            </style>
        </head>
        <body>
            <h2>CPU Scheduling Simulation Report</h2>
            
            <div class="summary-card">
                <div class="summary-title">Simulation Summary</div>
                <p><b>Total simulation time:</b> <span class="metric-value">{total_time}</span> time units</p>
                <p><b>Total processes scheduled:</b> <span class="metric-value">{overall_stats['total_processes']}</span></p>
                <p><b>CPU Utilization:</b> <span class="metric-value">{overall_stats['cpu_utilization']:.2f}%</span></p>
                <p><b>Throughput:</b> <span class="metric-value">{overall_stats['throughput']:.2f}</span> processes/time unit</p>
            </div>
            
            <div class="summary-card">
                <div class="summary-title">Overall Performance Metrics</div>
                <p><b>Average Waiting Time:</b> <span class="metric-value">{overall_stats['avg_waiting']:.2f}</span> time units</p>
                <p><b>Average Turnaround Time:</b> <span class="metric-value">{overall_stats['avg_turnaround']:.2f}</span> time units</p>
                <p><b>Average Response Time:</b> <span class="metric-value">{overall_stats['avg_response']:.2f}</span> time units</p>
            </div>
            
            <h3>Algorithm Timeline</h3>
            <div class="timeline">
        """
        
        # Add timeline visualization
        for period in algorithm_periods:
            if period["end"] > period["start"]:  # Only show meaningful periods
                switch_type_class = "manual-switch" if period["switch_type"] == "manual" else "adaptive-switch"
                report += f"""
                    <div class="timeline-item">
                        <div class="timeline-time">Time {period['start']} - {period['end']}</div>
                        <div class="timeline-algo">Algorithm: {period['algorithm']}</div>
                        <div class="switch-type {switch_type_class}">Switch type: {period['switch_type'].title()}</div>
                        <div>Processes completed: {period['completed']}</div>
                        <div>Average waiting time: {period['avg_waiting']:.2f}</div>
                        <div>Average turnaround time: {period['avg_turnaround']:.2f}</div>
                        <div>Average response time: {period['avg_response']:.2f}</div>
                    </div>
                """
        
        report += """
            </div>
            
            <h3>Algorithm Timeline (Table View)</h3>
            <table>
                <tr>
                    <th>Time Period</th>
                    <th>Algorithm</th>
                    <th>Switch Type</th>
                    <th>Processes Completed</th>
                    <th>Avg Waiting</th>
                    <th>Avg Turnaround</th>
                    <th>Avg Response</th>
                </tr>
            </table>
        """
        
        for period in algorithm_periods:
            if period["end"] > period["start"]:  # Only show meaningful periods
                report += f"""
                    <tr>
                        <td>{period['start']}-{period['end']}</td>
                        <td>{period['algorithm']}</td>
                        <td>{period['switch_type'].title()}</td>
                        <td>{period['completed']}</td>
                        <td>{period['avg_waiting']:.2f}</td>
                        <td>{period['avg_turnaround']:.2f}</td>
                        <td>{period['avg_response']:.2f}</td>
                    </tr>
                """
        
        report += """
            </table>
        """
        
        # Add algorithm comparison section
        if len(algorithm_comparison) > 1:
            report += """
            <h3>Algorithm Performance Comparison</h3>
            <table>
                <tr>
                    <th>Algorithm</th>
                    <th>Processes</th>
                    <th>Avg Waiting</th>
                    <th>Avg Turnaround</th>
                    <th>Avg Response</th>
                </tr>
            """
            
            best_waiting = float('inf')
            best_algo = None
            
            for algo, data in algorithm_comparison.items():
                if data["total_processes"] > 0:
                    avg_waiting = data["total_waiting"] / data["total_processes"]
                    avg_turnaround = data["total_turnaround"] / data["total_processes"]
                    avg_response = data["total_response"] / data["total_processes"]
                    
                    if avg_waiting < best_waiting:
                        best_waiting = avg_waiting
                        best_algo = algo
                    
                    highlight = "class='highlight'" if algo == best_algo else ""
                    
                    report += f"""
                        <tr {highlight}>
                            <td>{algo}</td>
                            <td>{data['total_processes']}</td>
                            <td>{avg_waiting:.2f}</td>
                            <td>{avg_turnaround:.2f}</td>
                            <td>{avg_response:.2f}</td>
                        </tr>
                    """
            
            report += """
            </table>
            """
        
        # Add algorithm switch comparisons
        if switch_comparisons:
            report += """
            <h3>Algorithm Switch Impact Analysis</h3>
            <table>
                <tr>
                    <th>Switch Time</th>
                    <th>From</th>
                    <th>To</th>
                    <th>Waiting Δ</th>
                    <th>Turnaround Δ</th>
                    <th>Response Δ</th>
                    <th>Processes Before</th>
                    <th>Processes After</th>
                </tr>
            """
            
            for comp in switch_comparisons:
                # Determine styling for differences
                waiting_style = "improvement" if comp["waiting_diff"] < 0 else "worsening"
                turnaround_style = "improvement" if comp["turnaround_diff"] < 0 else "worsening"
                response_style = "improvement" if comp["response_diff"] < 0 else "worsening"
                
                report += f"""
                    <tr>
                        <td>{comp['switch_time']}</td>
                        <td>{comp['from_algorithm']}</td>
                        <td>{comp['to_algorithm']}</td>
                        <td><span class="{waiting_style}">{comp['waiting_diff']:+.2f}</span></td>
                        <td><span class="{turnaround_style}">{comp['turnaround_diff']:+.2f}</span></td>
                        <td><span class="{response_style}">{comp['response_diff']:+.2f}</span></td>
                        <td>{comp['processes_before']}</td>
                        <td>{comp['processes_after']}</td>
                    </tr>
                """
            
            report += """
            </table>
            """
        
        # Add detailed process completion
        report += """
            <h3>Detailed Process Completion</h3>
            <table>
                <tr>
                    <th>Process ID</th>
                    <th>Completion Time</th>
                    <th>Algorithm</th>
                    <th>Waiting Time</th>
                    <th>Turnaround Time</th>
                    <th>Response Time</th>
                </tr>
            """
        
        for process in stats["completion_order"]:
            report += f"""
                <tr>
                    <td>{process['pid']}</td>
                    <td>{process['completion_time']}</td>
                    <td>{process['algorithm']}</td>
                    <td>{process['waiting_time']:.2f}</td>
                    <td>{process['turnaround_time']:.2f}</td>
                    <td>{process['response_time']:.2f}</td>
                </tr>
            """
        
        report += """
            </table>
            
            <h3>Conclusions</h3>
        """
        
        if algorithm_comparison:
            best_algo = None
            best_waiting = float('inf')
            for algo, data in algorithm_comparison.items():
                if data["total_processes"] > 0:
                    current_avg = data["total_waiting"] / data["total_processes"]
                    if current_avg < best_waiting:
                        best_waiting = current_avg
                        best_algo = algo
            
            if best_algo:
                report += f"""
                <p>The <span class="period-algo">{best_algo}</span> algorithm demonstrated the best performance with an average waiting time of {best_waiting:.2f}.</p>
                """
                
                if switch_comparisons:
                    improvements = sum(1 for c in switch_comparisons if c["waiting_diff"] < 0)
                    report += f"""
                    <p>Algorithm switches resulted in <span class="improvement">{improvements} improvements</span> and <span class="worsening">{len(switch_comparisons)-improvements} worsenings</span> in waiting time.</p>
                    """
        
        report += """
        </body>
        </html>
        """
        
        return report

    def modify_process(self):
        """Handle process modification with different constraints based on simulation state"""
        selected = self.process_table.selectedItems()
        if not selected:
            print("Please select a process to modify")
            return
            
        row = selected[0].row()
        pid = self.process_table.item(row, 1).text()
        
        # Find the process in the scheduler
        process = None
        if self.scheduler.simulation_running:
            process = next((p for p in self.scheduler.running_processes if p["id"] == pid), None)
        else:
            process = next((p for p in self.scheduler.process_list if p["id"] == pid), None)
            
        if not process:
            print(f"Process {pid} not found")
            return
            
        # Create modification dialog
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Modify Process {pid}")
        layout = QVBoxLayout()
        
        # Create input fields
        arrival_time_input = QLineEdit(str(process["arrival"]))
        burst_time_input = QLineEdit(str(process["burst"]))
        priority_input = QLineEdit(str(process["priority"]))
        
        # Add labels and inputs to layout
        layout.addWidget(QLabel("Arrival Time:"))
        layout.addWidget(arrival_time_input)
        layout.addWidget(QLabel("Burst Time:"))
        layout.addWidget(burst_time_input)
        layout.addWidget(QLabel("Priority:"))
        layout.addWidget(priority_input)
        
        # Add buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | 
            QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)
        
        dialog.setLayout(layout)
        
        # Disable fields based on simulation state
        if self.scheduler.simulation_running:
            # If process has started running, disable arrival time
            if process["start_time"] is not None:
                arrival_time_input.setEnabled(False)
                arrival_time_input.setStyleSheet("background-color: #f0f0f0;")
            
            # If process has been running, ensure burst time is greater than running time
            if process["running_time"] > 0:
                burst_time_input.setPlaceholderText(f"Must be > {process['running_time']}")
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                # Get new values
                new_arrival = int(arrival_time_input.text())
                new_burst = int(burst_time_input.text())
                new_priority = int(priority_input.text())
                
                # Store current simulation state
                was_running = self.timer.isActive()
                if was_running:
                    self.timer.stop()  # Pause simulation temporarily
                
                # Validate changes based on simulation state
                if self.scheduler.simulation_running:
                    if process["start_time"] is not None:
                        # Process has started running
                        if new_arrival != process["arrival"]:
                            print("Cannot change arrival time of a running process")
                            return
                        
                        if new_burst <= process["running_time"]:
                            print(f"Burst time must be greater than running time ({process['running_time']})")
                            return
                            
                        # Use scheduler's modify_process method
                        if not self.scheduler.modify_process(pid, new_burst, new_priority):
                            print("Failed to modify process")
                            return
                    else:
                        # Process hasn't started running yet
                        if new_arrival < self.scheduler.current_time:
                            print("New arrival time cannot be in the past")
                            return
                        # Use scheduler's modify_process method with arrival time
                        if not self.scheduler.modify_process(pid, new_burst, new_priority, new_arrival):
                            print("Failed to modify process")
                            return
                else:
                    # Simulation not running, update process directly
                    process["arrival"] = new_arrival
                    process["burst"] = new_burst
                    process["priority"] = new_priority
                    process["remaining"] = new_burst
                
                # Update the display
                self.update_process_table()
                self.update_gantt_chart()
                
                # Resume simulation if it was running before
                if was_running:
                    self.timer.start()
                
            except ValueError:
                print("Please enter valid numbers for all fields")

class PerformanceReportDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Performance Report")
        self.setGeometry(150, 150, 800, 600)
        
        layout = QVBoxLayout()
        
        # Create report display area
        self.report_display = QTextEdit()
        self.report_display.setReadOnly(True)
        self.report_display.setStyleSheet("""
            QTextEdit {
                font-size: 14px;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 10px;
            }
        """)
        layout.addWidget(self.report_display)
        
        # Add close button
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def set_report(self, html_content):
        self.report_display.setHtml(html_content)