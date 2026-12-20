# AchLocalizer Catalog

Общий каталог переводов достижений Steam для **AchLocalizer** (редактор, CLI `achloc`,
расширение браузера и плагин Millennium).

Каталог — статические JSON-файлы на GitHub Pages; сервер не нужен.

## Структура

```
catalog/v2/index.json                              сгенерированный индекс (не редактировать вручную)
catalog/v2/teams/<profile_id>/profile.json         профиль команды/варианта перевода
catalog/v2/teams/<profile_id>/games/<appid>.json   перевод по стабильным ID
tools/validate_catalog.py                валидатор (только stdlib)
tools/build_index.py                     генератор index.json (только stdlib)
```

`catalog/v2/index.json` доступен по адресу

```
https://gorplaynowa.github.io/achlocalizer-catalog/v2/index.json
```

Каталог публикуется из релизной ветки `release` через GitHub Actions на GitHub Pages; ветка `community` используется для PR сообщества и не деплоится.

## Сейчас в каталоге

В таблице — только командные переводы. Записи, содержащие только оригинальные строки Steam/игры,
в таблицу не включаются.

| App ID | Игра | Профиль | Версия | Достижений | Источник |
|---|---|---|---|---:|---|
| 846470 | Moss | tdot-ru | 1.0.0 | 31 | названия Book I из перевода TDoT (описания не переведены) |
| 3914860 | Moss: The Forgotten Relic | tdot-ru | 1.0.0 | 42 | названия Book I — перевод TDoT; Book II — из Steam-схемы |
| 1299690 | Gori: Cuddly Carnage | tdot-ru | 0.1.0 | 34 | предварительный перевод (tdot.space) |
| 1450830 | At Dead Of Night | tdot-ru | 0.1.0 | 13 | предварительный перевод (tdot.space) |
| 1495860 | What The Dub?! | tdot-ru | 0.1.0 | 30 | предварительный перевод (tdot.space) |
| 1999740 | THE BUTTON | tdot-ru | 0.1.0 | 10 | предварительный перевод (tdot.space) |
| 2796550 | Rental | tdot-ru | 0.1.0 | 9 | предварительный перевод (tdot.space) |
| 4326150 | Dead Watch Demo | tdot-ru | 0.1.0 | 7 | предварительный перевод (tdot.space) |
| 485380 | Welcome to the Game | tdot-ru | 0.1.0 | 11 | предварительный перевод (tdot.space) |
| 521350 | Use Your Words | tdot-ru | 0.1.0 | 22 | предварительный перевод (tdot.space) |
| 1211630 | The Jackbox Party Pack 7 | tdot-ru | 0.1.0 | 20 | предварительный перевод (tdot.space, термины TDoT) |
| 1552350 | The Jackbox Party Pack 8 | tdot-ru | 0.1.0 | 20 | предварительный перевод (tdot.space, термины TDoT) |
| 1850960 | The Jackbox Party Pack 9 | tdot-ru | 0.1.0 | 20 | предварительный перевод (tdot.space, термины TDoT) |

Переводы версии 0.1.0 — предварительные и предназначены для последующей вычитки.

### Профили и выбор варианта

- В одном каталоге может быть несколько профилей (команд/вариантов) для одной игры и языка.
- Порядок вариантов — по `created_at` профиля (кто раньше добавлен, тот выше); при равенстве — по
  названию команды и `profile_id`. Отдельной пометки «основной» нет.
- В клиентах действует приоритет: выбор на странице игры → команда по умолчанию в настройках →
  установленный в Steam вариант → первый в списке.
- В списке выбора показываются только названия команд (и пункт «Оригинал» для отключения перевода).
- Правила, глоссарии, лицензии и авторы хранятся в метаданных профиля и в редакторе/Weblate, в
  пользовательский список команд не выводятся.

## Формат `translation.json`

```json
{
  "format": "achlocalizer-translation",
  "format_version": 2,
  "app_id": "846470",
  "game": "Moss",
  "language": "russian",
  "profile_id": "tdot-ru",
  "team": "TDoT",
  "source_language": "english",
  "version": "1.0.0",
  "updated_at": "2026-12-19T00:09:15Z",
  "authors": ["TDoT"],
  "license": "CC-BY-NC-SA-4.0",
  "schema_sha256": ["<sha256 исходной английской схемы>"],
  "entries": {
    "ACH_GLIMPSEINTOTHEPAST": {
      "title": "Замысел Автора"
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
- `language` — код языка Steam (`russian`, `english`, `german`, …), совпадает с языком профиля.
- `profile_id`/`team` — профиль команды; файл лежит в `teams/<profile_id>/games/<appid>.json`.

## Безопасность, ветки и подписи

- `community` — открытая ветка для PR сообщества (проверка `validate`, без релиза).
- `release` — защищённая релизная ветка (PR + одобрение CODEOWNERS, запрет force-push/удаления,
  только одобренные переводы); только из неё деплоится GitHub Pages.
- Релизный `catalog/v2/index.json` подписывается Ed25519-ключом в CI; файл подписи
  `catalog/v2/index.json.sig` и публичный ключ `catalog/v2/index.pub` публикуются рядом с индексом.
  Клиенты AchLocalizer проверяют подпись индекса и SHA-256 каждого перевода.
- Валидатор блокирует HTML/скрипты, опасные URI, управляющие/невидимые символы и чрезмерно длинные
  строки. Подробнее — [SECURITY.md](SECURITY.md), [MAINTAINERS.md](MAINTAINERS.md).

## Как добавить перевод

Краткий порядок для готовых файлов из папки (проекты GUI `achlocievement-localization`):
`catalog-bundle` → `validate_catalog.py` → `build_index.py` → PR в `community` → PR в `release`
(CI подписывает и публикует). Подробная пошаговая инструкция — в [CONTRIBUTING.md](CONTRIBUTING.md#порядок-загрузки-готовых-переводов-из-папки-файлы-редактораgui).

1. В редакторе AchLocalizer сохраните проект и выберите меню **«Каталог» → «Опубликовать в каталог…»**, либо соберите файл перевода через CLI:

   ```powershell
   achloc catalog-bundle project.json --out catalog/v2 \
       --profile tdot-ru --team "TDoT" \
       --version 1.0.0 --license CC-BY-NC-SA-4.0 --author "TDoT" \
       --updated-at 2026-12-19T00:00:00Z
   ```

   Файл появится в `catalog/v2/teams/<profile_id>/games/<appid>.json`, профиль — в `teams/<profile_id>/profile.json`.

2. Проверьте и пересоберите индекс:

   ```powershell
   python tools/validate_catalog.py catalog/v2
   python tools/build_index.py catalog/v2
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
