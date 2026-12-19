#!/usr/bin/env python3
"""
MINDWATCH AI - Desktop Activity & Multi-Screen Companion Agent
Monitors foreground application activity, enumerates open windows across
all attached screens/monitors, and detects active vs idle multitasking.
"""

import argparse
import ctypes
import json
import logging
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime
from PIL import Image, ImageDraw

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("MindWatchAgent")

API_BASE = os.environ.get("MINDWATCH_API_BASE", "http://127.0.0.1:8000")
DASHBOARD_URL = os.environ.get("MINDWATCH_DASHBOARD_URL", "http://127.0.0.1:8080#activity")

# Win32 Structures
class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_duration_seconds() -> float:
    """Returns number of seconds since last user keyboard or mouse input."""
    try:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
            millis = ctypes.windll.kernel32.GetTickCount() - lii.dwTime
            return max(0.0, millis / 1000.0)
    except Exception:
        pass
    return 0.0


def get_screens_count() -> int:
    """Returns the number of display monitors attached to the computer."""
    try:
        SM_CMONITORS = 80
        count = ctypes.windll.user32.GetSystemMetrics(SM_CMONITORS)
        return max(1, count)
    except Exception:
        return 1


def classify_category(app_name: str, window_title: str) -> str:
    """Classifies application into productivity, browsing, communication, entertainment, or other."""
    app_lower = app_name.lower()
    title_lower = window_title.lower()

    dev_apps = [
        "code.exe", "pycharm", "idea", "sublime", "devenv", "powershell",
        "cmd.exe", "windowsterminal", "git-bash", "cursor.exe", "neovim",
    ]
    if any(k in app_lower for k in dev_apps):
        return "development"

    browser_apps = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"]
    if any(k in app_lower for k in browser_apps):
        if any(w in title_lower for w in ["youtube", "netflix", "twitch", "prime video", "spotify"]):
            return "entertainment"
        if any(w in title_lower for w in ["github", "gitlab", "stackoverflow", "docs", "jira", "leetcode"]):
            return "development"
        return "browsing"

    comm_apps = ["slack.exe", "discord.exe", "teams.exe", "telegram.exe", "whatsapp.exe", "zoom.exe"]
    if any(k in app_lower for k in comm_apps):
        return "communication"

    media_apps = ["spotify.exe", "vlc.exe", "steam.exe", "netflix.exe"]
    if any(k in app_lower for k in media_apps):
        return "entertainment"

    doc_apps = ["winword.exe", "excel.exe", "powerpnt.exe", "notion.exe", "obsidian.exe"]
    if any(k in app_lower for k in doc_apps):
        return "documents"

    return "other"


def get_all_visible_windows() -> list[dict]:
    """Enumerates all active, visible top-level windows across all open screens."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    results = []

    def enum_windows_callback(hwnd, extra):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True

            rect = (ctypes.c_long * 4)()
            user32.GetWindowRect(hwnd, rect)
            width = rect[2] - rect[0]
            height = rect[3] - rect[1]
            if width < 120 or height < 120:
                return True

            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True

            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value.strip()

            ignore = ["Program Manager", "Settings", "Windows Input Experience", "Task Switching", "Default IME", "MSCTFIME UI"]
            if not title or title in ignore:
                return True

            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            app_name = "Application"
            if pid.value > 0:
                h_proc = kernel32.OpenProcess(0x1000, False, pid.value)
                if h_proc:
                    pbuf = ctypes.create_unicode_buffer(1024)
                    psize = ctypes.c_ulong(1024)
                    if kernel32.QueryFullProcessImageNameW(h_proc, 0, pbuf, ctypes.byref(psize)):
                        app_name = os.path.basename(pbuf.value)
                    kernel32.CloseHandle(h_proc)

            if app_name.lower() in ["shellexperiencehost.exe", "searchhost.exe", "startmenuexperiencehost.exe"]:
                return True

            category = classify_category(app_name, title)
            results.append({
                "app_name": app_name,
                "title": title,
                "category": category,
                "width": width,
                "height": height,
            })
        except Exception:
            pass
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    user32.EnumWindows(WNDENUMPROC(enum_windows_callback), 0)
    return results


def get_foreground_window_info() -> tuple[str, str]:
    """Returns (app_exe_name, window_title) for current active foreground window."""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ("Idle / Desktop", "Desktop")

        length = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value.strip()

        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        app_name = "Application"
        if pid.value > 0:
            h_process = kernel32.OpenProcess(0x1000, False, pid.value)
            if h_process:
                buf = ctypes.create_unicode_buffer(1024)
                size = ctypes.c_ulong(1024)
                if kernel32.QueryFullProcessImageNameW(h_process, 0, buf, ctypes.byref(size)):
                    app_name = os.path.basename(buf.value)
                kernel32.CloseHandle(h_process)

        if not title:
            title = app_name

        return (app_name, title)
    except Exception as e:
        logger.debug("Error getting foreground window: %s", e)
        return ("Unknown", "Active Window")


def post_json(endpoint: str, data: dict) -> dict:
    """Posts JSON payload to the MINDWATCH backend API."""
    url = f"{API_BASE}{endpoint}"
    payload = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "MindWatchAgent/2.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        logger.debug("Failed to POST %s: %s", endpoint, e)
        return {}


def create_tray_icon_image() -> Image.Image:
    """Generates MindWatch logo icon for the Windows system tray."""
    size = (64, 64)
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse([4, 4, 60, 60], fill=(24, 32, 54, 255), outline=(13, 148, 136, 255), width=3)
    draw.line([(14, 32), (24, 32), (30, 18), (36, 46), (42, 28), (48, 32), (52, 32)], fill=(45, 212, 191, 255), width=3)
    return image


class MindWatchAgent:
    def __init__(self, check_interval: float = 3.0, flush_interval: float = 30.0):
        self.check_interval = check_interval
        self.flush_interval = flush_interval
        self.is_running = True
        self.is_monitoring = True

        self.current_app = "None"
        self.current_window = ""
        self.current_category = "other"
        self.screens_count = 1
        self.open_windows = []

        self.active_seconds = 0
        self.idle_seconds = 0
        self.last_flush_time = time.time()
        self.tray_icon = None

    def start_worker(self):
        worker_thread = threading.Thread(target=self._monitor_loop, daemon=True, name="MindWatchWorker")
        worker_thread.start()

    def _monitor_loop(self):
        logger.info("MindWatch Multi-Screen Desktop Monitoring loop started.")
        while self.is_running:
            try:
                if self.is_monitoring:
                    idle_sec = get_idle_duration_seconds()
                    is_idle = idle_sec >= 120.0

                    self.screens_count = get_screens_count()
                    app_name, title = get_foreground_window_info()
                    category = classify_category(app_name, title)
                    self.open_windows = get_all_visible_windows()

                    if is_idle:
                        self.idle_seconds += int(self.check_interval)
                    else:
                        self.active_seconds += int(self.check_interval)

                    now = time.time()
                    app_changed = (app_name != self.current_app and self.active_seconds >= 6)
                    interval_elapsed = (now - self.last_flush_time >= self.flush_interval)

                    if app_changed or interval_elapsed:
                        self.flush_activity()

                    self.current_app = app_name
                    self.current_window = title
                    self.current_category = category

                    # Send rich multi-screen heartbeat
                    post_json("/api/activity/heartbeat", {
                        "app_name": app_name,
                        "window_title": title[:300],
                        "category": category,
                        "is_idle": is_idle,
                        "screens_count": self.screens_count,
                        "active_windows": self.open_windows[:15],
                    })

            except Exception as e:
                logger.error("Error in monitor cycle: %s", e)

            time.sleep(self.check_interval)

    def flush_activity(self, notes: str | None = None):
        """Flushes the accumulated activity duration to the backend."""
        if self.active_seconds <= 0 and self.idle_seconds <= 0 and not notes:
            return

        # If user is multitasking across screens, include context
        multitask_summary = self.current_window[:300]
        if len(self.open_windows) > 1 and not notes:
            other_apps = [w["app_name"] for w in self.open_windows if w["app_name"] != self.current_app][:3]
            if other_apps:
                multitask_summary = f"{self.current_window[:200]} (Multi-screen with: {', '.join(other_apps)})"

        payload = {
            "app_name": self.current_app,
            "window_title": multitask_summary,
            "category": self.current_category,
            "duration_seconds": self.active_seconds,
            "idle_seconds": self.idle_seconds,
            "notes": notes,
        }

        resp = post_json("/api/activity/log", payload)
        if resp.get("status") == "ok":
            if notes and resp.get("emotion"):
                logger.info("Mood logged! Emotion: %s (Sentiment: %s)", resp.get("emotion"), resp.get("sentiment_score"))
            else:
                logger.info("Logged %ds active on %s (%d screens, %d open windows)", self.active_seconds, self.current_app, self.screens_count, len(self.open_windows))

        self.active_seconds = 0
        self.idle_seconds = 0
        self.last_flush_time = time.time()

    def toggle_monitoring(self):
        self.is_monitoring = not self.is_monitoring
        state_str = "Resumed" if self.is_monitoring else "Paused"
        logger.info("Monitoring %s", state_str)
        if self.tray_icon:
            self.tray_icon.title = f"MINDWATCH Agent ({state_str})"

    def prompt_mood_checkin(self):
        """Pops up a small GUI dialog on Windows to record a quick mood thought."""
        def _prompt():
            try:
                import tkinter as tk
                from tkinter import simpledialog, messagebox
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)

                user_input = simpledialog.askstring(
                    "MINDWATCH AI - Quick Mood Check-In",
                    f"Current Activity: {self.current_app}\nScreens Active: {self.screens_count}\n\nHow are you feeling right now?\n(Enter a quick thought or note):",
                    parent=root,
                )
                if user_input and user_input.strip():
                    self.flush_activity(notes=user_input.strip())
                    messagebox.showinfo("MINDWATCH AI", "Your mood check-in has been analyzed and saved!", parent=root)
                root.destroy()
            except Exception as e:
                logger.error("Failed to open check-in dialog: %s", e)

        threading.Thread(target=_prompt, daemon=True).start()

    def run_tray(self):
        """Runs the system tray icon using pystray."""
        import pystray

        def on_open_dashboard(icon, item):
            webbrowser.open(DASHBOARD_URL)

        def on_toggle_monitor(icon, item):
            self.toggle_monitoring()

        def on_mood_checkin(icon, item):
            self.prompt_mood_checkin()

        def on_exit(icon, item):
            logger.info("Exiting MindWatch Agent...")
            self.is_running = False
            self.flush_activity()
            icon.stop()

        menu = pystray.Menu(
            pystray.MenuItem("📊 Open Activity Dashboard", on_open_dashboard, default=True),
            pystray.MenuItem("📝 Quick Mood Check-In", on_mood_checkin),
            pystray.MenuItem(lambda item: f"⏸️ {'Pause Monitoring' if self.is_monitoring else '▶️ Resume Monitoring'}", on_toggle_monitor),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ Exit MindWatch Agent", on_exit),
        )

        icon_image = create_tray_icon_image()
        self.tray_icon = pystray.Icon("MindWatchAgent", icon_image, "MINDWATCH AI Agent - Multi-Screen Active", menu)
        self.start_worker()
        logger.info("MINDWATCH Desktop Agent running in Windows System Tray (%d screen(s) detected).", self.screens_count)
        self.tray_icon.run()

    def run_cli(self):
        """Runs purely in console mode without a system tray loop."""
        self.start_worker()
        logger.info("Running in CLI mode across %d display monitor(s). Press Ctrl+C to stop.", self.screens_count)
        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Stopping CLI agent...")
            self.is_running = False
            self.flush_activity()


def main():
    parser = argparse.ArgumentParser(description="MINDWATCH Desktop Activity & Multi-Screen Agent")
    parser.add_argument("--cli", action="store_true", help="Run in CLI mode without system tray icon")
    args = parser.parse_args()

    agent = MindWatchAgent()

    if args.cli:
        agent.run_cli()
    else:
        try:
            agent.run_tray()
        except Exception as e:
            logger.warning("System tray fallback to CLI mode (%s).", e)
            agent.run_cli()


if __name__ == "__main__":
    main()
