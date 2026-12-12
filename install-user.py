#!/usr/bin/python3
import os
import shutil
import subprocess
from pathlib import Path

from clevo_light.i18n import LANGUAGES, translate

home = Path.home()
data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
config = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
app_dir = data / "clevo-light"
menu = data / "applications/io.github.local.ClevoLight.desktop"
autostart = config / "autostart/io.github.local.ClevoLight.desktop"
for directory in (app_dir, menu.parent, autostart.parent):
    directory.mkdir(parents=True, exist_ok=True)
target = app_dir / "clevo-light.py"
source = Path(__file__).parent
icon_dir = data / "icons/hicolor/128x128/apps"
icon_dir.mkdir(parents=True, exist_ok=True)
shutil.copyfile(
    source / "packaging/debian/desktop/icons" / f"{menu.stem}.png",
    icon_dir / f"{menu.stem}.png",
)
shutil.copytree(
    source / "clevo_light",
    app_dir / "clevo_light",
    dirs_exist_ok=True,
    ignore=shutil.ignore_patterns("__pycache__"),
)
shutil.copyfile(source / "clevo-light.py", target)
escape = str(target)
for char in '\\"$`':
    escape = escape.replace(char, "\\" + char) if char != "\\" else escape.replace(char, "\\\\")
escape = escape.replace("%", "%%").replace("\\", "\\\\")
exec_line = f'/usr/bin/python3 "{escape}"'
comments = "".join(
    f"Comment[{code}]={translate(code, 'Панель подсветки клавиатуры')}\n" for code in LANGUAGES
)
menu.write_text(
    "[Desktop Entry]\nType=Application\nName=Clevo Light\n"
    f"Comment=Keyboard backlight controls\n{comments}Icon={menu.stem}\n"
    f"Exec={exec_line}\nTerminal=false\nCategories=Settings;HardwareSettings;\n"
)
autostart.write_text(
    "[Desktop Entry]\nType=Application\nName=Clevo Light — восстановление профиля\n"
    f"Exec={exec_line} --restore\nTerminal=false\nNoDisplay=true\n"
)
unit_dir = config / "systemd/user"
unit_dir.mkdir(parents=True, exist_ok=True)
unit_path = (
    str(target).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
)
(unit_dir / "clevo-light-effect.service").write_text(
    "[Unit]\nDescription=Clevo Light keyboard animation\nPartOf=graphical-session.target\n"
    "[Service]\nType=notify\nTimeoutStartSec=10\n"
    f'ExecStart=/usr/bin/python3 "{unit_path}" --animate\n'
    "Restart=on-failure\nRestartSec=3\n"
)
subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
print("Clevo Light добавлен в меню. Восстановление профиля при входе настроено.")
