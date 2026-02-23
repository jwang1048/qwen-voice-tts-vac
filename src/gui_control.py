#!/usr/bin/env python3
"""
gui_control.py - Simple GUI control for VoiceClone audio switching

Provides a lightweight Tkinter interface for quick switching between
microphone modes (normal, clone, mixed, off).
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
from typing import Optional

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from src.audio_switcher import AudioSwitcher, AudioInputMode
    AUDIO_SWITCHER_AVAILABLE = True
except ImportError:
    from audio_switcher import AudioSwitcher, AudioInputMode
    AUDIO_SWITCHER_AVAILABLE = True


class VoiceCloneGUI:
    """
    Simple GUI for VoiceClone audio control.

    Provides buttons to switch between microphone modes and display status.
    """

    # Discord colors for theme
    DISCORD_BLURPLE = "#5865F2"
    DISCORD_DARK = "#2C2F33"
    DISCORD_DARKER = "#23272A"
    DISCORD_LIGHT = "#99AAB5"
    DISCORD_GREEN = "#43B581"
    DISCORD_RED = "#F04747"
    DISCORD_YELLOW = "#FAA61A"

    def __init__(self, root: tk.Tk):
        """
        Initialize GUI.

        Args:
            root: Tkinter root window
        """
        self.root = root
        self.root.title("VoiceClone - Audio Control")
        self.root.geometry("500x450")
        self.root.configure(bg=self.DISCORD_DARKER)

        # Audio switcher
        self.audio_switcher: Optional[AudioSwitcher] = None
        self.current_mode = AudioInputMode.OFF

        # Apply dark theme
        self._setup_style()

        # Create GUI elements
        self._create_header()
        self._create_status_display()
        self._create_control_buttons()
        self._create_info_section()
        self._create_footer()

        # Initialize audio switcher
        self._init_audio_switcher()

        # Start status update timer
        self.update_status()

    def _setup_style(self):
        """Setup Tkinter styles for dark theme."""
        style = ttk.Style()
        style.theme_use('clam')

        # Configure styles
        style.configure('TFrame', background=self.DISCORD_DARKER)
        style.configure('TLabel', background=self.DISCORD_DARKER, foreground='white')
        style.configure('Header.TLabel', font=('Helvetica', 16, 'bold'))
        style.configure('Status.TLabel', font=('Courier', 10))

        # Button styles
        style.configure('Normal.TButton',
                       background='#43B581',
                       foreground='white',
                       font=('Helvetica', 10, 'bold'),
                       borderwidth=0)
        style.map('Normal.TButton',
                 background=[('active', '#3CA374'),
                            ('pressed', '#2E8B57')])

        style.configure('Clone.TButton',
                       background=self.DISCORD_BLURPLE,
                       foreground='white',
                       font=('Helvetica', 10, 'bold'),
                       borderwidth=0)
        style.map('Clone.TButton',
                 background=[('active', '#4752C4'),
                            ('pressed', '#3D459F')])

        style.configure('Mixed.TButton',
                       background=self.DISCORD_YELLOW,
                       foreground='white',
                       font=('Helvetica', 10, 'bold'),
                       borderwidth=0)
        style.map('Mixed.TButton',
                 background=[('active', '#E89416'),
                            ('pressed', '#D9860F')])

        style.configure('Off.TButton',
                       background=self.DISCORD_RED,
                       foreground='white',
                       font=('Helvetica', 10, 'bold'),
                       borderwidth=0)
        style.map('Off.TButton',
                 background=[('active', '#D93D3D'),
                            ('pressed', '#C03535')])

        style.configure('Info.TLabel', background=self.DISCORD_DARK, foreground=self.DISCORD_LIGHT, font=('Helvetica', 9))
        style.configure('Value.TLabel', background=self.DISCORD_DARK, foreground='white', font=('Helvetica', 9, 'bold'))

    def _create_header(self):
        """Create header section."""
        header_frame = ttk.Frame(self.root, padding="20")
        header_frame.pack(fill=tk.X)

        # Title
        title_label = ttk.Label(
            header_frame,
            text="🎙️ VoiceClone Audio Control",
            style='Header.TLabel'
        )
        title_label.pack()

        # Subtitle
        subtitle_label = ttk.Label(
            header_frame,
            text="Switch between normal microphone and cloned voice for Discord",
            style='TLabel',
            font=('Helvetica', 9)
        )
        subtitle_label.pack(pady=(5, 0))

    def _create_status_display(self):
        """Create status display section."""
        status_frame = ttk.Frame(self.root, padding="10")
        status_frame.pack(fill=tk.X, padx=20)

        # Status text
        self.status_text = tk.StringVar(value="⚠️ Not Connected")
        self.status_label = tk.Label(
            status_frame,
            textvariable=self.status_text,
            bg=self.DISCORD_DARK,
            fg='white',
            font=('Helvetica', 12, 'bold'),
            padx=20,
            pady=10,
            relief=tk.RAISED,
            borderwidth=2
        )
        self.status_label.pack(fill=tk.X)

    def _create_control_buttons(self):
        """Create control buttons section."""
        button_frame = ttk.Frame(self.root, padding="20")
        button_frame.pack(fill=tk.BOTH, expand=True)

        # Create button grid
        buttons_frame = tk.Frame(button_frame, bg=self.DISCORD_DARKER)
        buttons_frame.pack(expand=True)

        # Normal mic button
        normal_btn = tk.Button(
            buttons_frame,
            text="🎤 Normal Mic",
            command=lambda: self.switch_mode(AudioInputMode.NORMAL),
            width=20,
            height=2,
            bg='#43B581',
            fg='white',
            font=('Helvetica', 10, 'bold'),
            relief=tk.FLAT,
            cursor='hand2',
            activebackground='#3CA374'
        )
        normal_btn.grid(row=0, column=0, padx=5, pady=5)
        self._add_button_tooltip(normal_btn, "Use your physical microphone")

        # Clone voice button
        clone_btn = tk.Button(
            buttons_frame,
            text="🤖 Clone Voice",
            command=lambda: self.switch_mode(AudioInputMode.CLONE),
            width=20,
            height=2,
            bg=self.DISCORD_BLURPLE,
            fg='white',
            font=('Helvetica', 10, 'bold'),
            relief=tk.FLAT,
            cursor='hand2',
            activebackground='#4752C4'
        )
        clone_btn.grid(row=0, column=1, padx=5, pady=5)
        self._add_button_tooltip(clone_btn, "Use cloned voice (virtual mic)")

        # Mixed button
        mixed_btn = tk.Button(
            buttons_frame,
            text="🎧 Mixed Mode",
            command=lambda: self.switch_mode(AudioInputMode.MIXED),
            width=20,
            height=2,
            bg=self.DISCORD_YELLOW,
            fg='white',
            font=('Helvetica', 10, 'bold'),
            relief=tk.FLAT,
            cursor='hand2',
            activebackground='#E89416'
        )
        mixed_btn.grid(row=1, column=0, padx=5, pady=5)
        self._add_button_tooltip(mixed_btn, "Mix both inputs")

        # Off button
        off_btn = tk.Button(
            buttons_frame,
            text="⏹️ Off",
            command=lambda: self.switch_mode(AudioInputMode.OFF),
            width=20,
            height=2,
            bg=self.DISCORD_RED,
            fg='white',
            font=('Helvetica', 10, 'bold'),
            relief=tk.FLAT,
            cursor='hand2',
            activebackground='#D93D3D'
        )
        off_btn.grid(row=1, column=1, padx=5, pady=5)
        self._add_button_tooltip(off_btn, "Disable microphone input")

    def _create_info_section(self):
        """Create information display section."""
        info_frame = ttk.Frame(self.root, padding="10")
        info_frame.pack(fill=tk.X, padx=20)

        # Info container
        info_container = tk.Frame(info_frame, bg=self.DISCORD_DARK, padx=10, pady=10)
        info_container.pack(fill=tk.X)

        # Sample rate
        ttk.Label(
            info_container,
            text="Sample Rate:",
            style='Info.TLabel'
        ).grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)

        self.sample_rate_label = tk.Label(
            info_container,
            text="48000 Hz",
            bg=self.DISCORD_DARK,
            fg='white',
            font=('Helvetica', 9, 'bold')
        )
        self.sample_rate_label.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        # Channels
        ttk.Label(
            info_container,
            text="Channels:",
            style='Info.TLabel'
        ).grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)

        self.channels_label = tk.Label(
            info_container,
            text="Mono",
            bg=self.DISCORD_DARK,
            fg='white',
            font=('Helvetica', 9, 'bold')
        )
        self.channels_label.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        # Virtual mic status
        ttk.Label(
            info_container,
            text="Virtual Mic:",
            style='Info.TLabel'
        ).grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)

        self.virtual_mic_label = tk.Label(
            info_container,
            text="Checking...",
            bg=self.DISCORD_DARK,
            fg='white',
            font=('Helvetica', 9, 'bold')
        )
        self.virtual_mic_label.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

    def _create_footer(self):
        """Create footer section."""
        footer_frame = ttk.Frame(self.root, padding="10")
        footer_frame.pack(fill=tk.X, padx=20)

        footer_label = ttk.Label(
            footer_frame,
            text="💡 Tip: Use :mic commands in CLI or this GUI to switch modes",
            style='TLabel',
            font=('Helvetica', 8)
        )
        footer_label.pack()

    def _add_button_tooltip(self, button: tk.Button, text: str):
        """Add simple tooltip to button."""
        def show_tooltip(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            label = tk.Label(
                tooltip,
                text=text,
                bg='black',
                fg='white',
                padx=5,
                pady=2,
                font=('Helvetica', 8)
            )
            label.pack()
            button.tooltip = tooltip

        def hide_tooltip(event):
            if hasattr(button, 'tooltip'):
                button.tooltip.destroy()
                del button.tooltip

        button.bind('<Enter>', show_tooltip)
        button.bind('<Leave>', hide_tooltip)

    def _init_audio_switcher(self):
        """Initialize audio switcher."""
        if not AUDIO_SWITCHER_AVAILABLE:
            self.status_text.set("❌ Audio Switcher Not Available")
            self.status_label.config(bg='#333333')
            messagebox.showerror(
                "Error",
                "Audio switcher module not available.\nPlease ensure audio_switcher.py is in src/."
            )
            return

        try:
            self.audio_switcher = AudioSwitcher(
                mode=AudioInputMode.OFF,
                sample_rate=48000,
                channels=1
            )

            # Update virtual mic status
            status = self.audio_switcher.get_status()
            if status.get('virtual_mic_available', False):
                self.virtual_mic_label.config(text="✓ Available", fg='#43B581')
            else:
                self.virtual_mic_label.config(text="✗ Not Available", fg='#F04747')

            self.status_text.set("✓ Ready - OFF Mode")
            self.status_label.config(bg='#43B581')

        except Exception as e:
            self.status_text.set(f"❌ Error: {str(e)}")
            self.status_label.config(bg='#333333')
            messagebox.showerror("Error", f"Failed to initialize audio switcher:\n{e}")

    def switch_mode(self, mode: AudioInputMode):
        """
        Switch to the specified audio mode.

        Args:
            mode: Target audio input mode
        """
        if not self.audio_switcher:
            messagebox.showerror("Error", "Audio switcher not initialized")
            return

        try:
            success = self.audio_switcher.set_mode(mode)

            if success:
                self.current_mode = mode

                # Update status display
                mode_text = mode.value.upper()
                status_emoji = {
                    'normal': '🎤',
                    'clone': '🤖',
                    'mixed': '🎧',
                    'off': '⏹️'
                }

                color = {
                    'normal': '#43B581',
                    'clone': '#5865F2',
                    'mixed': '#FAA61A',
                    'off': '#F04747'
                }

                self.status_text.set(f"{status_emoji.get(mode.value, '✓')} {mode_text} Mode")
                self.status_label.config(bg=color.get(mode.value, '#333333'))

                # Show success message
                if mode != AudioInputMode.OFF:
                    self.root.after(100, lambda: self._show_notification(
                        f"Switched to {mode_text} mode",
                        color.get(mode.value, '#43B581')
                    ))

        except Exception as e:
            messagebox.showerror("Error", f"Failed to switch mode:\n{e}")

    def _show_notification(self, message: str, color: str = '#43B581'):
        """Show temporary notification."""
        notification = tk.Label(
            self.root,
            text=f"✓ {message}",
            bg=color,
            fg='white',
            font=('Helvetica', 10, 'bold'),
            padx=20,
            pady=5
        )
        notification.place(relx=0.5, rely=0.05, anchor='center')
        self.root.after(2000, notification.destroy)

    def update_status(self):
        """Update status display periodically."""
        if self.audio_switcher:
            status = self.audio_switcher.get_status()

            # Update labels
            self.sample_rate_label.config(text=f"{status.get('sample_rate', 48000)} Hz")
            channels = status.get('channels', 1)
            self.channels_label.config(text="Stereo" if channels == 2 else "Mono")

            # Check if mode changed externally
            current_audio_mode = status.get('mode', 'off')
            if current_audio_mode != self.current_mode.value:
                # Mode changed externally
                try:
                    new_mode = AudioInputMode(current_audio_mode)
                    self.current_mode = new_mode

                    mode_text = current_audio_mode.upper()
                    status_emoji = {
                        'normal': '🎤',
                        'clone': '🤖',
                        'mixed': '🎧',
                        'off': '⏹️'
                    }

                    color = {
                        'normal': '#43B581',
                        'clone': '#5865F2',
                        'mixed': '#FAA61A',
                        'off': '#F04747'
                    }

                    self.status_text.set(f"{status_emoji.get(current_audio_mode, '✓')} {mode_text} Mode")
                    self.status_label.config(bg=color.get(current_audio_mode, '#333333'))
                except ValueError:
                    pass  # Invalid mode string

        # Schedule next update
        self.root.after(1000, self.update_status)


def main():
    """Main entry point."""
    root = tk.Tk()
    app = VoiceCloneGUI(root)

    # Handle window close
    def on_closing():
        if app.audio_switcher:
            app.audio_switcher.cleanup()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)

    # Start GUI
    root.mainloop()


if __name__ == "__main__":
    main()
