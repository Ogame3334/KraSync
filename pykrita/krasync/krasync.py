from krita import Extension, Krita
from .s3_syncer import S3Syncer
from .ui.settings_dialog import SettingsDialog
from .ui.browser_dialog import S3BrowserDialog
from PyQt5.QtWidgets import QMenu, QAction

class KraSyncExtension(Extension):
    def __init__(self, parent):
        super().__init__(parent)
        self.syncer = S3Syncer()
        # Connect syncer signals to UI
        self.syncer.syncStarted.connect(self.on_sync_started)
        self.syncer.syncFinished.connect(self.on_sync_finished)
        self.syncer.syncProgress.connect(self.on_sync_progress)
        self.syncer.syncFailed.connect(self.on_sync_failed)
        
        self.notifier = None
        self.browser_shown_this_session = False

    def setup(self):
        pass

    def createActions(self, window):
        # Create actions for the menu
        action_settings = window.createAction("krasync_settings", "KraSync Settings", "tools/scripts")
        action_settings.triggered.connect(self.show_settings)

        action_browser = window.createAction("krasync_browser", "S3 File Browser", "tools/scripts")
        action_browser.triggered.connect(self.show_browser)

        action_sync_now = window.createAction("krasync_sync_now", "Sync Current Image Now", "tools/scripts")
        action_sync_now.triggered.connect(self.sync_manual)

        # Add a custom menu to the menubar
        self._add_custom_menu(window)

        # Initialize notifier
        if not self.notifier:
            self.notifier = Krita.instance().notifier()
            if self.notifier:
                self.notifier.setActive(True)
                self.notifier.imageSaved.connect(self.on_image_saved)

        # Show the browser as a popup when Krita is launched (on the first window creation)
        if not self.browser_shown_this_session:
            self.browser_shown_this_session = True
            # We use a timer to show it slightly after startup so the main window is ready
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(500, self.show_browser)

    def _add_custom_menu(self, window):
        q_window = window.qwindow()
        menubar = q_window.menuBar()

        krasync_menu = None
        for action in menubar.actions():
            if action.text() == "KraSync":
                krasync_menu = action.menu()
                break

        if not krasync_menu:
            krasync_menu = QMenu("KraSync", menubar)
            menubar.addMenu(krasync_menu)
        
        # S3 Browser Popup
        browser_act = QAction("S3 File Browser...", krasync_menu)
        browser_act.triggered.connect(self.show_browser)
        krasync_menu.addAction(browser_act)

        # Sync Now
        sync_act = QAction("Sync Current Image Now", krasync_menu)
        sync_act.triggered.connect(self.sync_manual)
        krasync_menu.addAction(sync_act)

        # Settings
        settings_act = QAction("Settings...", krasync_menu)
        settings_act.triggered.connect(self.show_settings)
        krasync_menu.addAction(settings_act)

    def show_browser(self):
        dialog = S3BrowserDialog()
        dialog.exec_()

    def show_settings(self):
        dialog = SettingsDialog()
        dialog.exec_()

    def sync_manual(self):
        doc = Krita.instance().activeDocument()
        if doc:
            file_path = doc.fileName()
            if file_path:
                print(f"KraSync: Manually syncing {file_path}")
                self.syncer.sync_file_async(file_path)
            else:
                print("KraSync: Active document has no file path (not saved yet).")
        else:
            print("KraSync: No active document found.")

    def on_image_saved(self, filename):
        print(f"KraSync: Detected save event for {filename}")
        self.syncer.sync_file_async(filename)

    def on_sync_started(self, filename):
        self.show_status(f"KraSync: Starting upload of {filename}...")

    def on_sync_finished(self, filename):
        self.show_status(f"KraSync: Upload complete: {filename}")

    def on_sync_progress(self, filename, percentage):
        self.show_status(f"KraSync: Uploading {filename} ({percentage}%)")

    def on_sync_failed(self, filename, error):
        self.show_status(f"KraSync Error: Failed to upload {filename}: {error}")

    def show_status(self, message):
        window = Krita.instance().activeWindow()
        if window:
            qwin = window.qwindow()
            if qwin:
                # showMessage(message, timeout_ms)
                # 0 means the message is shown until the next showMessage() call
                qwin.statusBar().showMessage(message)
        print(message)
