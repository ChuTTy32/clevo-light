# Clevo Light

**Настройка RGB-подсветки встроенных клавиатур совместимых ноутбуков Clevo WMI под Ubuntu.** Приложение позволяет выбрать цвет или эффект, настроить яркость и сохранить профиль. При следующем входе в Ubuntu подсветка восстановится автоматически. У анимаций есть фоновая служба без окна и значка в трее.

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

Пакет проверяет наличие интерфейса Clevo WMI и ищет поддерживаемое устройство подсветки. Другие модели и бренды могут работать с тем же интерфейсом; пока на реальном железе проверен LLT173M. Панели нужны GTK 4.16 или новее, Libadwaita, Python 3, PyGObject, Pycairo и пользовательская сессия systemd.

## Установка

1. Скачай `clevo-light_1.0.1_amd64.deb` со [страницы релизов](https://github.com/ChuTTy32/clevo-light/releases/latest).
2. Открой файл в **Центре приложений Ubuntu** и нажми **«Установить»**. Если файл открылся в архиваторе, выбери **«Открыть с помощью» → «Центр приложений»**. Для установки потребуются права администратора.
3. Открой **Clevo Light** в меню Ubuntu. Выбери эффект и нажми **«Применить»**. Если отображается **«Разрешить доступ»**, нажми её и подтверди запрос.

В пакет входят приложение, автозапуск и исходники DKMS-драйвера. При установке DKMS собирает модули для текущего ядра; если совместимый драйвер уже работает, пакет использует его. Для сборки нужны заголовки именно запущенного ядра. При включённом Secure Boot система может запросить доверие к ключу DKMS при следующей загрузке. Доступ к устройству получает локальный пользователь, выполняющий установку в графической сессии, если у его учётной записи есть собственная группа.

Для обновления установи новый `.deb`. Удаление выполняется через Центр приложений и удаляет драйвер, если его зарегистрировал пакет. Профили, пресеты и настройки интерфейса хранятся отдельно в `${XDG_CONFIG_HOME:-~/.config}/clevo-light/`.

### Установка из исходников

```bash
sudo apt install python3-gi python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1
./install-user.py
sudo apt install dkms build-essential "linux-headers-$(uname -r)"
sudo bash ./setup-keyboard.sh
```

Для отката драйвера при ручной установке используй `sudo bash ./setup-keyboard.sh rollback`. Пакет можно пересобрать командой `./packaging/build-deb 1.0.1 ./dist`.

## Код и проверка

- `studio.py`, `studio.css` и `light_art.py` отвечают за интерфейс и предпросмотр, `light_engine.py` — за эффекты и запись в Linux LED sysfs.
- `i18n.py` и `translations.json` содержат поддержку языков.
- В `driver/` находятся исходники TUXEDO Computers и конфигурация DKMS. Сведения об исходной версии и лицензии драйвера приведены в [UPSTREAM.txt](driver/UPSTREAM.txt) и [LICENSE](driver/LICENSE).

```bash
/usr/bin/python3 -m unittest discover -s tests -v
```

Проект разработан с помощью Codex и проверен на LYAMBDA LLT173M.

## English summary

Clevo Light controls RGB keyboard backlights on compatible **Clevo WMI laptops** running **Ubuntu 26.04**. The **LYAMBDA LLT173M** is the model tested on real hardware. It supports 13 modes, adjustable brightness and cycle duration, custom presets, three themes, and seven interface languages including English. The tested laptop has one RGB zone, so all its keys change color together. The applied profile is restored at sign-in.

[Download the .deb](https://github.com/ChuTTy32/clevo-light/releases/latest) and open it with Ubuntu App Center. The package includes the application and DKMS driver. After installation, open **Clevo Light** from the app menu.
