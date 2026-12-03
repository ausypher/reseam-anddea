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

## Результат

Каждая успешная сборка создаёт один подписанный файл **.apk**. Артефакты Actions хранятся 14 дней, готовые APK доступны в [GitHub Releases](https://github.com/ausypher/reseam-anddea/releases).

Используй один и тот же ключ подписи для последующих сборок, чтобы устанавливать обновления поверх уже установленного приложения.

## Благодарности

- [Reseam](https://github.com/Reseam/reseam) — CLI для патчинга.
- [Anddea](https://github.com/anddea/revanced-patches) — набор патчей.
- [Vantage](https://github.com/pmaxhogan/vantage) — спасибо за способ получения APK.
