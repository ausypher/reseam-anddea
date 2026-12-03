# Reseam Anddea

Основа GitHub-проекта для применения готовых Reseam bundles к Android APK.

На этом этапе в репозитории находится только официальная CLI-инфраструктура Reseam:
- установка Reseam CLI из официального GitHub Release;
- проверка SHA-256 загруженного бинарного файла;
- подготовка Java 17+;
- диагностический workflow для проверки окружения.

Здесь намеренно пока нет APK-загрузчика, Anddea bundle, конфигураций YouTube / YouTube Music, патчей и ключей подписи APK. Они будут добавлены следующим этапом.

## Reseam CLI

CLI загружается из официального репозитория [Reseam/reseam](https://github.com/Reseam/reseam). Версия зафиксирована в action `.github/actions/setup-reseam/action.yml`, чтобы сборка не ломалась из-за неожиданного обновления.

Сейчас используется Reseam CLI **v1.3.1** (Linux x64). SHA-256 проверяется до запуска.

## Проверка

Откройте **Actions → Reseam bootstrap check → Run workflow**. Workflow установит Java и Reseam CLI, затем выведет версию и справку CLI.

## Почему здесь нет Gradle bundle template

Официальный [patch bundle template](https://github.com/Reseam/patches-template) предназначен для разработки и сборки собственных Kotlin-патчей. Наш проект будет использовать уже собранный и подписанный bundle Anddea, поэтому Gradle-проект и исходники патчей Reseam здесь не нужны. Нужен именно CLI, который загружает bundle и применяет его к APK.

## Официальные источники

- [Reseam CLI](https://github.com/Reseam/reseam)
- [Reseam CLI documentation](https://reseam.app/docs/cli/)
- [Install](https://reseam.app/docs/cli/install/)
- [Patch bundle template](https://github.com/Reseam/patches-template)
