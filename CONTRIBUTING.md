# Contributing to Clevo Light

Hardware reports, translations, documentation, tests, and code improvements are welcome. [Good first issues](https://github.com/ChuTTy32/clevo-light/labels/good%20first%20issue) are scoped to changes you can work on without a supported laptop. For changes to driver behavior or package installation, open or link an issue so reviewers can agree on the hardware and test scope.

## Run the application and tests

On Ubuntu 26.04, install the GUI dependencies and launch the app from a checkout.

```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
/usr/bin/python3 clevo-light.py
/usr/bin/python3 -m unittest discover -s tests -v
```

You can preview effects without a supported backlight driver. To keep test settings separate from your desktop profile, launch using a temporary configuration directory.

```bash
test_config="$(mktemp -d)"
XDG_CONFIG_HOME="$test_config" /usr/bin/python3 clevo-light.py
```

## Build the Debian package

On Ubuntu amd64, use `dpkg-deb` through the repository’s build script. Building the package does not install it or load the driver.

```bash
./packaging/build-deb 1.0.1 ./dist
dpkg-deb --info ./dist/clevo-light_1.0.1_amd64.deb
```

If a change touches installation or driver setup, say which paths you checked. Useful scenarios are fresh installation, reuse of an existing compatible driver, unsupported hardware, and removal. For real-device checks, include the model, kernel version, and Secure Boot state.

## Where to make changes

| Area | Files |
| --- | --- |
| Interface and preview | `studio.py`, `studio.css`, `light_art.py` |
| Effects, profiles, and LED sysfs | `light_engine.py` |
| Localization | `i18n.py`, `translations.json`, `tests/test_i18n.py` |
| Installation and kernel modules | `packaging/`, `setup-keyboard.sh`, `driver/` |

Keep formatting placeholders such as `{seconds}` intact when editing translations. For visual or localization changes, check both a wide and a narrow window. For driver changes, keep the match and permission scope limited to the intended keyboard backlight.

## Submit a pull request

Link the related issue when there is one. Explain the problem, what you changed, and how you verified it. Include a screenshot for a visual change and the hardware or test environment for an installation or driver change. A short reproduction and a targeted test make a bug fix easier to review.

## Licensing your contribution

Contributions to the application, documentation, translations, tests, and packaging are accepted under the project’s [MIT License](LICENSE). Changes to the bundled driver follow the [driver’s own license](driver/LICENSE). Preserve existing attribution and submit only material you have the right to contribute.
