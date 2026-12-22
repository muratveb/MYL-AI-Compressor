import math
import os
import shutil
import struct
import subprocess
import sys
import wave


def system_dark():
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            result = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                                    capture_output=True, text=True, timeout=1)
            return result.stdout.strip().lower() == "dark"
        if "dark" in os.environ.get("GTK_THEME", "").lower():
            return True
        if shutil.which("gsettings"):
            for setting in ("color-scheme", "gtk-theme"):
                result = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", setting],
                                        capture_output=True, text=True, timeout=.5)
                if "dark" in result.stdout.lower():
                    return True
                if "prefer-light" in result.stdout.lower():
                    return False
    except (OSError, subprocess.TimeoutExpired):
        pass
    return False


def open_path(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        command = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.Popen([command, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def completion_sound(path):
    rate = 22_050
    samples = bytearray()
    for frequency, duration in ((659.25, .27), (0, .08), (523.25, .40)):
        for index in range(round(rate * duration)):
            elapsed = index / rate
            envelope = min(1, elapsed * 115) * math.exp(-elapsed * 8)
            angle = elapsed * frequency * 2 * math.pi
            signal = 7800 * envelope * (math.sin(angle) + .17 * math.sin(angle * 2))
            samples.extend(struct.pack("<h", int(signal)))
    try:
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            wav.writeframes(samples)
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME)
            return True
        players = ("afplay",) if sys.platform == "darwin" else ("pw-play", "paplay", "aplay")
        for player in players:
            if shutil.which(player):
                result = subprocess.run([player, str(path)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=3)
                if result.returncode == 0:
                    return True
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        pass
    return False
