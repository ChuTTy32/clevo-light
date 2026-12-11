# Roadmap

Clevo Light aims to make laptop keyboard lighting easy to install, configure, and restore on Linux. The current hardware baseline is one single-zone Clevo WMI laptop. Priorities below are open for discussion and carry no release-date commitments.

## Next

| Priority | What will move it forward |
| --- | --- |
| Broaden verified OEM coverage | Collect model-level reports and publish a compatibility matrix with results for installation, lighting controls, sign-in restore, and suspend/resume. [#2](https://github.com/ChuTTy32/clevo-light/issues/2) |
| Catch regressions before release | Expand hardware-independent effect tests and run them alongside Debian package validation in continuous integration. [#1](https://github.com/ChuTTy32/clevo-light/issues/1) · [#3](https://github.com/ChuTTy32/clevo-light/issues/3) |
| Make hardware reports easier to submit | Add a local, read-only report containing detected capabilities and installation state, with personal identifiers excluded. [#4](https://github.com/ChuTTy32/clevo-light/issues/4) |
| Explain setup failures in the app | Provide distinct messages for missing drivers, unwritable devices, and detectable installation problems. [#6](https://github.com/ChuTTy32/clevo-light/issues/6) |
| Improve accessibility and clarify licensing | Expose the active effect to assistive technology and document the application and driver licensing separately. [#7](https://github.com/ChuTTy32/clevo-light/issues/7) · [#5](https://github.com/ChuTTy32/clevo-light/issues/5) |

## Later

- **Multi-zone hardware.** Use verified devices to validate independent zones and the controls they expose. Consider directional effects after zone ordering and support are confirmed.
- **More Linux environments.** Validate installation, profile restoration, and suspend/resume on additional kernels and desktops. Keep GNOME-specific features conditional on the desktop services they need.
- **Additional driver backends.** Consider a backend when hardware evidence shows independent control can be supported and tested. Keep device detection and permissions scoped to the keyboard backlight.

[Share a hardware report](https://github.com/ChuTTy32/clevo-light/issues/new?template=hardware.yml) · [Find a first contribution](https://github.com/ChuTTy32/clevo-light/labels/good%20first%20issue)
