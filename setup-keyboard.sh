#!/usr/bin/env bash
set -euo pipefail

fail() { printf '%s\n' "$1" >&2; exit 1; }
[[ $EUID -eq 0 && ${SUDO_UID:-} =~ ^[0-9]+$ && $SUDO_UID -gt 0 ]] ||
    fail 'Запусти этот файл через sudo из обычного терминала Ubuntu.'
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
name=clevo-light-wmi
version=1.0
source_dir=/usr/src/$name-$version
rule=/etc/udev/rules.d/99-clevo-light-keyboard.rules
[[ ! -x /usr/libexec/clevo-light/configure-driver ]] ||
    fail 'Установка и удаление драйвера управляются установленным пакетом Clevo Light.'

if [[ ${1:-} == rollback ]]; then
    if [[ ! -f $rule ]] || ! head -n1 "$rule" | grep -Fxq '# Managed by Clevo Light'; then
        fail 'Правило ручной установки Clevo Light не найдено.'
    fi
    rm -- "$rule"
    udevadm control --reload
    modprobe -r clevo_wmi tuxedo_keyboard tuxedo_compatibility_check 2>/dev/null || true
    if [[ -d /var/lib/dkms/$name/$version ]]; then dkms remove "$name/$version" --all; fi
    printf 'Драйвер Clevo Light удалён.\n'
    exit
fi
[[ $# -eq 0 ]] || fail 'Использование: setup-keyboard.sh [rollback]'
if ! command -v dkms >/dev/null || ! command -v gcc >/dev/null; then
    fail 'Для сборки нужны DKMS и GCC.'
fi
[[ -e /lib/modules/$(uname -r)/build/Makefile ]] || fail 'Отсутствуют заголовки активного ядра.'
[[ -d /sys/bus/wmi/devices/ABBC0F6B-8EA1-11D1-00A0-C90629100000 &&
   -d /sys/bus/wmi/devices/ABBC0F6D-8EA1-11D1-00A0-C90629100000 ]] ||
    fail 'Интерфейс Clevo WMI отсутствует.'

for module in clevo_wmi tuxedo_keyboard tuxedo_compatibility_check; do
    if existing=$(modinfo -n "$module" 2>/dev/null); then
        [[ -d /var/lib/dkms/$name/$version ]] || fail "Уже установлен драйвер $module: $existing"
    fi
done
if [[ ! -d $source_dir ]]; then
    mkdir -- "$source_dir"
    cp -R -- "$base/driver/." "$source_dir/"
elif ! cmp -s -- "$base/driver/dkms.conf" "$source_dir/dkms.conf"; then
    fail "Существующий каталог исходников $source_dir отличается."
fi
if [[ ! -d /var/lib/dkms/$name/$version ]]; then dkms add "$name/$version"; fi
if ! dkms install "$name/$version" -k "$(uname -r)" || ! modprobe clevo_wmi; then
    modprobe -r clevo_wmi tuxedo_keyboard tuxedo_compatibility_check 2>/dev/null || true
    dkms remove "$name/$version" --all
    fail 'Собрать или подключить драйвер не удалось. Модули удалены.'
fi

shopt -s nullglob
leds=()
for led in /sys/class/leds/{rgb,white}:kbd_backlight*; do
    if [[ $(readlink -f "$led") == /sys/devices/platform/tuxedo_keyboard*/leds/* ]]; then
        leds+=("$led")
    fi
done
if [[ ${#leds[@]} -eq 0 ]]; then
    modprobe -r clevo_wmi tuxedo_keyboard tuxedo_compatibility_check 2>/dev/null || true
    dkms remove "$name/$version" --all
    fail 'Драйвер не обнаружил подсветку на этом экземпляре. Модули удалены.'
fi

gid=$(id -g "$SUDO_UID")
[[ -z $(getent passwd | awk -F: -v uid="$SUDO_UID" -v gid="$gid" '$4 == gid && $3 != uid {print $1}') ]] ||
    fail 'Основная группа используется несколькими учётными записями.'
temporary=$(mktemp --suffix=.rules)
trap 'rm -f -- "$temporary"' EXIT
cat > "$temporary" <<EOF
# Managed by Clevo Light
ACTION!="remove", SUBSYSTEM=="leds", DEVPATH=="/devices/platform/tuxedo_keyboard*/leds/*", KERNEL=="rgb:kbd_backlight|rgb:kbd_backlight_[0-9]*|white:kbd_backlight|white:kbd_backlight_[0-9]*", RUN+="/usr/bin/chgrp $gid /sys%p/brightness", RUN+="/usr/bin/chmod g+w /sys%p/brightness"
ACTION!="remove", SUBSYSTEM=="leds", DEVPATH=="/devices/platform/tuxedo_keyboard*/leds/*", KERNEL=="rgb:kbd_backlight|rgb:kbd_backlight_[0-9]*", TEST=="multi_intensity", RUN+="/usr/bin/chgrp $gid /sys%p/multi_intensity", RUN+="/usr/bin/chmod g+w /sys%p/multi_intensity"
EOF
udevadm verify --no-summary "$temporary"
if [[ -e $rule || -L $rule ]]; then
    cmp -s -- "$temporary" "$rule" || fail "Файл $rule уже существует и отличается."
else
    install -m 0644 -- "$temporary" "$rule"
fi
udevadm control --reload
for led in "${leds[@]}"; do
    chgrp "$gid" -- "$led/brightness"
    chmod g+w -- "$led/brightness"
    if [[ -e $led/multi_intensity ]]; then
        chgrp "$gid" -- "$led/multi_intensity"
        chmod g+w -- "$led/multi_intensity"
    fi
done
printf 'Подсветка подключена: %s. Открой Clevo Light из меню приложений.\n' "${leds[*]}"
