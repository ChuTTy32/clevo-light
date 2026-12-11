# Clevo Light

Приложение для подсветки встроенной клавиатуры LYAMBDA LLT173M (Clevo WMI) на Ubuntu. В правой части верхней панели можно выбрать оформление «Графит», «Океан» или «Светлая». Тема запоминается отдельно от цвета клавиатуры. В Clevo Light можно выбрать эффект, настроить яркость и длительность цикла, собрать свою палитру и сохранить её в пресет. После входа в Ubuntu приложение восстанавливает последний применённый профиль. Для анимаций запускается пользовательская служба без окна и иконки в трее.

![Интерфейс Clevo Light с предпросмотром цветового градиента](docs/preview.png)

Доступны полный RGB-спектр, дыхание, градиент из трёх цветов, двухцветный прилив, сияние, угли, лунный свет, цветовой пульс, акварель, звёздный свет, автозатемнение, постоянный цвет и отключение подсветки. На проверенном LLT173M клавиатура управляется как одна RGB-зона, поэтому цвет меняется у всех клавиш одновременно. При применении цвет и яркость плавно переходят из текущего состояния в выбранное за 0,42 секунды.

## Как устроены эффекты

| Программа | Что умеет | Что использует Clevo Light |
| --- | --- | --- |
| [Corsair iCUE](https://www.corsair.com/us/en/explorer/gamer/keyboards/k55-core-tkl/) | Color Pulse, Color Shift, Watercolor, эффекты по зонам | «Цветовой пульс» меняет оттенок на спаде яркости. «Акварель» смягчает выбранную палитру. |
| [Razer Chroma](https://www.razer.com/chroma) | Spectrum Cycling, Breathing, Starlight, Wave, Ripple | «Спектр» и «Дыхание» работают на всей клавиатуре. «Звёздный свет» переносит мерцание Starlight на одну общую зону. Для Wave и Ripple нужны независимые зоны или клавиши. |
| [SteelSeries Prism](https://support.steelseries.com/hc/en-us/articles/15899120883853-Creating-different-illumination-configurations-in-Prism) | Слои Active, Reactive и Idle | «Автозатемнение» плавно приглушает подсветку после минуты бездействия в GNOME и возвращает яркость при активности. Предпросмотр показывает короткую демонстрацию. |
| [Logitech LIGHTSYNC](https://www.logitechg.com/en-us/software/guides/lightsync-rgb) | Синхронизация с экраном, звуком и играми | Это отдельный класс эффектов, для которого нужен источник сигнала. В текущей версии эффекты работают без доступа к звуку и экрану. |

## Установка на Ubuntu 26.04

Панели нужны Python 3, GTK 4.16 или новее, Libadwaita, PyGObject, Pycairo и пользовательская сессия systemd. Установщик драйвера проверяет модель ноутбука и наличие интерфейса Clevo WMI. Сборка проверена на Linux 7.0.0-48-generic с выключенным Secure Boot. При включённом Secure Boot DKMS-модулям нужна подпись, которой доверяет система.

```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
./install-user.py
```

Если драйвер Clevo Light ещё не установлен, выполни команды ниже из каталога репозитория.

```bash
sudo apt install dkms build-essential "linux-headers-$(uname -r)"
sudo bash ./setup-keyboard.sh
```

Затем открой **Clevo Light** в меню приложений. Чтобы убрать установленный этим проектом драйвер, запусти `sudo bash ./setup-keyboard.sh rollback`.

## Исходники

- `studio.py`, `studio.css` и `light_art.py` отвечают за интерфейс и предпросмотр.
- `light_engine.py` рассчитывает эффекты, хранит пресеты и управляет подсветкой через Linux LED sysfs.
- `install-user.py` устанавливает панель, автозапуск и пользовательскую службу.
- `driver/` содержит исходники драйвера TUXEDO Computers. Происхождение и условия лицензирования указаны в [UPSTREAM.txt](driver/UPSTREAM.txt) и [LICENSE](driver/LICENSE).

По эффектам и их настройкам ориентировался на [OpenRGB](https://openrgb.org/plugin_effects.html) и [SignalRGB](https://docs.signalrgb.com/guides/effects-customization/how-to-customize-effects/). Приложение разработано с помощью Codex и проверено на ноутбуке LYAMBDA LLT173M.
