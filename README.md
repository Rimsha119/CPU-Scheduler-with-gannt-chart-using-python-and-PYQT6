# CPU Scheduling Simulator

## 1. Overview
The **CPU Scheduling Simulator** is an educational tool designed to demonstrate and visualize various CPU scheduling algorithms used in operating systems.  
It provides an interactive environment for understanding process scheduling concepts, algorithm behaviors, and performance metrics.

---

## 1.2 Tools and Technologies Used

**Programming Language:**  
- Python 3.9

**GUI Framework:**  
- PyQt6

**Visualization Libraries:**  
- `pyqtgraph` (for Gantt chart)  
- Qt Charts (for performance metrics)

**Development Environment:**  
- Windows 10  
- Visual Studio Code  
- Git for version control

---

## 1.3 Core Features

### 1. Multiple Scheduling Algorithms
Implements six fundamental CPU scheduling algorithms:
1. First-Come-First-Served (FCFS)  
2. Shortest Job First (SJF)  
3. Priority Scheduling  
4. Round Robin (RR)  
5. Shortest Remaining Time First (SRTF)  
6. Multi-Level Feedback Queue (MLFQ)

---

### 2. Adaptive Scheduling Mode
- Dynamically switches algorithms based on workload characteristics.  
- Analyzes process mix every 5 time units.  
- Makes switching decisions based on workload analysis.  
- Maintains a **minimum 10 time units** between switches.  
- Logs all adaptive decisions with reasoning.

---

### 3. Process Management
- Add processes with: Process ID, Burst time, Priority, Optional arrival time.  
- Remove processes during simulation.  
- Modify process parameters:  
  - Burst time (with runtime constraints)  
  - Priority  
  - Arrival time (if not yet started)  
- Process state tracking: Remaining time, Waiting time, Running time, Completion status, Queue position (for MLFQ).

---

### 4. Simulation Control
- Start / Pause / Reset simulation.  
- Real-time visualization of:  
  - Current time  
  - Process states  
  - Scheduling decisions  
  - Gantt chart  
- Manual algorithm switching during simulation.

---

## 1.4 Statistics & Analysis

### 1. Real-time Performance Metrics
- **Per-process statistics:** Waiting time, Turnaround time, Response time.  
- **System-wide metrics:**  
  - Average waiting time  
  - Average turnaround time  
  - Average response time  
  - CPU utilization percentage  
  - Throughput (processes/time unit)

### 2. Comprehensive Performance Report
- HTML-formatted detailed analysis.  
- Includes:  
  - Simulation summary  
  - Algorithm timeline visualization  
  - Performance comparison tables  
  - Switch impact analysis (Δ metrics)  
  - Detailed process completion data  
  - Conclusions and recommendations

---

## 1.6 Educational Features

### 1. Interactive Learning Mode
- Detailed explanations of:  
  - Workload types (I/O-bound vs CPU-bound)  
  - Algorithm behaviors under different loads  
  - Full algorithm description  
  - Collapsible sections for focused learning  
- Practical examples and scenarios.

### 2. Algorithm Characteristics
- For each algorithm:  
  - Key properties  
  - Advantages  
  - Disadvantages  
  - Best use case  
  - Potential issues (starvation, convoy effect)

### 3. Adaptive Scheduling Insights
- Shows reasoning behind automatic switches.  
- Demonstrates how different algorithms handle:  
  - Mixed workloads  
  - Priority inversion  
  - Long-running processes  
  - Interactive processes

---

## 1.7 Advanced Features

### 1. MLFQ Configuration
- Adjustable time quantum for each queue level.  
- Visual queue level tracking.  
- Process promotion/demotion visualization.  
- Default quantum: **8, 16, 32** (configurable).

### 2. Round Robin Customization
- Adjustable time quantum.  
- Real-time quantum remaining display.  
- Queue visualization.

### 3. State Persistence
- Process list maintained between simulations.  
- Statistics preserved until explicit reset.  
- Algorithm changes logged with timestamps.
