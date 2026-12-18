# AchLocalizer Catalog

Общий каталог переводов достижений Steam для **AchLocalizer** (редактор, CLI `achloc`,
расширение браузера и плагин Millennium).

Каталог — статические JSON-файлы на GitHub Pages; сервер не нужен.

## Структура

```
catalog/v1/index.json                    сгенерированный индекс (не редактировать вручную)
catalog/v1/games/<appid>/<lang>.json     исходный перевод по стабильным ID
tools/validate_catalog.py                валидатор (только stdlib)
tools/build_index.py                     генератор index.json (только stdlib)
```

`catalog/v1/index.json` доступен по адресу

```
https://gorplaynowa.github.io/achlocalizer-catalog/v1/index.json
```

Каталог публикуется из релизной ветки `release` через GitHub Actions на GitHub Pages; ветка `community` используется для PR сообщества и не деплоится.

## Формат `translation.json`

```json
{
  "format": "achlocalizer-translation",
  "format_version": 1,
  "app_id": "925950",
  "game": "Here Comes Niko!",
  "language": "russian",
  "source_language": "english",
  "version": "1.0.0",
  "updated_at": "2026-12-18T12:00:00Z",
  "authors": ["..."],
  "license": "CC-BY-4.0",
  "schema_sha256": ["<sha256 исходной английской схемы>"],
  "entries": {
    "FROG_FAN": {
      "title": "Фанат лягушек",
      "description": "Потолкайте лягушек 1000 раз."
    }
  }
}
```

- В каталоге хранятся **только переведённые строки** по стабильным ID (`api_name` достижения
  или ключ группы). Оригинальный английский текст, исходные схемы и готовые `.bin` не
  распространяются: клиент собирает схему сам из локального файла Steam.
- Пустой перевод = «не менять»: такие поля и достижения в файл не попадают.
- `schema_sha256` — отпечаток схемы, для которой перевод был актуален. Если у пользователя
  схема новее (игра обновилась), перевод всё равно применяется по ID, а новые строки
  остаются на исходном языке.
- `language` — код языка Steam (`russian`, `english`, `german`, …), совпадает с именем файла.

## Безопасность, ветки и подписи

- `community` — открытая ветка для PR сообщества (проверка `validate`, без релиза).
- `release` — защищённая релизная ветка (PR + одобрение CODEOWNERS, запрет force-push/удаления,
  только одобренные переводы); только из неё деплоится GitHub Pages.
- Релизный `catalog/v1/index.json` подписывается Ed25519-ключом в CI; файл подписи
  `catalog/v1/index.json.sig` и публичный ключ `catalog/v1/index.pub` публикуются рядом с индексом.
  Клиенты AchLocalizer проверяют подпись индекса и SHA-256 каждого перевода.
- Валидатор блокирует HTML/скрипты, опасные URI, управляющие/невидимые символы и чрезмерно длинные
  строки. Подробнее — [SECURITY.md](SECURITY.md), [MAINTAINERS.md](MAINTAINERS.md).

## Как добавить перевод

1. В редакторе AchLocalizer сохраните проект и выберите меню **«Каталог» → «Опубликовать в каталог…»**, либо соберите файл перевода через CLI:

   ```powershell
   achloc catalog-bundle project.json --out catalog/v1 \
       --version 1.0.0 --license CC-BY-4.0 --author "Ваше имя" \
       --updated-at 2026-12-18T12:00:00Z
   ```

   Файл появится в `catalog/v1/games/<appid>/<language>.json`.

2. Проверьте и пересоберите индекс:

   ```powershell
   python tools/validate_catalog.py catalog/v1
   python tools/build_index.py catalog/v1
   ```

3. Откройте pull request в ветку **`community`**. GitHub Actions проверит `validate` и актуальность индекса.
   После ревью мейнтейнер переносит одобренный перевод в **`release`** (PR с одобрением CODEOWNERS);
   из `release` CI подписывает `index.json` и публикует каталог на GitHub Pages.

## Обновление после патча игры
- Переводы хранятся по стабильным ID; при выходе патча клиент собирает схему из новой локальной схемы,
  существующие переводы применяются по ID, новые достижения остаются на языке оригинала.
- Для обновления перевода увеличьте `version`/`updated_at`, при необходимости добавьте новые ID в
  `entries` и откройте PR в `community`; старые переводы не удаляются.
- Хранитель AchLocalizer при обновлении схемы не откатывает её к старой версии, а создаёт
  `stale-report.json` и безопасный `proposed.bin`.

## Лицензии

- Переводы: лицензия указана в поле `license` каждого файла (по умолчанию `CC-BY-4.0`).
- Скрипты в `tools/`: MIT.
- Названия игр и достижений принадлежат их правообладателям; каталог содержит только
  пользовательские переводы строк, без оригинальных текстов и файлов игр.
