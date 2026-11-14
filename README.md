# Практическая работа №2. Вариант 2

Алиев Довлат Фазильевич, ИКБО-62-25.
Дисциплина: «Конфигурационное управление».
Выполнены этапы 1-5.

## Описание

Программа строит граф зависимостей Java-пакета из Maven-репозитория.
Все семь настроек читаются из XML. POM загружается по HTTP(S) и разбирается
самостоятельно средствами Python. Maven и библиотеки получения зависимостей
не используются. JAR-файлы не загружаются.

Этап 1: проверка настроек и вывод `ключ=значение`.
Этап 2: получение POM указанной версии и вывод прямых зависимостей.
Этап 3: рекурсивный DFS, транзитивные зависимости, циклы и фильтр.
Этап 4: прямые и транзитивные обратные зависимости.
Этап 5 сохраняет граф в DOT и SVG и по настройке печатает ASCII-дерево.

## Запуск, сборка и тесты

Нужен Python 3.10 или новее, только стандартная библиотека.
Основная программа работает без Java, Maven и сторонних Python-пакетов.
Для SVG нужен Graphviz (команда `dot`) или Node.js с пакетом `@viz-js/viz`.
Maven используется только для отдельной сверки результатов.
Команды из корня проекта:

```sh
python3 -B src/main.py examples/junit.xml
sh run.sh examples/slf4j.xml
sh run.sh examples/test.xml
sh run.sh examples/graph-cycles.xml
sh run.sh examples/reverse.xml --reverse
sh run.sh examples/viz-local.xml --visualize
make build
make test
make demo-errors
```

`make build` проверяет импорт исходников без создания файлов сборки.
Без make: `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`.
Демонстрация ошибок: `PYTHONPATH=src python3 -B examples/demo_errors.py`.
В PyCharm скрипт запуска - `src/main.py`, рабочий каталог - корень проекта.
Для этапа 3 передайте `examples/graph-cycles.xml`, для этапа 4 передайте
`examples/reverse.xml --reverse`. Оба примера работают без интернета.

## Настройки XML

Корень документа - `<config>`. Все семь элементов обязательны.
Пример целиком находится в `examples/junit.xml`.

| Элемент | Назначение и допустимое значение |
| --- | --- |
| package | Maven-координаты `groupId:artifactId`, например `junit:junit` |
| repository | Базовый HTTP(S) URL Maven или путь к JSON в тестовом режиме |
| test_mode | Строго `true` или `false`; в тесте package состоит из букв A-Z |
| version | Точная версия, например `4.13.2`, без слешей и пробелов |
| output | Имя файла `.svg`; рядом сохраняется одноимённый `.dot` |
| ascii_tree | `true` печатает ASCII-дерево при запуске с `--visualize` |
| filter | Подстрока исключения для этапа 3; пустой элемент отключает фильтр |

Пути считаются от каталога XML. Неизвестные, повторные и вложенные поля
отклоняются. Ошибка любого параметра даёт сообщение в stderr и код 2.
Успешный запуск возвращает 0. В графе filter применяется к именам пакетов с учётом регистра.
В режиме --visualize используются output и ascii_tree.

## Этап 3. Обход графа

Запуск без дополнительных флагов строит граф из указанного пакета.
При посещении узла программа запоминает его соседей и рекурсивно обходит
их в порядке объявления. Общий узел читается один раз. Ребро к узлу
в активной цепочке отмечается как цикл и остаётся в графе.
Фильтр исключает совпавшие пакеты и пути, которые проходят через них.
В Maven имя для фильтра имеет вид `groupId:artifactId`, без версии.
Узел Maven определяется именем и версией.

```sh
sh run.sh examples/test.xml
sh run.sh examples/graph-cycles.xml
sh run.sh examples/junit.xml
sh run.sh examples/junit.xml --direct
```

В первом примере A зависит от B и C, а B зависит от D. DFS посещает
A, B, D, C. Во втором примере C тоже зависит от D, а D зависит от B.
Программа показывает ребро D → B как цикл. Фильтр X убирает BX,
поэтому из A также недостижим Z. Изолированный F не входит в граф A.
В этом JSON G ссылается на себя: достаточно поставить G в поле package,
чтобы увидеть цикл G → G.

В Maven-граф входят обязательные зависимости compile и runtime.
Команда с `--direct` сохраняет вывод этапа 2 со всеми прямыми объявлениями
POM. Для JUnit 4.13.2 она показывает hamcrest-core 1.3 (compile)
и hamcrest-library 1.3 (test). В графе остаётся hamcrest-core.

## Этап 4. Обратные зависимости

Флаг `--reverse` разворачивает рёбра графа и запускает DFS от выбранного
пакета. В результат входят все пакеты, у которых есть путь к нему.
Исходный пакет пропускается даже при наличии цикла. В тестовом режиме
поиск идёт по всему JSON-репозиторию. Фильтр применяется при обходе.

```sh
sh run.sh examples/reverse.xml --reverse
sh run.sh examples/isolated.xml --reverse
sh run.sh examples/reverse-maven.xml --reverse --catalog examples/maven-catalog.json
```

Для D выводятся B и C (прямые), A и E (через другие пакеты). Цикл B и D
не зацикливает обход. Если заменить фильтр X на A, останутся B и C,
потому что путь от E проходит через A. Для изолированного F выводится
`(нет)`. Поиск для G с петлёй также возвращает пустой список.

Для Maven укажите `--catalog`, путь к JSON-массиву координат в формате
`groupId:artifactId:version`. POM не содержит списка использующих его
пакетов, поэтому поиск ограничен записями каталога и их зависимостями.
В приведённом примере JUnit 4.13.2 зависит от hamcrest-core 1.3.
В POM SLF4J API JUnit относится к тестам, поэтому в этом результате
SLF4J API отсутствует.

## Этап 5. Визуализация

Чтобы получить SVG, запустите приложение с аргументом `--visualize`.
Программа строит граф тем же DFS, формирует исходник Graphviz в языке DOT
и передаёт его на отрисовку. Рядом с файлом SVG сохраняется исходник DOT
с тем же именем. Оба файла можно открыть из папки `examples`.
Циклическое ребро рисуется красным пунктиром.

```sh
sh run.sh examples/viz-local.xml --visualize
sh run.sh examples/viz-junit.xml --visualize
sh run.sh examples/viz-slf4j.xml --visualize
sh run.sh examples/viz-commons.xml --visualize
```

В PyCharm выберите «ПР 2 - Этап 5 - SVG без интернета» или один из запусков
с названием пакета. Для трёх примеров Maven нужен доступ к Maven Central.
Локальный пример показывает цикл `D -> B` и общий узел D.

Если включено `ascii_tree`, дерево появляется после строк с путями к файлам.
В дереве повторное посещение общего узла отмечается `[shared]`, ребро
к узлу в активной цепочке отмечается `[cycle]`. У SLF4J вывод дерева
отключён в XML, при этом оба файла сохраняются.
Если фильтр исключает стартовый пакет, сохраняется пустой граф.

При наличии Graphviz используется `dot -Tsvg`. На Mac также можно
установить Node.js и выполнить `npm install --no-save @viz-js/viz`
в корне проекта. Если Node.js лежит вне PATH, укажите его абсолютный
путь в переменной `GRAPHVIZ_NODE`. Локальная конфигурация PyCharm
уже использует доступный на компьютере движок Graphviz.

### Три графа для демонстрации

| Пакет | Файл SVG | Результат |
| --- | --- | --- |
| JUnit 4.13.2 | `viz-junit.svg` | Одна зависимость hamcrest-core 1.3 |
| SLF4J API 2.0.17 | `viz-slf4j.svg` | Один узел, без обязательных зависимостей |
| Commons Configuration 2.11.0 | `viz-commons.svg` | Commons Lang, Commons Text и Commons Logging |

В графе Commons Configuration используется Commons Lang 3.14.0. Она встречается
и напрямую, и через Commons Text 1.12.0. В DOT сохраняются оба ребра.

### Сверка со штатным Maven

Сравнение выполнено в Apache Maven 3.9.16 с maven-dependency-plugin 3.9.0.
В отдельный проект по очереди добавлялся каждый из трёх пакетов.
Команда сравнения:

```sh
mvn org.apache.maven.plugins:maven-dependency-plugin:3.9.0:tree \
  -Dscope=runtime -Dtokens=standard
```

| Пакет | Вывод Maven после исключения корня проекта сравнения |
| --- | --- |
| JUnit | hamcrest-core 1.3, scope compile |
| SLF4J API | У пакета нет зависимостей в runtime-дереве |
| Commons Configuration | commons-lang3 3.14.0, commons-text 1.12.0 и commons-logging 1.3.2 |

Состав пакетов и версии в трёх SVG совпали с выводом Maven.
У Commons Configuration есть различие в представлении: обычный вывод Maven
скрывает повтор Commons Lang под Commons Text. При повторном запуске
с `-Dverbose=true` Maven показал его с пометкой `omitted for duplicate`.
Наш DOT сохраняет оба пути к одному узлу, а ASCII-дерево ставит `[shared]`.

Проект сравнения добавляет служебный корень `ru.mirea.practice2:comparison`,
в наших SVG корнем служит сам исследуемый пакет. Основная программа использует
свой анализ POM. Она сохраняет объявленные версии в узлах и не выполняет
выбор единственной версии при конфликте, как это делает Maven.

## Как разбирается Maven

Из `groupId:artifactId:version` строится URL вида
`group/id/artifactId/version/artifactId-version.pom`.
Поддержаны XML namespace POM, свойства `${...}`, parent POM,
dependencyManagement и импорт BOM. Parent и BOM загружаются из того же
репозитория. Повторные запросы кешируются в памяти. Циклы parent/BOM,
отсутствующие версии, неизвестные свойства, HTTP 404 и ошибки XML
сообщаются пользователю. Ограничения: 15 секунд на запрос, POM до 4 МиБ.

Читаются непосредственные dependencies проекта с наследованием от parent.
Секции плагинов и dependencyManagement сами по себе в результат не входят.
Зависимости из Maven-профилей не активируются. Это учебный разбор POM,
а не полная реализация effective POM: переопределение ребёнком свойств
уже разрешённых зависимостей родителя не поддерживается.
Версия выбирается точно; диапазоны, LATEST и поиск timestamped SNAPSHOT
по maven-metadata.xml не реализованы. Дополнительные repositories из POM
и локальный relativePath родителя не используются.

## Исходники и функции

- `src/config.py`: Config - настройки; parse_bool - флаги;
  check_package и check_repository - координаты и URL; collect_fields -
  структура XML; read_fields - чтение; check_values - проверка полей;
  load_config - разрешение путей; display_config - вывод этапа 1.
- `src/main.py`: main разбирает аргументы, show_dependencies печатает
  прямые объявления, show_graph выводит граф и циклы, show_reverse печатает
  обратные зависимости, show_visualization сохраняет граф,
  run_mode выбирает режим запуска.
- `src/graph.py`: Graph хранит рёбра, walk рекурсивно посещает узлы,
  build_graph запускает обход, reverse_edges разворачивает рёбра,
  reverse_dependents ищет пакеты с помощью того же DFS.
- `src/analysis.py`: forward_graph выбирает источник, maven_neighbours
  возвращает соседей Maven, matches проверяет фильтр, load_catalog читает
  каталог Maven, reverse_packages выбирает источник обратного поиска.
- `src/pom.py`: expand - свойства; parse_pom - XML; text - текст поля;
  own_properties - свойства проекта; Dependency.key и display - идентификатор
  и вывод зависимости; Model - данные POM; dependency - разбор объявления;
  project_properties - объединение свойств и координат проекта.
- `src/maven.py`: pom_url - адрес POM; download - HTTP-загрузка;
  Repository.__init__ - репозиторий и кеш; parent_model - родитель;
  managed_dependencies - управляемые версии; model - сбор данных POM;
  direct_dependencies - список прямых зависимостей.
- `src/test_repository.py`: check_graph - проверка JSON-графа;
  load_test_graph читает граф, require_package проверяет наличие пакета,
  direct_test_dependencies возвращает его непосредственных соседей.
- `src/visualization.py`: graph_to_dot описывает рёбра, graph_to_ascii
  и tree_lines форматируют дерево. renderer_command выбирает движок,
  render_svg запускает его, write_output и save_graph сохраняют файлы.
- `src/render_graph.cjs`: main вызывает Graphviz через Viz.js.
- `examples/demo_errors.py`: main - семь примеров неверных параметров.

## Проверка

Этап 1 содержит 10 тестов. Этап 2 содержит 30 тестов: настройки, ошибки XML,
HTTP-сервер с POM и 404, свойства, parent, BOM, кеш, циклы, области зависимостей
и локальный граф. Тесты не требуют интернета. Проверены реальные запросы
к Maven Central для JUnit 4.13.2, SLF4J API 2.0.17 и Commons Lang 3.17.0.
Этап 3 добавляет проверки DFS, фильтра, циклов и областей Maven.
Этап 4 добавляет проверки обратного поиска, включая Maven-каталог.
На этапе 3 проходят 35 тестов, на этапе 4 - 40 тестов.
На этапе 5 проходят 44 теста. Проверяются DOT, дерево, параметры XML
и сохранение прежнего файла при ошибке отрисовки.

## История этапов

Репозиторий: https://github.com/Dovlat060108/mirea-config-practice-2-v2

- `stage-1` - минимальный прототип; запускает вывод семи настроек.
- `stage-2` - сбор данных; запускает вывод прямых зависимостей.
- `stage-3` - рекурсивное построение графа.
- `stage-4` - обратные зависимости.
- `stage-5` - визуализация графа в DOT и SVG и вывод ASCII-дерева.
- `main` - последний выполненный этап (этап 5).

Переключение этапа: например, `git switch stage-3`.
Каждый этап сохранён отдельным коммитом Conventional Commits.

## Источники

Сборник ПР №2 для ИКБО-62-25, вариант 2, страницы 11-13.
POM: https://maven.apache.org/pom.html
URL POM: https://maven.apache.org/repositories/layout.html
Graphviz SVG: https://graphviz.org/docs/outputs/svg/
Maven dependency:tree: https://maven.apache.org/plugins/maven-dependency-plugin/tree-mojo.html
