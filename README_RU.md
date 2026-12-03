# Reseam Anddea

<p align="center"><img src="assets/reseam-anddea-banner.svg" alt="Reseam Anddea — автоматическая сборка Android APK" width="100%"></p>

<p align="center">
<a href="https://github.com/ausypher/reseam-anddea/actions"><img src="https://img.shields.io/github/actions/workflow/status/ausypher/reseam-anddea/build-anddea.yml?branch=main&label=сборка&logo=githubactions" alt="Статус сборки"></a>
<a href="https://github.com/ausypher/reseam-anddea/releases"><img src="https://img.shields.io/github/v/release/ausypher/reseam-anddea?display_name=tag&label=последний%20релиз" alt="Последний релиз"></a>
<a href="https://img.shields.io/badge/патчи-Anddea-blueviolet"><img src="https://img.shields.io/badge/патчи-Anddea-blueviolet" alt="Патчи Anddea"></a>
<a href="https://img.shields.io/badge/движок-Reseam-3978c6"><img src="https://img.shields.io/badge/движок-Reseam-3978c6" alt="Reseam CLI"></a>
</p>

<p align="center"><a href="README.md">🇬🇧 English</a> · <a href="README_RU.md">🇷🇺 Русский</a></p>

**Reseam Anddea** — автоматизированный сборщик на базе GitHub Actions для патчинга оригинальных APK-файлов **YouTube** и **YouTube Music** с помощью **патчей Anddea** и **Reseam CLI**.

Проект автоматизирует получение APK, настройку патчей, сборку, подпись и публикацию готовых приложений. Настройки YouTube и YouTube Music можно менять независимо друг от друга.

## Возможности

- **YouTube и YouTube Music** — можно собрать одно приложение или оба сразу.
- **Reseam CLI** — при запуске сборки workflow скачивает последнюю стабильную версию CLI.
- **Патчи Anddea** — получает опубликованный набор патчей и применяет выбранные.
- **Автоматическое получение APK** — ищет совместимые оригинальные APK, проверяет их пригодность для патчинга и кеширует подходящие файлы.
- **Гибкая настройка** — выбор пресета, включаемых и отключаемых патчей, параметров патчей, версии APK и архитектур Android.
- **Подписанные APK** — на выходе обычные одиночные файлы **.apk**, а не архивы **.apks**.
- **Автоматическая публикация** — успешные сборки загружаются как артефакты Actions и публикуются в GitHub Releases с временными метками. Тип релиза зависит от тега Anddea: **dev-*** становится предварительным релизом, **stable-*** — обычным. Также обновляется плавающий релиз **latest**.

## Быстрый запуск

1. Открой вкладку **Actions** репозитория.
2. Выбери **Build Anddea YouTube apps** и нажми **Run workflow**.
3. Выбери **YouTube**, **YouTube Music** или **both**.
4. Укажи базовый пресет патчей: **recommended**, **all** или **none**.
5. Запусти workflow и скачай APK из успешного запуска или соответствующего GitHub Release.

## Настройка

Измени файл [config/patches.json](config/patches.json), чтобы отдельно настроить каждое приложение.

| Ключ | Описание |
| --- | --- |
| **version** | Необязательная точная версия исходного APK. Если задана, workflow не будет незаметно переключаться на другую версию. |
| **enable** | Патчи, которые нужно добавить к выбранному пресету. |
| **disable** | Патчи, которые нужно исключить из выбранного пресета. |
| **options** | Параметры патчей Reseam, указанные по полной ссылке на параметр. |
| **abis** | Архитектуры Android, которые нужно включить в итоговый APK. |

Пример:

~~~json
{
  "youtube": {
    "enable": ["Hide player flyout"],
    "disable": ["Shorts"]
  },
  "music": {
    "enable": [],
    "disable": []
  }
}
~~~

Названия патчей в примере условные. Используй точное имя, ID или полную ссылку, которую показывает workflow **Inspect Anddea Reseam bundle**.

### Архитектуры Android

Массив ABI передаётся Reseam как повторяющиеся аргументы **--abi** в указанном порядке.

- **arm64-v8a** — только 64-битный ARM.
- **arm64-v8a + armeabi-v7a** — сначала 64-битный ARM, затем 32-битный.
- **armeabi-v7a** — только 32-битный ARM.
- Пустой список — не ограничивать сборку по ABI.

Проверить список ABI подключённого Android-устройства можно командой:

~~~bash
adb shell getprop ro.product.cpu.abilist
~~~

Некоторые патчи с нативным кодом поддерживают только определённые архитектуры. При получении APK ABI также используется для поиска подходящего варианта приложения.

## Получение APK и источник вдохновения

В репозитории реализован **собственный механизм получения исходных APK**. При разработке его подхода мы **вдохновлялись идеями и решениями проекта [Vantage](https://github.com/pmaxhogan/vantage)**.

Vantage — источник вдохновения, который мы хотим отдельно отметить. Он **не является зависимостью** Reseam Anddea и не требуется для работы сборки. Механизм получения APK реализован непосредственно в нашем проекте.

Отдельная благодарность **[pmaxhogan](https://github.com/pmaxhogan)** за создание Vantage и идеи, которые помогли сформировать подход к этому проекту.

## Релизы и результат сборки

- Для каждого успешно пропатченного приложения создаётся один подписанный файл **.apk**.
- Результат не упаковывается в архив **.apks**.
- Релизы с временными метками сохраняют историю сборок.
- [Плавающий релиз latest](https://github.com/ausypher/reseam-anddea/releases/tag/latest) указывает на последнюю успешную публикацию.
- Теги патчей **dev-*** публикуются как предварительные релизы, а **stable-*** — как обычные.

> **Ключ подписи:** используй один и тот же ключ для последующих сборок. Если сертификат подписи изменится, Android может отказаться устанавливать обновление поверх уже установленного приложения.

> **Артефакты Actions:** артефакты workflow хранятся 14 дней. Для более длительного хранения используй GitHub Releases.

## Благодарности

- **[Reseam](https://github.com/Reseam/reseam)** — CLI-движок для патчинга.
- **[Anddea patches](https://github.com/anddea/revanced-patches)** — набор патчей.
- **[Vantage](https://github.com/pmaxhogan/vantage)** от **[pmaxhogan](https://github.com/pmaxhogan)** — источник вдохновения для подхода к получению APK.
- **[Документация Reseam CLI](https://reseam.app/docs/cli/patch/)** — справочник по CLI.

---

<p align="center">Сделано с заботой о сообществе Android-модификаций</p>
