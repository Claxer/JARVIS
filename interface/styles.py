APP_STYLE = """
QWidget { background: #0b0e13; color: #e8edf5; font-family: 'Segoe UI'; font-size: 10pt; }
QMainWindow, QDialog { background: #090c11; }
QFrame#Header, QFrame#SidebarPanel, QFrame#Panel { background: #111720; border: 1px solid #202b38; border-radius: 10px; }
QLabel#Brand { color: #eaf5ff; font-size: 17pt; font-weight: 700; letter-spacing: 2px; }
QLabel#Muted { color: #8292a8; }
QLabel#SectionTitle { color: #dce9f7; font-size: 13pt; font-weight: 600; }
QTabWidget::pane { border: 1px solid #202b38; border-radius: 8px; top: -1px; }
QTabBar::tab { background: #111720; color: #91a2b8; padding: 10px 16px; margin-right: 4px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: #182638; color: #5eddf5; border-bottom: 2px solid #39c9e5; }
QPushButton { background: #182433; color: #dce9f7; border: 1px solid #2b3d51; border-radius: 6px; padding: 8px 13px; }
QPushButton:hover { background: #22354a; border-color: #43bad2; }
QPushButton:pressed { background: #14202d; }
QPushButton#Primary { background: #087e9c; border-color: #20abc8; color: white; font-weight: 600; }
QPushButton#Danger { background: #51232b; border-color: #873944; color: #ffdce0; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QListWidget, QTextBrowser { background: #0b1119; color: #e8edf5; border: 1px solid #293647; border-radius: 6px; padding: 8px; selection-background-color: #155d76; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border-color: #39c9e5; }
QListWidget::item { padding: 7px; border-radius: 4px; }
QListWidget::item:selected { background: #183349; color: #e7faff; }
QCheckBox { spacing: 8px; }
QScrollBar:vertical { background: #0b1119; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #2b4055; min-height: 24px; border-radius: 4px; }
QStatusBar { background: #0d131c; color: #8093a9; border-top: 1px solid #202b38; }
QToolTip { background: #172536; color: #e8edf5; border: 1px solid #344b61; padding: 5px; }
"""
