# Contributing to Clevo Light

Hardware reports, translations, documentation, tests, and code improvements are welcome. [Good first issues](https://github.com/ChuTTy32/clevo-light/labels/good%20first%20issue) are scoped to changes you can work on without a supported laptop. For changes to driver behavior or package installation, open or link an issue so reviewers can agree on the hardware and test scope.

## Run the application and tests

On Ubuntu 26.04, install the GUI dependencies and launch the app from a checkout.

```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
/usr/bin/python3 -m clevo_light
/usr/bin/python3 -m unittest discover -s tests -v
```

You can preview effects without a supported backlight driver. To keep test settings and the GTK app instance separate from your regular desktop session:

```bash
test_config="$(mktemp -d)"
dbus-run-session -- env XDG_CONFIG_HOME="$test_config" /usr/bin/python3 -m clevo_light
```

Use the preview to inspect changes without applying them to the physical keyboard.

## Find your way around

```text
clevo_light/
  __main__.py       App, restore, and animation entry points
  ui/               GTK window, styles, and keyboard preview
  effects.py        Effect definitions and frame calculations
  profiles.py       Profile validation and local preset storage
  engine.py         LED discovery, sysfs writes, and animation service
  i18n.py           Translation lookup
  translations.json
packaging/
  build-deb         Debian package builder
  debian/           Launcher, package hooks, systemd and desktop integration
driver/             Bundled TUXEDO driver sources and DKMS configuration
tests/              Hardware-independent regression tests
docs/               Project images
```

The root `clevo-light.py` launcher is also used by existing installations. The implementation it loads lives in `clevo_light/`.

### Debug by symptom

- **An effect looks wrong in the preview.** Start in `clevo_light/effects.py`. The pure function `frame(profile, elapsed)` returns the RGB color and brightness at a given time. Call it with a fixed timestamp to reproduce a frame without a keyboard.
- **A setting does not survive reopening.** Check `clevo_light/profiles.py`. The active profile is stored in `profile.json`, while named presets are in `presets.json`. Both are under `${XDG_CONFIG_HOME:-$HOME/.config}/clevo-light/`.
- **The preview works, but the keyboard does not change.** Check LED discovery in `clevo_light/engine.py`. These commands inspect the current device and service without changing either.

  ```bash
  ls -l /sys/class/leds/*kbd_backlight*
  systemctl --user status clevo-light-effect.service
  journalctl --user -u clevo-light-effect.service -b -n 50 --no-pager
  ```

- **Installation fails.** Start with `packaging/debian/hooks/` and `packaging/debian/bin/configure-driver`. Check the package’s installed file list with `dpkg-deb --contents path/to/clevo-light.deb` and the driver state with `dkms status`.

## Build the Debian package

On Ubuntu amd64, use `dpkg-deb` through the repository’s build script. Building the package does not install it or load the driver.

```bash
./packaging/build-deb 1.0.2 ./dist
dpkg-deb --info ./dist/clevo-light_1.0.2_amd64.deb
```

If a change touches installation or driver setup, say which paths you checked. Useful scenarios are fresh installation, reuse of an existing compatible driver, unsupported hardware, and removal. For real-device checks, include the model, kernel version, and Secure Boot state.

Keep formatting placeholders such as `{seconds}` intact when editing translations. For visual or localization changes, check both a wide and a narrow window. For driver changes, keep the match and permission scope limited to the intended keyboard backlight.

## Submit a pull request

Link the related issue when there is one. Explain the problem, what you changed, and how you verified it. Include a screenshot for a visual change and the hardware or test environment for an installation or driver change. A short reproduction and a targeted test make a bug fix easier to review.

## Licensing your contribution

Contributions to the application, documentation, translations, tests, and packaging are accepted under the project’s [MIT License](LICENSE). Changes to the bundled driver follow the [driver’s own license](driver/LICENSE). Preserve existing attribution and submit only material you have the right to contribute.
