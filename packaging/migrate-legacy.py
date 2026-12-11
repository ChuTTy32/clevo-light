"""Remove launcher overrides only when they were written by the standalone installer."""

import os
import subprocess
from pathlib import Path

home = Path.home()
data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
config = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
old = data / "clevo-light/clevo-light.py"
app_id = "io.github.local.ClevoLight"
# runuser invokes this script as the desktop user. Never access a user's files as root.
if os.geteuid() == 0:
    raise SystemExit(1)

entries = {
    data / f"applications/{app_id}.desktop": f'Exec=/usr/bin/python3 "{old}"',
    config / f"autostart/{app_id}.desktop": f'Exec=/usr/bin/python3 "{old}" --restore',
    config
    / "systemd/user/clevo-light-effect.service": f'ExecStart=/usr/bin/python3 "{old}" --animate',
}
removed_unit = False
for path, marker in entries.items():
    if not path.is_file() or path.is_symlink():
        continue
    content = path.read_text().splitlines()
    if marker in content and (
        "Name=Clevo Light" in content
        or "Name=Clevo Light — восстановление профиля" in content
        or "Description=Clevo Light keyboard animation" in content
    ):
        path.unlink()
        removed_unit |= path.suffix == ".service"

bus = Path(f"/run/user/{os.getuid()}/bus")
if removed_unit and bus.is_socket():
    subprocess.run(
        ["systemctl", "--user", "daemon-reload"],
        env={**os.environ, "DBUS_SESSION_BUS_ADDRESS": f"unix:path={bus}"},
        check=False,
    )
