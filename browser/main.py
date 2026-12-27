#!/usr/bin/env python3
"""
Decky Chrome - Custom fullscreen browser using QtWebEngine (Chromium).
Launched by the Decky plugin backend.
"""
import os
import sys
import argparse

# QtWebEngine must be imported before QApplication
from PySide6.QtCore import QUrl, Qt, QSize
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QToolBar, QLineEdit, 
    QPushButton, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QProgressBar, QSizePolicy
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings, QWebEnginePage
from PySide6.QtGui import QAction, QKeySequence, QIcon


class BrowserTab(QWebEngineView):
    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self._profile = profile
        page = QWebEnginePage(profile, self)
        self.setPage(page)
        
        # Enable useful settings
        settings = self.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        
    def createWindow(self, _type):
        # Handle new window requests by opening in same tab
        return self


class BrowserWindow(QMainWindow):
    def __init__(self, url="https://www.google.com", profile_path=None, fullscreen=True):
        super().__init__()
        self.setWindowTitle("Decky Chromium")
        self.resize(1280, 800)
        
        # Set up persistent profile for cookies/storage/widevine
        if profile_path:
            os.makedirs(profile_path, exist_ok=True)
            self.profile = QWebEngineProfile("decky-chrome", self)
            self.profile.setPersistentStoragePath(profile_path)
            self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
            cache_path = os.path.join(profile_path, "cache")
            os.makedirs(cache_path, exist_ok=True)
            self.profile.setCachePath(cache_path)
        else:
            self.profile = QWebEngineProfile.defaultProfile()
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Navigation toolbar
        nav = QToolBar("Navigation")
        nav.setMovable(False)
        nav.setIconSize(QSize(24, 24))
        self.addToolBar(nav)
        
        self.back_btn = QPushButton("←")
        self.back_btn.clicked.connect(self._go_back)
        nav.addWidget(self.back_btn)
        
        self.forward_btn = QPushButton("→")
        self.forward_btn.clicked.connect(self._go_forward)
        nav.addWidget(self.forward_btn)
        
        self.reload_btn = QPushButton("⟳")
        self.reload_btn.clicked.connect(self._reload)
        nav.addWidget(self.reload_btn)
        
        self.home_btn = QPushButton("⌂")
        self.home_btn.clicked.connect(self._go_home)
        nav.addWidget(self.home_btn)
        
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Enter URL...")
        self.url_bar.returnPressed.connect(self._navigate_to_url)
        nav.addWidget(self.url_bar)
        
        self.go_btn = QPushButton("Go")
        self.go_btn.clicked.connect(self._navigate_to_url)
        nav.addWidget(self.go_btn)
        
        self.new_tab_btn = QPushButton("+")
        self.new_tab_btn.clicked.connect(lambda: self.add_tab("https://www.google.com"))
        nav.addWidget(self.new_tab_btn)
        
        self.close_tab_btn = QPushButton("✕")
        self.close_tab_btn.clicked.connect(self._close_current_tab)
        nav.addWidget(self.close_tab_btn)
        
        self.fullscreen_btn = QPushButton("⛶")
        self.fullscreen_btn.clicked.connect(self._toggle_fullscreen)
        nav.addWidget(self.fullscreen_btn)
        
        # Tab widget
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._current_tab_changed)
        layout.addWidget(self.tabs)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setMaximumHeight(3)
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        
        # Keyboard shortcuts
        QAction("Quit", self, shortcut=QKeySequence("Ctrl+Q"), triggered=self.close).setParent(self)
        QAction("Reload", self, shortcut=QKeySequence("F5"), triggered=self._reload).setParent(self)
        QAction("Back", self, shortcut=QKeySequence("Alt+Left"), triggered=self._go_back).setParent(self)
        QAction("Forward", self, shortcut=QKeySequence("Alt+Right"), triggered=self._go_forward).setParent(self)
        QAction("Fullscreen", self, shortcut=QKeySequence("F11"), triggered=self._toggle_fullscreen).setParent(self)
        QAction("New Tab", self, shortcut=QKeySequence("Ctrl+T"), triggered=lambda: self.add_tab("https://www.google.com")).setParent(self)
        QAction("Close Tab", self, shortcut=QKeySequence("Ctrl+W"), triggered=self._close_current_tab).setParent(self)
        QAction("Focus URL", self, shortcut=QKeySequence("Ctrl+L"), triggered=self._focus_url).setParent(self)
        
        self.home_url = url
        self.add_tab(url)
        
        # Help visibility in gamescope / gaming mode
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        if fullscreen:
            self.showFullScreen()
        else:
            self.show()
        self.raise_()
        self.activateWindow()
    
    def add_tab(self, url):
        browser = BrowserTab(self.profile)
        browser.setUrl(QUrl(url))
        
        index = self.tabs.addTab(browser, "New Tab")
        self.tabs.setCurrentIndex(index)
        
        browser.urlChanged.connect(lambda qurl, b=browser: self._update_url(qurl, b))
        browser.loadFinished.connect(lambda ok, b=browser: self._update_title(b))
        browser.titleChanged.connect(lambda title, b=browser: self._update_tab_title(title, b))
        browser.loadProgress.connect(self.progress.setValue)
        browser.loadStarted.connect(lambda: self.progress.setValue(0))
        browser.loadFinished.connect(lambda _: self.progress.setValue(0))
        
        return browser
    
    def _current_browser(self):
        return self.tabs.currentWidget()
    
    def _close_tab(self, index):
        if self.tabs.count() <= 1:
            return
        widget = self.tabs.widget(index)
        self.tabs.removeTab(index)
        widget.deleteLater()
    
    def _close_current_tab(self):
        self._close_tab(self.tabs.currentIndex())
    
    def _current_tab_changed(self, index):
        browser = self.tabs.widget(index)
        if browser:
            self.url_bar.setText(browser.url().toString())
    
    def _navigate_to_url(self):
        url = self.url_bar.text().strip()
        if not url:
            return
        if not url.startswith(("http://", "https://", "file://", "about:")):
            if "." in url and " " not in url:
                url = "https://" + url
            else:
                url = "https://www.google.com/search?q=" + url.replace(" ", "+")
        browser = self._current_browser()
        if browser:
            browser.setUrl(QUrl(url))
    
    def _go_back(self):
        b = self._current_browser()
        if b: b.back()
    
    def _go_forward(self):
        b = self._current_browser()
        if b: b.forward()
    
    def _reload(self):
        b = self._current_browser()
        if b: b.reload()
    
    def _go_home(self):
        b = self._current_browser()
        if b: b.setUrl(QUrl(self.home_url))
    
    def _focus_url(self):
        self.url_bar.setFocus()
        self.url_bar.selectAll()
    
    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
    
    def _update_url(self, qurl, browser):
        if browser == self._current_browser():
            self.url_bar.setText(qurl.toString())
    
    def _update_title(self, browser):
        if browser == self._current_browser():
            self.setWindowTitle(f"Decky Chromium - {browser.title()}")
    
    def _update_tab_title(self, title, browser):
        index = self.tabs.indexOf(browser)
        if index >= 0:
            short = (title[:20] + "...") if len(title) > 20 else title
            self.tabs.setTabText(index, short or "New Tab")


def main():
    parser = argparse.ArgumentParser(description="Decky Chrome Browser")
    parser.add_argument("--url", default="https://www.google.com", help="Initial URL")
    parser.add_argument("--profile", default=None, help="Profile/data directory path")
    parser.add_argument("--no-fullscreen", action="store_true", help="Start windowed")
    args = parser.parse_args()
    
    # Required for QtWebEngine
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--enable-widevine-cdm --no-sandbox")
    
    app = QApplication(sys.argv)
    app.setApplicationName("Decky Chromium")
    
    window = BrowserWindow(
        url=args.url,
        profile_path=args.profile,
        fullscreen=not args.no_fullscreen
    )
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
