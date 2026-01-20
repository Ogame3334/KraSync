from PyQt5.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QCheckBox, QHBoxLayout, QLabel, QFileDialog
from ..settings_manager import SettingsManager

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("KraSync Settings")
        self.settings = SettingsManager()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()

        self.key_edit = QLineEdit(self.settings.aws_access_key)
        self.secret_edit = QLineEdit(self.settings.aws_secret_key)
        self.secret_edit.setEchoMode(QLineEdit.Password)
        self.bucket_edit = QLineEdit(self.settings.bucket_name)
        self.region_edit = QLineEdit(self.settings.region)
        self.endpoint_url_edit = QLineEdit(self.settings.endpoint_url)
        self.prefix_edit = QLineEdit(self.settings.prefix)
        
        # Local Sync Dir with Browse button
        self.sync_dir_edit = QLineEdit(self.settings.local_sync_dir)
        self.sync_dir_browse = QPushButton("Browse...")
        self.sync_dir_browse.clicked.connect(self.browse_sync_dir)
        sync_dir_layout = QHBoxLayout()
        sync_dir_layout.addWidget(self.sync_dir_edit)
        sync_dir_layout.addWidget(self.sync_dir_browse)

        self.enabled_check = QCheckBox()
        self.enabled_check.setChecked(self.settings.enabled)

        form.addRow("Enabled:", self.enabled_check)
        form.addRow("AWS Access Key:", self.key_edit)
        form.addRow("AWS Secret Key:", self.secret_edit)
        form.addRow("S3 Bucket Name:", self.bucket_edit)
        form.addRow("S3 Region:", self.region_edit)
        form.addRow("Endpoint URL (Optional):", self.endpoint_url_edit)
        form.addRow("S3 Prefix (Folder):", self.prefix_edit)
        form.addRow("Local Sync Directory:", sync_dir_layout)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.save_button.clicked.connect(self.save_settings)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.cancel_button)
        layout.addLayout(buttons)

        self.setLayout(layout)

    def browse_sync_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Local Sync Directory", self.sync_dir_edit.text())
        if directory:
            self.sync_dir_edit.setText(directory)

    def save_settings(self):
        self.settings.set_setting("aws_access_key", self.key_edit.text().strip())
        self.settings.set_setting("aws_secret_key", self.secret_edit.text().strip())
        self.settings.set_setting("bucket_name", self.bucket_edit.text().strip())
        self.settings.set_setting("region", self.region_edit.text().strip())
        self.settings.set_setting("endpoint_url", self.endpoint_url_edit.text().strip())
        self.settings.set_setting("prefix", self.prefix_edit.text().strip())
        self.settings.set_setting("local_sync_dir", self.sync_dir_edit.text().strip())
        self.settings.set_setting("enabled", "true" if self.enabled_check.isChecked() else "false")
        self.accept()
