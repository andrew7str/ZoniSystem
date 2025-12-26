import sys
import os
import psutil
import datetime
import subprocess
from PyQt6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QGridLayout, QLabel, 
    QGroupBox, QVBoxLayout, QProgressBar, QTextEdit, QLineEdit, 
    QHBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QTreeView, QPushButton
)
from PyQt6.QtGui import QFileSystemModel
from PyQt6.QtCore import Qt, QTimer, QPoint, QEvent, QUrl
from PyQt6.QtGui import QDesktopServices as q_openUrl

# Sci-Fi Stylesheet
STYLESHEET = """
    QMainWindow, QWidget {
        background-color: rgba(5, 15, 10, 0.9);
    }
    QGroupBox {
        color: #00E676;
        border: 1px solid #00E676;
        border-radius: 5px;
        margin-top: 1ex;
        font-family: "Monospace";
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top center;
        padding: 0 3px;
        color: #66FFB2;
    }
    QLabel {
        color: #00E676;
        background-color: transparent;
        font-family: "Monospace";
    }
    QTextEdit, QLineEdit, QTableWidget, QTreeView {
        background-color: #000000;
        color: #00E676;
        border: 1px solid #00E676;
        font-family: "Monospace";
    }
    QTreeView { alternate-background-color: #031003; }
    QHeaderView::section {
        background-color: #00E676;
        color: #000000;
        border: 1px solid #000000;
        padding: 4px;
    }
    QProgressBar {
        border: 1px solid #00E676;
        border-radius: 5px;
        text-align: center;
        color: #000000;
        background-color: #052515;
    }
    QProgressBar::chunk {
        background-color: #00E676;
        width: 10px; 
    }
    QPushButton#KeyButton {
        background-color: #082010;
        color: #00E676;
        border: 1px solid #00E676;
        border-radius: 3px;
        padding: 5px;
    }
    QPushButton#KeyButton[pressed_state="true"] {
        background-color: #00E676; /* Highlight color when pressed */
        color: #000000;
    }
"""

class SystemInfoWidget(QGroupBox):
    def __init__(self):
        super().__init__("REAL-TIME SYSTEM MONITOR")
        layout = QHBoxLayout()
        self.setLayout(layout)
        
        cpu_box = QVBoxLayout()
        cpu_label = QLabel("CPU"); cpu_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cpu_usage_bar = QProgressBar(); self.cpu_usage_bar.setFormat(f"%p% - {psutil.cpu_count(logical=True)} Cores")
        cpu_box.addWidget(cpu_label); cpu_box.addWidget(self.cpu_usage_bar)
        layout.addLayout(cpu_box)

        mem_box = QVBoxLayout()
        mem_label = QLabel("RAM"); mem_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ram_usage_bar = QProgressBar(); total_ram = psutil.virtual_memory().total / (1024**3); self.ram_usage_bar.setFormat(f"%p% / {total_ram:.1f}GiB")
        mem_box.addWidget(mem_label); mem_box.addWidget(self.ram_usage_bar)
        layout.addLayout(mem_box)

        boot_box = QVBoxLayout()
        boot_label = QLabel("LAST BOOT")
        boot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        boot_time = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M")
        self.boot_time_label = QLabel(boot_time)
        self.boot_time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        boot_box.addWidget(boot_label); boot_box.addWidget(self.boot_time_label)
        layout.addLayout(boot_box)

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(1000)

    def update_stats(self):
        self.cpu_usage_bar.setValue(int(psutil.cpu_percent()))
        self.ram_usage_bar.setValue(int(psutil.virtual_memory().percent))
        self.cpu_usage_bar.setFormat(f"{int(psutil.cpu_percent())}% - {psutil.cpu_count(logical=True)} Cores")
        total_ram = psutil.virtual_memory().total / (1024**3)
        self.ram_usage_bar.setFormat(f"{int(psutil.virtual_memory().percent)}% / {total_ram:.1f}GiB")

class TerminalWidget(QGroupBox):
    def __init__(self):
        super().__init__("Terminal")
        layout = QVBoxLayout()
        self.setLayout(layout)
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        layout.addWidget(self.output_area)
        self.input_line = QLineEdit()
        self.input_line.returnPressed.connect(self.run_command)
        layout.addWidget(self.input_line)

    def run_command(self):
        command = self.input_line.text()
        self.input_line.clear()
        self.output_area.append(f"$ {command}")
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
            if result.stdout: self.output_area.append(result.stdout)
            if result.stderr: self.output_area.append(result.stderr)
        except subprocess.TimeoutExpired:
            self.output_area.append("Error: Command timed out.")
        except Exception as e:
            self.output_area.append(f"Error: {e}")
        self.output_area.ensureCursorVisible()

class ProcessListWidget(QGroupBox):
    def __init__(self):
        super().__init__("PROCESSES")
        layout = QVBoxLayout()
        self.setLayout(layout)
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["PID", "Name", "CPU %"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_processes)
        self.timer.start(3000)
        self.update_processes()

    def update_processes(self):
        processes = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            try: processes.append(p.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass
        processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
        self.table.setRowCount(len(processes))
        for i, proc in enumerate(processes):
            self.table.setItem(i, 0, QTableWidgetItem(str(proc['pid'])))
            self.table.setItem(i, 1, QTableWidgetItem(proc['name']))
            self.table.setItem(i, 2, QTableWidgetItem(f"{proc['cpu_percent']:.2f}"))

class FileSystemWidget(QGroupBox):
    def __init__(self):
        super().__init__("FILE EXPLORER")
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Current Path Display
        self.current_path_label = QLabel(os.path.expanduser('~'))
        layout.addWidget(self.current_path_label)

        # Back Button
        back_button = QPushButton("<- Back")
        back_button.setObjectName("KeyButton") # Re-use styling
        back_button.clicked.connect(self.go_back)
        layout.addWidget(back_button)

        self.model = QFileSystemModel()
        self.model.setRootPath(os.path.expanduser('~'))
        
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(self.model.index(os.path.expanduser('~')))
        self.tree.hideColumn(1)
        self.tree.hideColumn(2)
        self.tree.hideColumn(3)
        self.tree.doubleClicked.connect(self.open_selected_item)
        self.tree.clicked.connect(self.update_path_display)
        
        layout.addWidget(self.tree)

    def update_path_display(self, index):
        self.current_path_label.setText(self.model.filePath(index))

    def open_selected_item(self, index):
        path = self.model.filePath(index)
        if self.model.isDir(index):
            self.tree.setRootIndex(index)
            self.current_path_label.setText(path)
        else:
            # Open file with default application
            try:
                q_openUrl(QUrl.fromLocalFile(path))
            except Exception as e:
                self.current_path_label.setText(f"Error opening file: {e}")

    def go_back(self):
        current_path = self.model.filePath(self.tree.rootIndex())
        parent_path = os.path.dirname(current_path)
        if parent_path != current_path: # Prevent going above root
            parent_index = self.model.index(parent_path)
            self.tree.setRootIndex(parent_index)
            self.current_path_label.setText(parent_path)


class KeyboardWidget(QGroupBox):
    def __init__(self):
        super().__init__("KEYBOARD")
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        key_rows = [
            ['`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', 'Backspace'],
            ['Tab', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '[', ']', '\\'],
            ['Caps', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';', "'", 'Enter'],
            ['Shift', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '/', 'Shift'],
            ['Ctrl', 'Alt', 'Space', 'Alt', 'Ctrl']
        ]

        # Map Qt.Key enums to string representations used in key_rows
        # This mapping is incomplete but covers common keys
        self.key_map = {
            Qt.Key.Key_QuoteLeft: '`', Qt.Key.Key_1: '1', Qt.Key.Key_2: '2', Qt.Key.Key_3: '3',
            Qt.Key.Key_4: '4', Qt.Key.Key_5: '5', Qt.Key.Key_6: '6', Qt.Key.Key_7: '7',
            Qt.Key.Key_8: '8', Qt.Key.Key_9: '9', Qt.Key.Key_0: '0', Qt.Key.Key_Minus: '-',
            Qt.Key.Key_Equal: '=', Qt.Key.Key_Backspace: 'Backspace', Qt.Key.Key_Tab: 'Tab',
            Qt.Key.Key_Q: 'Q', Qt.Key.Key_W: 'W', Qt.Key.Key_E: 'E', Qt.Key.Key_R: 'R',
            Qt.Key.Key_T: 'T', Qt.Key.Key_Y: 'Y', Qt.Key.Key_U: 'U', Qt.Key.Key_I: 'I',
            Qt.Key.Key_O: 'O', Qt.Key.Key_P: 'P', Qt.Key.Key_BracketLeft: '[',
            Qt.Key.Key_BracketRight: ']', Qt.Key.Key_Backslash: '\\',
            Qt.Key.Key_CapsLock: 'Caps', Qt.Key.Key_A: 'A', Qt.Key.Key_S: 'S',
            Qt.Key.Key_D: 'D', Qt.Key.Key_F: 'F', Qt.Key.Key_G: 'G', Qt.Key.Key_H: 'H',
            Qt.Key.Key_J: 'J', Qt.Key.Key_K: 'K', Qt.Key.Key_L: 'L',
            Qt.Key.Key_Semicolon: ';', Qt.Key.Key_Apostrophe: "'", Qt.Key.Key_Return: 'Enter',
            Qt.Key.Key_Shift: 'Shift', Qt.Key.Key_Z: 'Z', Qt.Key.Key_X: 'X',
            Qt.Key.Key_C: 'C', Qt.Key.Key_V: 'V', Qt.Key.Key_B: 'B', Qt.Key.Key_N: 'N',
            Qt.Key.Key_M: 'M', Qt.Key.Key_Comma: ',', Qt.Key.Key_Period: '.',
            Qt.Key.Key_Slash: '/', Qt.Key.Key_Control: 'Ctrl', Qt.Key.Key_Alt: 'Alt',
            Qt.Key.Key_Space: 'Space'
        }
        # Reverse map for quick lookup
        self.reverse_key_map = {v: k for k, v in self.key_map.items()}

        self.key_buttons = {} # Store references to QPushButton objects

        for row_keys in key_rows:
            row_layout = QHBoxLayout()
            for key_text in row_keys:
                key_button = QPushButton(key_text)
                key_button.setObjectName("KeyButton")
                key_button.setFocusPolicy(Qt.FocusPolicy.NoFocus) # Prevent stealing focus
                key_button.setEnabled(False) # Non-functional, visual only
                
                # Store button reference
                if key_text in self.reverse_key_map:
                    qt_key_code = self.reverse_key_map[key_text]
                    # Handle duplicate Shift, Ctrl, Alt if they appear multiple times in key_rows
                    if qt_key_code not in self.key_buttons:
                        self.key_buttons[qt_key_code] = key_button

                if key_text in ['Backspace', 'Tab', 'Caps', 'Enter', 'Shift', 'Ctrl', 'Alt']:
                    row_layout.addWidget(key_button, 2)
                elif key_text == 'Space':
                    row_layout.addWidget(key_button, 8)
                else:
                    row_layout.addWidget(key_button, 1)
            main_layout.addLayout(row_layout)
    
    def highlight_key(self, qt_key_code):
        if qt_key_code in self.key_buttons:
            button = self.key_buttons[qt_key_code]
            button.setProperty("pressed_state", True) # Use property for stylesheet
            button.style().polish(button) # Re-polish to apply style change
            QTimer.singleShot(150, lambda: self.unhighlight_key(qt_key_code)) # Unhighlight after 150ms

    def unhighlight_key(self, qt_key_code):
        if qt_key_code in self.key_buttons:
            button = self.key_buttons[qt_key_code]
            button.setProperty("pressed_state", False)
            button.style().polish(button) # Revert style change

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Py-SciFi-Terminal")
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.grid_layout = QGridLayout()
        central_widget.setLayout(self.grid_layout)

        self.system_info = SystemInfoWidget()
        self.grid_layout.addWidget(self.system_info, 0, 0, 1, 2)
        
        self.terminal_widget = TerminalWidget()
        self.grid_layout.addWidget(self.terminal_widget, 1, 0)
        
        right_pane = QVBoxLayout()
        self.process_list_widget = ProcessListWidget()
        right_pane.addWidget(self.process_list_widget)
        self.file_system_widget = FileSystemWidget()
        right_pane.addWidget(self.file_system_widget)
        right_pane_widget = QWidget()
        right_pane_widget.setLayout(right_pane)
        self.grid_layout.addWidget(right_pane_widget, 1, 1)
        
        self.keyboard_widget = KeyboardWidget()
        self.grid_layout.addWidget(self.keyboard_widget, 2, 0, 1, 2)

        self.grid_layout.setColumnStretch(0, 5)
        self.grid_layout.setColumnStretch(1, 2)
        self.grid_layout.setRowStretch(0, 0)
        self.grid_layout.setRowStretch(1, 4)
        self.grid_layout.setRowStretch(2, 1)

        app.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            if self.keyboard_widget:
                self.keyboard_widget.highlight_key(event.key())
        return super().eventFilter(obj, event)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.showFullScreen()
    sys.exit(app.exec())