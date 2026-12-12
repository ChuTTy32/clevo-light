# Clevo Light

**A Linux desktop app for the built-in keyboard backlight on compatible Clevo WMI laptops.** Choose an effect, adjust it in a live preview, and save it. Clevo Light restores the applied profile when you sign in and runs animations without a tray icon.

[Download the latest release](https://github.com/ChuTTy32/clevo-light/releases/latest) · [Installation](#installation) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md)

![Clevo Light in the Graphite theme showing the Watercolor effect](docs/preview.png)

## Features

- **13 lighting modes**, including RGB spectrum, breathing, gradient, color pulse, watercolor, starlight, static color, and off.
- **Live preview and named presets.** Adjust brightness, colors, and cycle duration where the effect supports them.
- **Smooth RGB dimming.** Animations dim through the color channels while keeping the controller’s global brightness steady.
- **Idle dimming on GNOME.** The backlight fades after a minute of inactivity and brightens when you return.
- **Three themes and seven languages.** Choose Graphite, Ocean, or Light and collapse the sidebar to icons. The interface is available in English, Russian, Spanish, French, German, Portuguese, and Simplified Chinese.

## Compatibility

| Component | Verified configuration |
| --- | --- |
| Laptop | LYAMBDA LLT173M, a Clevo WMI-based model |
| OS | Ubuntu 26.04, GNOME, amd64, Linux `7.0.0-48-generic` |
| Keyboard | Single-zone RGB. All keys share one color on this model. Per-key waves require separately addressable LEDs. |
| Driver | TUXEDO-derived DKMS modules. Module loading was verified with Secure Boot disabled. With Secure Boot enabled, the firmware must trust the DKMS signing key. |

The installer checks for a compatible Clevo WMI interface or an existing supported backlight device. OEM names can vary even when machines share a platform. Compatibility is recorded per model and configuration. If you have another Clevo-based laptop, [share a hardware report](https://github.com/ChuTTy32/clevo-light/issues/new?template=hardware.yml).

## Installation

1. Download the `amd64.deb` asset from the [latest release](https://github.com/ChuTTy32/clevo-light/releases/latest).
2. Open it in **Ubuntu App Center**, select **Install**, and confirm the administrator prompt. If the file opens in an archive manager, use **Open With → App Center**.
3. Launch **Clevo Light**, choose an effect, and select **Apply**. If the app shows **Enable access**, approve the desktop permission prompt.

Ubuntu App Center shows its third-party package warning for downloaded DEBs. The package description identifies the developer, application license, and bundled driver.

The package includes the application, sign-in integration, and the DKMS driver sources. DKMS needs headers for the running kernel. Clevo Light reuses an existing compatible driver when available. With Secure Boot enabled, you may need to enroll the DKMS signing key at reboot.

Install a newer `.deb` to update. App Center can remove the package and the driver it registered. User profiles, presets, themes, and language settings are stored under `${XDG_CONFIG_HOME:-$HOME/.config}/clevo-light/`.

<details>
<summary>Install from source</summary>

The app requires Python 3, GTK 4.16 or later, Libadwaita, PyGObject, Pycairo, and a systemd user session. Run these commands from the extracted source directory.

```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
./install-user.py
```

If you need to install the driver separately on a supported system:

```bash
sudo apt install dkms build-essential "linux-headers-$(uname -r)"
sudo bash ./setup-keyboard.sh
```

The standalone installer’s driver can be removed with `sudo bash ./setup-keyboard.sh rollback`. To build the Debian package, see [Contributing](CONTRIBUTING.md#build-the-debian-package).

</details>

## Get involved

- [Report a bug, share a hardware result, or suggest an improvement](https://github.com/ChuTTy32/clevo-light/issues/new/choose).
- [Browse good first issues](https://github.com/ChuTTy32/clevo-light/labels/good%20first%20issue).
- [Read the contribution guide](CONTRIBUTING.md), [find the relevant code or debugging commands](CONTRIBUTING.md#find-your-way-around), or [see the roadmap](ROADMAP.md).

## License

The Clevo Light application, its original assets, tests, documentation, and packaging scripts are released under the [MIT License](LICENSE). The TUXEDO-derived kernel driver under `driver/` is distributed under its [own license and copyright notice](driver/LICENSE). See [driver provenance](driver/UPSTREAM.txt) and the [full GPL text](driver/COPYING).

Clevo Light was developed with Codex assistance and tested on a LYAMBDA LLT173M.
