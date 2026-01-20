from krita import DockWidget, Krita
from PyQt5.QtWidgets import QVBoxLayout, QListWidget, QPushButton, QLabel, QWidget, QAbstractItemView
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import os
import tempfile
from ..s3_syncer import S3Syncer

class Worker(QThread):
    finished = pyqtSignal(list, str) # list of files, error message

    def __init__(self, syncer, action_type="list", object_key=None, local_path=None):
        super().__init__()
        self.syncer = syncer
        self.action_type = action_type
        self.object_key = object_key
        self.local_path = local_path

    def run(self):
        try:
            if self.action_type == "list":
                files = self.syncer.list_files()
                self.finished.emit(files, "")
            elif self.action_type == "download":
                self.syncer.download_file(self.object_key, self.local_path)
                self.finished.emit([self.local_path], "")
        except Exception as e:
            self.finished.emit([], str(e))

class S3FileBrowserDock(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KraSync S3 Browser")
        self.syncer = S3Syncer()
        self.init_ui()

    def init_ui(self):
        main_widget = QWidget()
        layout = QVBoxLayout()

        self.status_label = QLabel("Click Refresh to load files")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: gray;")
        
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SingleSelection)
        
        self.refresh_button = QPushButton("Refresh List")
        self.refresh_button.clicked.connect(self.refresh_list)
        
        self.open_button = QPushButton("Open Selected")
        self.open_button.clicked.connect(self.open_selected)
        self.open_button.setEnabled(False)

        self.file_list.itemSelectionChanged.connect(lambda: self.open_button.setEnabled(len(self.file_list.selectedItems()) > 0))

        layout.addWidget(self.status_label)
        layout.addWidget(self.file_list)
        layout.addWidget(self.refresh_button)
        layout.addWidget(self.open_button)

        main_widget.setLayout(layout)
        self.setWidget(main_widget)

    def canvasChanged(self, canvas):
        pass

    def refresh_list(self):
        self.status_label.setText("Fetching from S3...")
        self.status_label.setStyleSheet("color: blue;")
        self.file_list.clear()
        self.refresh_button.setEnabled(False)
        
        self.worker = Worker(self.syncer, "list")
        self.worker.finished.connect(self.on_list_finished)
        self.worker.start()

    def on_list_finished(self, files, error):
        self.refresh_button.setEnabled(True)
        if error:
            self.status_label.setText(f"Error: {error}")
            self.status_label.setStyleSheet("color: red;")
        else:
            if not files:
                self.status_label.setText("No .kra files found.")
                self.status_label.setStyleSheet("color: orange;")
            else:
                self.status_label.setText(f"Found {len(files)} files.")
                self.status_label.setStyleSheet("color: green;")
                for f in files:
                    self.file_list.addItem(f)

    def open_selected(self):
        selected = self.file_list.currentItem()
        if not selected:
            return
        
        object_key = selected.text()
        file_name = os.path.basename(object_key)
        
        # Create temp file path
        temp_dir = tempfile.gettempdir()
        local_path = os.path.join(temp_dir, file_name)
        
        self.status_label.setText(f"Downloading {file_name}...")
        self.status_label.setStyleSheet("color: blue;")
        self.open_button.setEnabled(False)
        self.refresh_button.setEnabled(False)

        self.worker = Worker(self.syncer, "download", object_key, local_path)
        self.worker.finished.connect(lambda files, err: self.on_download_finished(local_path, err))
        self.worker.start()

    def on_download_finished(self, local_path, error):
        self.open_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        
        if error:
            self.status_label.setText(f"Download Error: {error}")
            self.status_label.setStyleSheet("color: red;")
        else:
            self.status_label.setText("Download complete. Opening...")
            self.status_label.setStyleSheet("color: green;")
            Krita.instance().openDocument(local_path)
