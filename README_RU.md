# Reseam Anddea

<p align="center"><img src="assets/reseam-anddea-banner.svg" alt="Reseam Anddea" width="100%"></p>

<p align="center">
<a href="https://github.com/ausypher/reseam-anddea/actions"><img src="https://img.shields.io/github/actions/workflow/status/ausypher/reseam-anddea/build-anddea.yml?branch=main&label=сборка&logo=githubactions" alt="Статус сборки"></a>
<a href="https://github.com/ausypher/reseam-anddea/releases"><img src="https://img.shields.io/github/v/release/ausypher/reseam-anddea?display_name=tag&label=последний%20релиз" alt="Последний релиз"></a>
<a href="https://img.shields.io/badge/патчи-Anddea-blueviolet" alt="Патчи Anddea"></a>
<a href="https://img.shields.io/badge/движок-Reseam-3978c6" alt="Reseam CLI"></a>
</p>

<p align="center"><a href="README.md">🇬🇧 English</a> · <a href="README_RU.md">🇷🇺 Русский</a></p>

Сборка **YouTube** и **YouTube Music** с помощью [Reseam CLI](https://github.com/Reseam/reseam) и [патчей Anddea](https://github.com/anddea/revanced-patches). GitHub Actions скачивает исходный APK, применяет патчи, подписывает и публикует результат.

## Сборка

1. Открой **Actions** → **Build Anddea YouTube apps** → **Run workflow**.
2. Выбери приложение: **both**, **youtube** или **music**.
3. Выбери пресет: **recommended**, **all** или **none**.
4. Запусти workflow и скачай APK из артефактов или релиза.

## Настройка патчей

Измени [config/patches.json](config/patches.json). Настройки в разделах `youtube` и `music` задаются независимо.

| Поле | Назначение |
| --- | --- |
| `version` | Фиксирует версию исходного APK. Если поле не указано, сборщик ищет совместимую версию. |
| `abis` | Целевые архитектуры процессора. Передаются Reseam как аргументы `--abi` в указанном порядке. |
| `enable` | Добавляет патчи к выбранному пресету. |
| `disable` | Исключает патчи из выбранного пресета. |
| `options` | Задаёт значения параметров, которые предусмотрены отдельными патчами. |

### Пресет

Пресет выбирается при запуске workflow, это не поле файла `patches.json`.

- `recommended` — рекомендуемый набор патчей Reseam.
- `all` — все доступные патчи.
- `none` — начать без патчей.

После этого списки `enable` и `disable` позволяют добавить или убрать отдельные патчи.

### Значения ABI

Поддерживаются:

- `arm64-v8a` — 64-битный ARM.
- `armeabi-v7a` — 32-битный ARM.
- `armeabi` — ARM.
- `x86_64` — 64-битный x86.
- `x86` — 32-битный x86.
- `[]` — без фильтра по архитектуре.

Порядок важен. Например, `["arm64-v8a", "armeabi-v7a"]` задаёт приоритет 64-битному ARM. При загрузке APK используется первая архитектура, а Reseam получает весь список.

### Параметры патчей

Каждый патч сам определяет доступные параметры. В качестве ключа JSON указывается полная ссылка на параметр, а значение должно быть **строкой**. Reseam получает каждую запись в формате `--option "REFERENCE=VALUE"`.

Пример:

~~~json
{
  "options": {
    "rvx-patches/app.morphe.patches.youtube.layout.branding.customBrandingPatch.appIcon": "mmt",
    "rvx-patches/app.morphe.patches.youtube.layout.translations.translationsPatch.selectedStringResources": "ru"
  }
}
~~~

Доступные ключи и допустимые значения зависят от версии набора патчей. Имена патчей и ссылки на параметры можно посмотреть через workflow **Inspect Anddea Reseam bundle**. В зависимости от патча значения могут быть текстом, числом, логическим значением или списком — используй формат, указанный самим патчем.

### Пример конфигурации

~~~json
{
  "youtube": {
    "version": "21.39.525",
    "abis": ["arm64-v8a"],
    "enable": ["Translations for YouTube"],
    "disable": [],
    "options": {
      "rvx-patches/app.morphe.patches.youtube.layout.translations.translationsPatch.selectedStringResources": "ru"
    }
  },
  "music": {
    "abis": ["arm64-v8a"],
    "enable": ["Translations for YouTube Music"],
    "disable": [],
    "options": {}
  }
}
~~~

## Reseam CLI: команда `reseam patch`

Команда `patch` применяет подписанные наборы патчей к приложению и подписывает результат. Полный справочник доступен в [официальной документации CLI](https://reseam.app/ru/docs/cli/patch/).

```bash
reseam patch <APK> --bundle <path> --trust <public-key> [параметры]
```

На вход можно передать APK, APKM, XAPK или архив APKS. Дополнительные split APK передаются через `--split`.

### Все аргументы команды

| **Флаг** | **Описание** |
| --- | --- |
| `<APK>` | APK, APKM, XAPK или APKS, который нужно пропатчить. |
| `--bundle <path>` | Подключаемый набор патчей; обязательный аргумент, можно повторять. |
| `--trust <key>` | Доверенный подписант набора; можно повторять. |
| `--split <path>` | Дополнительный split APK; можно повторять. |
| `--preset <preset>` | `recommended` (по умолчанию), `all` или `none`. |
| `--enable <patch>`, `--disable <patch>` | Добавить или исключить патч; можно повторять. |
| `--option <patch>.<key>=<value>` | Задать параметр патча; можно повторять. |
| `--ignore-versions` | Запускать патчи на версиях приложения, для которых они не предназначались. |
| `--output <file>` | Выходной файл: APK для одного APK или файл `.apks` для любого входного формата. |
| `--output-dir <dir>` | Папка для результата. |
| `--key <pk8>`, `--cert <der>` | Ключ и сертификат подписи; используются вместе. |
| `--keystore <file>` | Подписать первым ключом из хранилища PKCS#12. |
| `--keystore-password <password>` | Пароль хранилища; также читается из `RESEAM_KEYSTORE_PASSWORD`. |
| `--abi <abi>` | Собирать для устройства с этой ABI, оставляя только используемые им нативные библиотеки; можно повторять в порядке ABI устройства. |
| `--mount` | Создать сборку для монтирования поверх установленного приложения; исключает патчи, изменяющие манифест или нативный код, загружаемый приложением из извлечённых библиотек. |
| `--leave-out-failed` | Записать результат без патчей с ошибками и патчей, которые от них зависят. |
| `--trace` | Тестовая сборка: записывать в лог места, где патч изменил код приложения при его выполнении. |
| `--dry-run` | Проверить наборы, выбор патчей и параметры без патчинга и записи результата. |

Патч можно указать по отображаемому имени, ID или полной ссылке вида `<bundle>/<id>`.

### APK и APKS в этом проекте

Reseam может создавать архив **APKS**, содержащий APK-файлы, например при работе со split-пакетами. В этом проекте явно задаётся `--output` с выходным файлом **.apk**. Поэтому результат распространяется как обычный APK — его можно устанавливать и обновлять через **Obtainium**, без отдельного установщика APKS.

Сейчас workflow автоматически передаёт `--bundle`, `--trust`, `--preset`, `--keystore` и `--output`. Аргументы `--abi`, `--enable`, `--disable` и `--option` формируются на основе `config/patches.json`. Остальные аргументы приведены как справочник CLI и пока не вынесены в настройки workflow.

## Результат

Каждая успешная сборка создаёт один подписанный файл **.apk**. Артефакты Actions хранятся 14 дней, готовые APK доступны в [GitHub Releases](https://github.com/ausypher/reseam-anddea/releases).

Используй один и тот же ключ подписи для последующих сборок, чтобы устанавливать обновления поверх уже установленного приложения.

## Благодарности

- [Reseam](https://github.com/Reseam/reseam) — CLI для патчинга.
- [Anddea](https://github.com/anddea/revanced-patches) — набор патчей.
- [Vantage](https://github.com/pmaxhogan/vantage) — спасибо за способ получения APK.
