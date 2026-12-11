# Clevo Light

**Настройка RGB-подсветки встроенной клавиатуры LYAMBDA LLT173M под Ubuntu.** Приложение позволяет выбрать цвет или эффект, настроить яркость и сохранить профиль. При следующем входе в Ubuntu подсветка восстановится автоматически. У анимаций есть фоновая служба без окна и значка в трее.

[Скачать релиз](https://github.com/ChuTTy32/clevo-light/releases/latest) · [Установка](#установка) · [English summary](#english-summary)

![Clevo Light в теме «Графит» с предпросмотром эффекта «Акварель»](docs/preview.png)

## Возможности

- **13 режимов**, включая спектр RGB, дыхание, градиент, прилив, сияние, угли, лунный свет, цветовой пульс, акварель, звёздный свет, автозатемнение, постоянный цвет и отключение подсветки.
- **Предпросмотр и свои пресеты.** Настраиваются яркость, цвета и длительность цикла. Кнопка **«Применить»** включает эффект и сохраняет его для следующего входа.
- **Плавное затухание.** В RGB-анимациях яркость меняется через цветовые каналы; глобальная яркость контроллера остаётся стабильной.
- **Автозатемнение в GNOME.** Через минуту бездействия свет приглушается и восстанавливается при возвращении к работе.
- **Три темы и семь языков.** «Графит», «Океан» и «Светлая». Русский, английский, испанский, французский, немецкий, португальский и упрощённый китайский. Боковую панель можно свернуть до иконок.

## Совместимость

| | Проверенная конфигурация |
| --- | --- |
| Ноутбук | LYAMBDA LLT173M с интерфейсом Clevo WMI |
| Система | Ubuntu 26.04, GNOME, ядро Linux 7.0.0-48-generic |
| Подсветка | Одна RGB-зона. Все клавиши меняют цвет одновременно. Волны по отдельным клавишам требуют другой аппаратной конфигурации. |
| Драйвер | DKMS-модули на базе исходников TUXEDO Computers. Сборка и загрузка проверены с выключенным Secure Boot. При включённом Secure Boot системе нужна доверенная подпись модулей. |

Установщик драйвера проверяет модель ноутбука и наличие Clevo WMI. Другие модели в рамках этого релиза не проверялись. Панели нужны GTK 4.16 или новее, Libadwaita, Python 3, PyGObject, Pycairo и пользовательская сессия systemd.

## Установка

1. Скачай архив `clevo-light-v1.0.0.tar.gz` со [страницы релизов](https://github.com/ChuTTy32/clevo-light/releases/latest), распакуй и открой терминал в распакованной папке.
2. Установи зависимости и приложение обычным пользователем.

   ```bash
   sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
   ./install-user.py
   ```

3. Если драйвер Clevo Light ещё не установлен, запусти его установку из той же папки.

   ```bash
   sudo apt install dkms build-essential "linux-headers-$(uname -r)"
   sudo bash ./setup-keyboard.sh
   ```

4. Открой **Clevo Light** в меню Ubuntu. Выбери эффект и нажми **«Применить»**.

Для обновления приложения распакуй новый релиз и снова запусти `./install-user.py`. Профили, пресеты и настройки интерфейса хранятся отдельно в `${XDG_CONFIG_HOME:-~/.config}/clevo-light/`. Чтобы убрать драйвер, установленный скриптом Clevo Light, выполни `sudo bash ./setup-keyboard.sh rollback`.

## Код и проверка

- `studio.py`, `studio.css` и `light_art.py` отвечают за интерфейс и предпросмотр, `light_engine.py` — за эффекты и запись в Linux LED sysfs.
- `i18n.py` и `translations.json` содержат поддержку языков.
- В `driver/` находятся исходники TUXEDO Computers и конфигурация DKMS. Сведения об исходной версии и лицензии драйвера приведены в [UPSTREAM.txt](driver/UPSTREAM.txt) и [LICENSE](driver/LICENSE).

```bash
/usr/bin/python3 -m unittest discover -s tests -v
```

Проект разработан с помощью Codex и проверен на LYAMBDA LLT173M.

## English summary

Clevo Light brings keyboard RGB control to the **LYAMBDA LLT173M** on **Ubuntu 26.04**. It supports 13 modes, adjustable brightness and cycle duration, custom presets, three themes, and seven interface languages including English. The laptop has one RGB zone, so all keys change color together. The applied profile is restored at sign-in.

[Download the release](https://github.com/ChuTTy32/clevo-light/releases/latest). Extract the archive, run `./install-user.py` as your regular user after installing the dependencies listed above, then run `sudo bash ./setup-keyboard.sh` if the Clevo Light DKMS driver is not installed yet. Open **Clevo Light** from the app menu.
