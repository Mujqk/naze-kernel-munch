---
name: kernel-build
description: Проверяет конфигурацию и инструментальную цепочку arm64, запускает инкрементальный Kbuild и проверяет артефакты Naze-Sayurin Kernel и AnyKernel3.
---

Используй подготовленный каталог O= соответствующего профиля. По умолчанию скрипт использует аналитическую сборку для munch в `.kernel-index/build`, зафиксированную в `docs/naze-sayurin/architecture.md`. Путь можно указать через `--out` перед подкомандой. Для релизной конфигурации сначала сверь вариант ColorOS, KSU и DTB по карте и `build.sh`. Сам `build.sh` очищает out и временно подменяет DTSI. Для повторной компиляции применяй Kbuild в том же O= с прежними флагами. Встроенный профиль скрипта — Clang, LLVM и интегрированный ассемблер для AArch64.

Команды из корня проекта для Fish:

```fish
python3 .agents/skills/kernel-build/scripts/build.py check --expect CONFIG_SCHED_WALT=y
python3 .agents/skills/kernel-build/scripts/build.py build -j 4 kernel/sched/walt.o
python3 .agents/skills/kernel-build/scripts/build.py build Image dtbs
python3 .agents/skills/kernel-build/scripts/build.py verify --image build_artifacts/miui/Image --dtb build_artifacts/miui/dtb_stock --zip release.zip --variant coloros
```

Последние две команды выполняй для соответствующей задачи и подготовленных зависимостей. В примере `release.zip` замени путём к готовому архиву. Для проверки одного артефакта передай только его флаг. В ZIP проверяются CRC, файлы установщика, заголовок и содержимое Image или Image.xz, разбор DTB stock и OC через dtc. Вместе с внешними артефактами проверяются совпадения по SHA-256. Это структурная проверка. Связь пакета с ревизией требует журнала сборки, загрузка на устройстве — отдельного наблюдения.

В `.kernel-index/build-runs/` каждый запуск check/build сохраняет manifest с версиями и путями инструментов, ревизиями, хешем .config и для сборки — командой и кодом возврата. Отсутствующий инструмент отмечается null. Полные stdout/stderr Kbuild лежат в build.log. При ошибке прочитай небольшой фрагмент у первой ошибки. При изменении конфигурации проверь повторяемые `--expect CONFIG_ИМЯ=значение`. Сборка и проверка пакета выполняются на хосте.
