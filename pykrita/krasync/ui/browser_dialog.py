from PyQt5.QtWidgets import QDialog, QVBoxLayout, QListWidget, QPushButton, QLabel, QWidget, QAbstractItemView, QHBoxLayout
from PyQt5.QtCore import Qt, QThread, pyqtSignal
import os
import tempfile
from ..s3_syncer import S3Syncer
from krita import Krita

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

class S3BrowserDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("KraSync S3 File Browser")
        self.resize(500, 600)
        self.syncer = S3Syncer()
        self.init_ui()
        
        # Initial load
        self.refresh_list()

    def init_ui(self):
        layout = QVBoxLayout()

        self.status_label = QLabel("Fetching files from S3...")
        self.status_label.setWordWrap(True)
        
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.file_list.itemDoubleClicked.connect(self.open_selected)
        
        layout.addWidget(QLabel("Select a file to open from S3:"))
        layout.addWidget(self.file_list)
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_list)
        
        self.open_button = QPushButton("Open Selected")
        self.open_button.clicked.connect(self.open_selected)
        self.open_button.setEnabled(False)
        self.open_button.setDefault(True)

        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.reject)

        self.file_list.itemSelectionChanged.connect(lambda: self.open_button.setEnabled(len(self.file_list.selectedItems()) > 0))

        buttons.addWidget(self.refresh_button)
        buttons.addStretch()
        buttons.addWidget(self.open_button)
        buttons.addWidget(self.close_button)
        
        layout.addLayout(buttons)
        self.setLayout(layout)

    def refresh_list(self):
        self.status_label.setText("Fetching from S3...")
        self.status_label.setStyleSheet("color: blue;")
        self.file_list.clear()
        self.refresh_button.setEnabled(False)
        self.open_button.setEnabled(False)
        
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
                self.status_label.setText("No .kra files found in S3.")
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
        
        # Use Local Sync Directory from settings
        sync_dir = self.syncer.settings.local_sync_dir
        if not os.path.exists(sync_dir):
            try:
                os.makedirs(sync_dir, exist_ok=True)
            except Exception as e:
                self.status_label.setText(f"Error creating directory: {str(e)}")
                self.status_label.setStyleSheet("color: red;")
                return

        local_path = os.path.join(sync_dir, file_name)
        
        self.status_label.setText(f"Downloading {file_name} to {sync_dir}...")
        self.status_label.setStyleSheet("color: blue;")
        self.open_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.file_list.setEnabled(False)

        self.worker = Worker(self.syncer, "download", object_key, local_path)
        self.worker.finished.connect(lambda files, err: self.on_download_finished(local_path, err))
        self.worker.start()

    def on_download_finished(self, local_path, error):
        self.open_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        self.file_list.setEnabled(True)
        
        if error:
            self.status_label.setText(f"Download Error: {error}")
            self.status_label.setStyleSheet("color: red;")
        else:
            self.status_label.setText("Download complete. Opening...")
            self.status_label.setStyleSheet("color: green;")
            
            # Properly open and display the document
            doc = Krita.instance().openDocument(local_path)
            if doc:
                window = Krita.instance().activeWindow()
                if window:
                    window.addView(doc)
                self.accept()
            else:
                self.status_label.setText("Failed to open document in Krita.")
                self.status_label.setStyleSheet("color: red;")
