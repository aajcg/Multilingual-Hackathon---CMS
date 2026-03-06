
import sys
import requests
import datetime
import threading
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QListWidget, QLabel, QListWidgetItem, QStackedWidget, QPushButton,
    QTextEdit, QLineEdit, QSplitter, QScrollArea, QFrame, QMenu
)
from PyQt6.QtGui import QIcon, QColor, QFont, QPixmap, QPainter, QLinearGradient, QAction
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QUrl
from i18n import t, set_language, on_language_changed, LANGUAGES, get_language

COLORS = {
    "primary": "#5D6ABD",
    "secondary": "#909ADB",
    "light": "#F1F5F9",
    "active": "#2F43B4",
    "text": "#2D3748",
    "text_light": "#64748B",
    "background": "#F8FAFC",
    "error_bg": "#FFEEEE",
    "error_text": "#D32F2F",
    "error_border": "#FFCDD2",
    "success_bg": "#E8F5E9",
    "success_text": "#388E3C",
    "success_border": "#C8E6C9",
    "sidebar": "#1E293B",
    "sidebar_hover": "#334155",
    "sidebar_active": "#0F172A"
}

# ---- Chatbot (main.py is the only entry point; this is the only real chatbot) ----
CHATBOT_API_URL = "http://localhost:8000"
CHATBOT_USER_ID = "cms_user"
CHATBOT_ROUTE = "/chat"   # POST { "user_id", "message" } -> { "response" }

# Import our module files
from cctv_module import CCTVConfigPage
from layout_module import LayoutMapPage
from vector_maps_module import VectorMapsPage
from fire_module import FireDetectionPage
from evacuation_module import EvacuationRoutesPage

# Assuming you have these icon files in the same directory or specify full paths
ICON_PATHS = {
    "Layout Map": "layout_icon.png",
    "Edit Layout": "edit_icon.png",
    "Configure CCTV": "cctv_icon.png",
    "Heat Maps": "heatmap_icon.png",
    "Vector Maps": "vector_icon.png",
    "Crowd Flow": "crowd_icon.png",
    "People Count": "people_icon.png",
    "Stampede": "stampede_icon.png",
    "Fall Alerts": "fall_icon.png",
    "Aggression Monitor": "aggression_icon.png",
    "Smoke": "smoke_icon.png",
    "Fire": "fire_icon.png",
    "Evacuation Routes": "evacuation_icon.png",
    "Crisis Management": "crisis_icon.png",
    "Admin Settings": "admin_icon.png"
}

class GradientFrame(QFrame):
    """Frame with gradient background"""
    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#1E293B"))
        gradient.setColorAt(1, QColor("#0F172A"))
        painter.fillRect(self.rect(), gradient)

class AlertItem(QFrame):
    """Custom widget for displaying alert items"""
    def __init__(self, alert_text, alert_type="info"):
        super().__init__()
        self.setup_ui(alert_text, alert_type)
        
    def setup_ui(self, alert_text, alert_type):
        self.setStyleSheet("""
            AlertItem {
                background-color: #FFFFFF;
                border-radius: 8px;
                padding: 12px;
                margin-bottom: 8px;
                border: none;
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)
        
        # Alert icon
        icon_label = QLabel()
        icon_label.setFixedSize(24, 24)
        if alert_type == "warning":
            icon_label.setStyleSheet("""
                background-color: #FEF3C7;
                color: #D97706;
                font-size: 14px;
                border-radius: 12px;
                padding: 4px;
            """)
            icon_label.setText("⚠️")
        elif alert_type == "urgent":
            icon_label.setStyleSheet("""
                background-color: #FEE2E2;
                color: #DC2626;
                font-size: 14px;
                border-radius: 12px;
                padding: 4px;
            """)
            icon_label.setText("❗")
        else:
            icon_label.setStyleSheet("""
                background-color: #D1FAE5;
                color: #10B981;
                font-size: 14px;
                border-radius: 12px;
                padding: 4px;
            """)
            icon_label.setText("ℹ️")
            
        layout.addWidget(icon_label)
        
        # Alert text
        text_label = QLabel(alert_text)
        text_label.setWordWrap(True)
        text_label.setStyleSheet("""
            font-size: 13px;
            color: #334155;
            padding-right: 8px;
        """)
        layout.addWidget(text_label, 1)

class ChatBotPanel(QWidget):
    """Only chatbot in the app. Routes to CHATBOT_API_URL + CHATBOT_ROUTE."""
    response_received = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.response_received.connect(self._on_response)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        
        # Chat title
        self.chat_title_label = QLabel(t("chat_title"))
        self.chat_title_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #1E40AF;
            padding-bottom: 8px;
            border-bottom: 1px solid #E2E8F0;
        """)
        self.chat_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.chat_title_label)
        
        # Chat history
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("""
            QTextEdit {
                background-color: #FFFFFF;
                border-radius: 8px;
                padding: 12px;
                font-size: 13px;
                border: none;
            }
        """)
        layout.addWidget(self.chat_history, 1)
        
        # Input area
        input_container = QWidget()
        input_layout = QHBoxLayout(input_container)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(8)
        
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText(t("chat_placeholder"))
        self.chat_input.setStyleSheet("""
            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 8px;
                padding: 10px 12px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #93C5FD;
            }
        """)
        input_layout.addWidget(self.chat_input, 1)
        
        self.send_button = QPushButton()
        self.send_button.setIcon(QIcon.fromTheme("mail-send"))
        self.send_button.setToolTip(t("chat_send_tooltip"))
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #3B82F6;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 8px;
                min-width: 40px;
            }
            QPushButton:hover {
                background-color: #2563EB;
            }
            QPushButton:pressed {
                background-color: #1D4ED8;
            }
        """)
        self.send_button.clicked.connect(self.send_message)
        self.chat_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.send_button)
        
        layout.addWidget(input_container)
        
        # Add welcome message
        self.add_bot_message(t("chat_welcome"))
    
    def update_language(self):
        """Refresh UI strings when language changes."""
        self.chat_title_label.setText(t("chat_title"))
        self.chat_input.setPlaceholderText(t("chat_placeholder"))
        self.send_button.setToolTip(t("chat_send_tooltip"))
        # Refresh welcome message: clear and re-add
        self.chat_history.clear()
        self.add_bot_message(t("chat_welcome"))
    
    def add_bot_message(self, message):
        """Add a message from the bot to the chat history"""
        self.chat_history.append(f"""
            <div style="
                background-color: #EFF6FF;
                border-radius: 8px;
                padding: 8px 12px;
                margin: 4px 0;
                color: #1E3A8A;
            ">
                <b>Assistant:</b> {message}
            </div>
        """)
        self.chat_history.verticalScrollBar().setValue(self.chat_history.verticalScrollBar().maximum())
    
    def add_user_message(self, message):
        """Add a message from the user to the chat history"""
        self.chat_history.append(f"""
            <div style="
                background-color: #F3F4F6;
                border-radius: 8px;
                padding: 8px 12px;
                margin: 4px 0;
                color: #111827;
            ">
                <b>You:</b> {message}
            </div>
        """)
        self.chat_history.verticalScrollBar().setValue(self.chat_history.verticalScrollBar().maximum())
    
    def _on_response(self, response: str):
        """Handle response from chatbot API (runs on main thread)"""
        self.add_bot_message(response)

    def send_message(self):
        """Handle sending a message - calls Gemini chatbot API"""
        message = self.chat_input.text().strip()
        if not message:
            return
        self.add_user_message(message)
        self.chat_input.clear()

        def _call_chatbot():
            try:
                r = requests.post(
                    f"{CHATBOT_API_URL}{CHATBOT_ROUTE}",
                    json={
                        "user_id": CHATBOT_USER_ID,
                        "message": message,
                        "language": get_language(),
                    },
                    timeout=15,
                )
                r.raise_for_status()
                data = r.json()
                self.response_received.emit(data.get("response", "No response."))
            except requests.exceptions.ConnectionError:
                self.response_received.emit(
                    "Chatbot server is offline. Start it with: uvicorn chatbot_api:app --port 8000"
                )
            except Exception as e:
                self.response_received.emit(f"Error: {str(e)}")

        threading.Thread(target=_call_chatbot, daemon=True).start()

class SidebarPanel(QWidget):
    """Combined sidebar with alerts and chatbot"""
    def __init__(self):
        super().__init__()
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #E2E8F0;
            }
        """)
        
        # Alerts panel
        alerts_panel = QWidget()
        alerts_layout = QVBoxLayout(alerts_panel)
        alerts_layout.setContentsMargins(12, 12, 12, 12)
        alerts_layout.setSpacing(12)
        
        self.alerts_title_label = QLabel(t("alerts_title"))
        self.alerts_title_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #1E40AF;
            padding-bottom: 8px;
            border-bottom: 1px solid #E2E8F0;
        """)
        self.alerts_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        alerts_layout.addWidget(self.alerts_title_label)
        
        # Scroll area for alerts
        alerts_scroll = QScrollArea()
        alerts_scroll.setWidgetResizable(True)
        alerts_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                border: none;
                background: #F1F5F9;
                width: 8px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #CBD5E1;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        alerts_container = QWidget()
        self.alerts_layout = QVBoxLayout(alerts_container)
        self.alerts_layout.setContentsMargins(0, 0, 0, 0)
        self.alerts_layout.setSpacing(8)
        self.alerts_layout.addStretch(1)
        
        alerts_scroll.setWidget(alerts_container)
        alerts_layout.addWidget(alerts_scroll, 1)
        
        # Add sample alerts
        threading.Thread(target=self._fetch_add_alert)
         
        # Chatbot panel (only real chatbot — routed via CHATBOT_* in main.py)
        self.chatbot_panel = ChatBotPanel()
        
        # Add panels to splitter
        splitter.addWidget(alerts_panel)
        splitter.addWidget(self.chatbot_panel)
        
        # Set initial sizes (alerts 60%, chatbot 40%)
        splitter.setSizes([300, 200])
        
        layout.addWidget(splitter)
    
    def update_language(self):
        """Refresh UI strings when language changes."""
        self.alerts_title_label.setText(t("alerts_title"))
        self.chatbot_panel.update_language()
    
    def _fetch_add_alert(self):
        import requests

        latest_urgent = datetime.datetime.strptime
        latest_warning = None
        latest_information = None

        self.add_alert("System initialized successfully", "info")
        self.add_alert("Fire detected in Conference Room", "urgent")
        self.add_alert("CCTV camera in Lobby is offline", "warning")

        while True:
            latest = {
                "urgent": (lambda res: res if res['exists'] else None)(requests.get("http://localhost:8781/alerts/urgent").json()),
                "warning": (lambda res: res if res['exists'] else None)(requests.get("http://localhost:8781/alerts/warning").json()),
                "information": (lambda res: res if res['exists'] else None)(requests.get("http://localhost:8781/alerts/information").json())
            }

            if latest["urgent"] and (datetime.datetime.strptime(latest["urgent"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds() > latest_urgent:
                latest_urgent = (datetime.datetime.strptime(latest["urgent"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds()
                self.add_alert("Text", latest["urgent"]["message"])

            if latest["warning"] and (datetime.datetime.strptime(latest["urgent"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds() > latest_warning:
                latest_warning = (datetime.datetime.strptime(latest["warning"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds()
                self.add_alert("Text", latest["warning"]["message"])
            
            if latest["information"] and (datetime.datetime.strptime(latest["urgent"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds() > latest_information:
                latest_information = (datetime.datetime.strptime(latest["information"]["timestamp"], "%Y-%m-%d_%H-%M-%S")- datetime.datetime(1970, 1, 1)).total_seconds()
                self.add_alert("Text", latest["information"]["message"])
    
    def add_alert(self, text, alert_type="info"):
        """Add a new alert to the panel"""
        if alert_type == "urgent":
            requests.post("http://localhost:8781/set-urgent", json={'message': text})
        elif alert_type == "warning":
            requests.post("http://localhost:8781/set-warning")
        elif alert_type == "information":
            requests.post("http://localhost:8781/set-information")
        
        alert = AlertItem(text, alert_type)
        self.alerts_layout.insertWidget(0, alert)

class MainWindow(QMainWindow):
    """Main application window for Thinkode's Crowd Management System"""
    # Define signals for communicating between pages
    layout_data_changed = pyqtSignal(list)  # Signal to notify when layout data changes

    def __init__(self):
        super().__init__()
        
        self.setWindowTitle(t("window_title"))
        self.setGeometry(100, 100, 1400, 800)  # Wider window to accommodate sidebar
        
        # Room data that would come from layout page
        self.room_data = []
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Create navigation menu (left sidebar)
        self.setup_navigation_menu()
        main_layout.addWidget(self.navigation_menu)
        
        # Create middle content area
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        # Create header
        header = QFrame()
        header.setFixedHeight(60)
        header.setStyleSheet("""
            background-color: #FFFFFF;
            border-bottom: 1px solid #E2E8F0;
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 20, 0)
        
        self.header_title_label = QLabel(t("header_dashboard"))
        self.header_title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #1E293B;")
        header_layout.addWidget(self.header_title_label)
        
        header_layout.addStretch(1)
        
        # Language switcher button
        self.lang_btn = QPushButton(t("language_btn") + " ▼")
        self.lang_btn.setStyleSheet("""
            QPushButton {
                background-color: #F1F5F9;
                color: #334155;
                border: 1px solid #E2E8F0;
                border-radius: 8px;
                padding: 8px 14px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #E2E8F0;
            }
        """)
        lang_menu = QMenu(self)
        for code, name in LANGUAGES.items():
            action = QAction(name, self)
            action.setData(code)
            action.triggered.connect(lambda checked, c=code: self._on_language_selected(c))
            lang_menu.addAction(action)
        self.lang_btn.setMenu(lang_menu)
        header_layout.addWidget(self.lang_btn)
        
        content_layout.addWidget(header)
        
        # Create stacked widget for all pages
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setStyleSheet("""
            QStackedWidget {
                background-color: #F8FAFC;
            }
        """)
        
        # Add welcome page
        self.welcome_page = self.create_welcome_page()
        self.stacked_widget.addWidget(self.welcome_page)
        
        # Create and add layout map page
        self.layout_page = LayoutMapPage()
        self.stacked_widget.addWidget(self.layout_page)
        
        # Create and add CCTV config page
        self.cctv_page = CCTVConfigPage()
        self.stacked_widget.addWidget(self.cctv_page)

        self.fire_page = FireDetectionPage("fire", self.cctv_page, "fire.mp4", "🔥")
        self.stacked_widget.addWidget(self.fire_page)

        self.smoke_page = FireDetectionPage("smoke", self.cctv_page, "smoke.mp4", "💨")
        self.stacked_widget.addWidget(self.smoke_page)

        self.stampeed_page = FireDetectionPage("stampeed", self.cctv_page, "stampeed.mp4", "🏃‍♂️🏃")
        self.stacked_widget.addWidget(self.stampeed_page)

        self.fall_page = FireDetectionPage("fall", self.cctv_page, "fall.mp4", "🤸🏻‍♂️")
        self.stacked_widget.addWidget(self.fall_page)
        
        self.aggression_page = FireDetectionPage("aggression", self.cctv_page, "aggression.mp4", "😡")
        self.stacked_widget.addWidget(self.aggression_page)

        self.vector_maps_page = VectorMapsPage(self.cctv_page, "snassi.mp4", "crowd_flow.mp4", "vector map")
        self.stacked_widget.addWidget(self.vector_maps_page)

        self.gradoent_maps_page = VectorMapsPage(self.cctv_page, "snassi.mp4", "gradient_map.mp4", "gradient map")
        self.stacked_widget.addWidget(self.gradoent_maps_page)

        self.people_count = VectorMapsPage(self.cctv_page, "snassi.mp4", "count.mp4", "people count")
        self.stacked_widget.addWidget(self.people_count)

        self.crowd_flow = VectorMapsPage(self.cctv_page, "snassi.mp4", "crowd_flow.mp4", "crowd flow map")
        self.stacked_widget.addWidget(self.crowd_flow)

        self.evacuation_page = EvacuationRoutesPage(self.layout_page)
        self.stacked_widget.addWidget(self.evacuation_page)     
        
        # Add placeholder pages for other menu items
        self.placeholder_page = self.create_placeholder_page()
        self.stacked_widget.addWidget(self.placeholder_page)
        
        content_layout.addWidget(self.stacked_widget, 1)
        
        # Add content widget to main layout
        main_layout.addWidget(content_widget, 1)
        
        # Create right sidebar with alerts and chatbot
        self.sidebar_panel = SidebarPanel()
        self.sidebar_panel.setFixedWidth(320)
        main_layout.addWidget(self.sidebar_panel)
        
        # Connect signals between pages
        self.layout_page.rooms_updated.connect(self.on_room_data_updated)
        self.navigation_menu.currentItemChanged.connect(self.on_menu_item_changed)
        
        # Start with the welcome page
        self.navigation_menu.setCurrentRow(0)
        
        on_language_changed(self.refresh_ui)
    
    def _on_language_selected(self, lang_code):
        set_language(lang_code)
        self.lang_btn.setText(t("language_btn") + " ▼")
    
    def refresh_ui(self):
        """Update all UI strings when language changes."""
        self.setWindowTitle(t("window_title"))
        self.header_title_label.setText(t("header_dashboard"))
        self.lang_btn.setText(t("language_btn") + " ▼")
        # Refresh menu item texts by row
        row = 0
        for item in self.menu_structure:
            if item["type"] == "heading":
                self.navigation_menu.item(row).setText(t(item["key"]))
            else:
                self.navigation_menu.item(row).setText(t(item["key"]))
            row += 1
        # Welcome page
        self.welcome_label.setText(t("welcome_title"))
        self.welcome_desc_label.setText("<p style='text-align: center; color: #64748B;'>" + t("welcome_desc").replace("\n", "<br>") + "</p>")
        # Placeholder page
        self.placeholder_label.setText(t("placeholder_title"))
        self.placeholder_desc_label.setText("<p style='text-align: center; color: #64748B;'>" + t("placeholder_desc").replace("\n", "<br>") + "</p>")
        # Sidebar (alerts + chatbot)
        self.sidebar_panel.update_language()
    
    def setup_navigation_menu(self):
        """Create and configure the navigation menu (left sidebar)"""
        self.navigation_menu = QListWidget()
        self.navigation_menu.setFixedWidth(220)
        self.navigation_menu.setStyleSheet("""
            QListWidget {
                background-color: #1E293B;
                border: none;
                font-size: 14px;
                color: #E2E8F0;
                padding: 8px 0;
            }
            QListWidget::item {
                height: 44px;
                padding-left: 16px;
                border-left: 4px solid transparent;
            }
            QListWidget::item:hover {
                background-color: #334155;
            }
            QListWidget::item:selected {
                background-color: #0F172A;
                color: #FFFFFF;
                border-left: 4px solid #3B82F6;
                font-weight: bold;
            }
            .heading {
                background-color: #0F172A;
                color: #94A3B8;
                font-weight: bold;
                padding-left: 16px;
                font-size: 12px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
        """)
        
        # Create menu structure (key used for navigation and translation)
        self.menu_structure = [
            {"type": "heading", "key": "menu_layout_manager"},
            {"type": "item", "key": "menu_layout_map", "icon": ICON_PATHS["Layout Map"]},
            {"type": "item", "key": "menu_edit_layout", "icon": ICON_PATHS["Edit Layout"]},
            {"type": "item", "key": "menu_configure_cctv", "icon": ICON_PATHS["Configure CCTV"]},
            {"type": "heading", "key": "menu_analysis"},
            {"type": "item", "key": "menu_heat_maps", "icon": ICON_PATHS["Heat Maps"]},
            {"type": "item", "key": "menu_vector_maps", "icon": ICON_PATHS["Vector Maps"]},
            {"type": "item", "key": "menu_crowd_flow", "icon": ICON_PATHS["Crowd Flow"]},
            {"type": "item", "key": "menu_people_count", "icon": ICON_PATHS["People Count"]},
            {"type": "item", "key": "menu_stampede", "icon": ICON_PATHS["Stampede"]},
            {"type": "item", "key": "menu_fall_alerts", "icon": ICON_PATHS["Fall Alerts"]},
            {"type": "item", "key": "menu_aggression_monitor", "icon": ICON_PATHS["Aggression Monitor"]},
            {"type": "item", "key": "menu_smoke", "icon": ICON_PATHS["Smoke"]},
            {"type": "item", "key": "menu_fire", "icon": ICON_PATHS["Fire"]},
            {"type": "heading", "key": "menu_emergency_admin"},
            {"type": "item", "key": "menu_evacuation_routes", "icon": ICON_PATHS["Evacuation Routes"]},
            {"type": "item", "key": "menu_crisis_management", "icon": ICON_PATHS["Crisis Management"]},
            {"type": "item", "key": "menu_admin_settings", "icon": ICON_PATHS["Admin Settings"]}
        ]
        
        for item in self.menu_structure:
            if item["type"] == "heading":
                heading = QListWidgetItem(t(item["key"]))
                heading.setFlags(Qt.ItemFlag.NoItemFlags)
                heading.setSizeHint(QSize(0, 40))
                heading.setData(Qt.ItemDataRole.UserRole, "heading")
                self.navigation_menu.addItem(heading)
            else:
                icon = QIcon()
                if os.path.exists(item["icon"]):
                    icon = QIcon(item["icon"])
                else:
                    icon = QIcon.fromTheme("applications-other", QIcon(":default-icon"))
                list_item = QListWidgetItem(icon, t(item["key"]))
                list_item.setSizeHint(QSize(0, 44))
                list_item.setData(Qt.ItemDataRole.UserRole, item["key"])
                self.navigation_menu.addItem(list_item)
    
    def create_welcome_page(self):
        """Create the welcome/default page"""
        welcome_page = QWidget()
        welcome_page.setStyleSheet("background-color: #F8FAFC;")
        welcome_layout = QVBoxLayout(welcome_page)
        welcome_layout.setContentsMargins(40, 40, 40, 40)
        welcome_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Welcome card
        welcome_card = QFrame()
        welcome_card.setStyleSheet("""
            background-color: white;
            border-radius: 12px;
            padding: 40px;
        """)
        card_layout = QVBoxLayout(welcome_card)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.setSpacing(20)
        
        self.welcome_label = QLabel(t("welcome_title"))
        self.welcome_label.setStyleSheet("""
            font-size: 24px;
            color: #1E293B;
            font-weight: bold;
        """)
        self.welcome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.welcome_desc_label = QLabel("<p style='text-align: center; color: #64748B;'>" + t("welcome_desc").replace("\n", "<br>") + "</p>")
        self.welcome_desc_label.setWordWrap(True)
        
        card_layout.addWidget(self.welcome_label)
        card_layout.addWidget(self.welcome_desc_label)
        
        welcome_layout.addWidget(welcome_card)
        
        return welcome_page
    
    def create_placeholder_page(self):
        """Create a placeholder page for menu items that aren't implemented yet"""
        placeholder = QWidget()
        placeholder.setStyleSheet("background-color: #F8FAFC;")
        placeholder_layout = QVBoxLayout(placeholder)
        placeholder_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        placeholder_card = QFrame()
        placeholder_card.setStyleSheet("""
            background-color: white;
            border-radius: 12px;
            padding: 40px;
        """)
        card_layout = QVBoxLayout(placeholder_card)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.setSpacing(20)
        
        self.placeholder_label = QLabel(t("placeholder_title"))
        self.placeholder_label.setStyleSheet("""
            font-size: 20px;
            color: #1E293B;
            font-weight: bold;
        """)
        self.placeholder_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.placeholder_desc_label = QLabel("<p style='text-align: center; color: #64748B;'>" + t("placeholder_desc").replace("\n", "<br>") + "</p>")
        self.placeholder_desc_label.setWordWrap(True)
        
        card_layout.addWidget(self.placeholder_label)
        card_layout.addWidget(self.placeholder_desc_label)
        
        placeholder_layout.addWidget(placeholder_card)
        
        return placeholder
    
    def on_menu_item_changed(self, current, previous):
        """Handle navigation between different pages (by menu key)."""
        if not current or current.data(Qt.ItemDataRole.UserRole) == "heading":
            return
        key = current.data(Qt.ItemDataRole.UserRole)
        if key == "menu_layout_map":
            self.stacked_widget.setCurrentWidget(self.layout_page)
        elif key == "menu_configure_cctv":
            self.stacked_widget.setCurrentWidget(self.cctv_page)
        elif key == "menu_vector_maps":
            self.stacked_widget.setCurrentWidget(self.vector_maps_page)
            self.vector_maps_page.update_rooms(self.room_data)
        elif key == "menu_fire":
            self.stacked_widget.setCurrentWidget(self.fire_page)
            self.fire_page.update_rooms(self.room_data)
        elif key == "menu_stampede":
            self.stacked_widget.setCurrentWidget(self.stampeed_page)
            self.stampeed_page.update_rooms(self.room_data)
        elif key == "menu_fall_alerts":
            self.stacked_widget.setCurrentWidget(self.fall_page)
            self.fall_page.update_rooms(self.room_data)
        elif key == "menu_aggression_monitor":
            self.stacked_widget.setCurrentWidget(self.aggression_page)
            self.aggression_page.update_rooms(self.room_data)
        elif key == "menu_smoke":
            self.stacked_widget.setCurrentWidget(self.smoke_page)
            self.smoke_page.update_rooms(self.room_data)
        elif key == "menu_heat_maps":
            self.stacked_widget.setCurrentWidget(self.gradoent_maps_page)
            self.gradoent_maps_page.update_rooms(self.room_data)
        elif key == "menu_people_count":
            self.stacked_widget.setCurrentWidget(self.people_count)
            self.people_count.update_rooms(self.room_data)
        elif key == "menu_crowd_flow":
            self.stacked_widget.setCurrentWidget(self.crowd_flow)
            self.crowd_flow.update_rooms(self.room_data)
        elif key == "menu_evacuation_routes":
            self.stacked_widget.setCurrentWidget(self.evacuation_page)
            self.evacuation_page.update_rooms(self.room_data)
        else:
            self.stacked_widget.setCurrentWidget(self.placeholder_page)
    
    def on_room_data_updated(self, rooms):
        """Handle when room data is updated from the layout page"""
        self.room_data = rooms
        # Pass room data to the CCTV config page
        self.cctv_page.update_rooms(rooms)
        # Pass room data to the Vector Maps page
        self.vector_maps_page.update_rooms(rooms)
        self.crowd_flow.update_rooms(rooms)
        self.people_count.update_rooms(rooms)
        self.gradoent_maps_page.update_rooms(rooms)
        self.fire_page.update_rooms(rooms)
        self.smoke_page.update_rooms(rooms)
        self.stampeed_page.update_rooms(rooms)
        self.aggression_page.update_rooms(rooms)
        self.fall_page.update_rooms(rooms)
        # Pass room data to evacuation page
        self.evacuation_page.update_rooms(rooms)
        # Emit signal for other pages that might need this data
        self.layout_data_changed.emit(rooms)
        
        # Add alert about room update
        self.sidebar_panel.add_alert(t("alert_room_updated", count=len(rooms)), "info")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # Set modern font
    font = QFont()
    font.setFamily("Segoe UI")
    font.setPointSize(10)
    app.setFont(font)

    palette = app.palette()
    palette.setColor(palette.ColorRole.Window, QColor(COLORS["background"]))
    palette.setColor(palette.ColorRole.WindowText, QColor(COLORS["text"]))
    palette.setColor(palette.ColorRole.Base, QColor("#FFFFFF"))
    palette.setColor(palette.ColorRole.AlternateBase, QColor(COLORS["light"]))
    palette.setColor(palette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
    palette.setColor(palette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    palette.setColor(palette.ColorRole.Text, QColor(COLORS["text"]))
    palette.setColor(palette.ColorRole.Button, QColor(COLORS["primary"]))
    palette.setColor(palette.ColorRole.ButtonText, Qt.GlobalColor.white)
    palette.setColor(palette.ColorRole.BrightText, Qt.GlobalColor.red)
    palette.setColor(palette.ColorRole.Highlight, QColor(COLORS["active"]))
    palette.setColor(palette.ColorRole.HighlightedText, Qt.GlobalColor.white)
    app.setPalette(palette)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())