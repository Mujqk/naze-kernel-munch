# Карта Naze-Sayurin Kernel

POCO F4 (munch), Snapdragon 870, порт ColorOS 17. Базовые исходники Ki v1.7 — `687458ff66fc`. Релизный тег `naze-sayurin-v0.1-baseline` закрепляет BakaSU `548d1dda060c` и штатный CI-патч. Ветка для отката внутри подмодуля — `naze-sayurin-pre-baseline-rc3`.

Колонка конфигурации описывает локальную аналитическую сборку arm64 из `arch/arm64/configs/munch_defconfig`. Релизный `build.sh` меняет параметры в зависимости от ОС и варианта KSU. Проверка компиляции охватывала три целевых объекта, отмеченных в таблице. Для остальных строк доказательство ограничивается указанными исходниками и конфигурацией. Наблюдения после загрузки релиза приведены отдельно ниже.

| Подсистема | Точка входа и проверяемая связь | Аналитическая конфигурация / объект |
|---|---|---|
| Frame Boost | `drivers/oplus/oplus_stub_nodes.c`, `oplus_stub_nodes_init` регистрирует proc-узлы, `fbg_fps_read` отдаёт 120. `fbg_sysctl_table` привязана к локальным переменным. Путь от этих переменных до планировщика не установлен. | `OPLUS_STUB_NODES=y` |
| Sched Assist | `drivers/oplus/oplus_stub_nodes.c`, ветка `sched_assist` в `oplus_stub_nodes_init`. Для `sched_assist_scene` указана `dummy_sink_fops`, для `sched_assist_enabled` — `dummy_one_fops`. | `OPLUS_STUB_NODES=y` |
| Binder UX | `drivers/oplus/oplus_stub_nodes.c` создаёт `oplus_binder/async_ux_enable`. Основной путь Binder — `binder_transaction` в `drivers/android/binder.c`. Эффект этой настройки на транзакции не подтверждён. | `OPLUS_STUB_NODES=y`, `ANDROID_BINDER_IPC=y` |
| UX Task | `drivers/oplus/oplus_stub_nodes.c`, `oplus_stub_nodes_init` привязывает `ux_task` и `ux_task_app` к `dummy_sink_fops`. Записи поглощает `dummy_sink_write`. | `OPLUS_STUB_NODES=y` |
| Midas | Реализация Oplus Midas и точка регистрации не найдены при поиске имени в рабочем дереве. Созвучный `arch/arm/boot/dts/exynos4412-midas.dtsi` описывает другую платформу. | Ключ и объект не установлены |
| HANS | `drivers/oplus/oplus_hans.c`, `oplus_hans_init` регистрирует Generic Netlink family. `hans_genl_ops[].doit` указывает на `hans_handler`, тот вызывает `hans_report` для handshake. Отдельные proc-узлы отражены в реестре заглушек. | `OPLUS_HANS=y`, получен `drivers/oplus/oplus_hans.o` |
| Fragmentation | Для памяти `compaction_suitable` в `mm/compaction.c` использует `fragmentation_index` из `mm/vmstat.c`. В `drivers/oplus/nandswap_core.c` есть отдельная проверка `nsi.frag_score` в `ns_life_protect_update`. Определение `f2fs_frag_score` находится внутри комментария. Самостоятельный драйвер Oplus Fragmentation не установлен. | `COMPACTION=y`, `OPLUS_NANDSWAP=y` |
| WALT | `kernel/sched/core.c` вызывает `update_task_ravg` на событиях задач. Реализация в `kernel/sched/walt.c`, интерфейс и условная запасная реализация в `kernel/sched/walt.h`, trace-события в `include/trace/events/walt.h`. | `SCHED_WALT=y`, получен `kernel/sched/walt.o` |
| CPUFreq | `drivers/cpufreq/qcom-cpufreq-hw.c`, `qcom_cpufreq_hw_driver_probe` передаёт таблицу драйвера в `cpufreq_register_driver` из `drivers/cpufreq/cpufreq.c`. | `CPU_FREQ=y`, `ARM_QCOM_CPUFREQ_HW=y` |
| GPU и KGSL | `adreno_probe` в `drivers/gpu/msm/adreno.c` вызывает `kgsl_device_platform_probe` из `drivers/gpu/msm/kgsl.c`. Два составных объекта перечисляет `drivers/gpu/msm/Makefile`. | `QCOM_KGSL=y` |
| Thermal | `drivers/thermal/thermal_core.c`, `thermal_zone_device_update` проверяет callback `tz->ops->get_temp` и запускает обновление зоны. Конкретный датчик определяется зарегистрированной таблицей операций. | `THERMAL=y`, `THERMAL_GOV_STEP_WISE=y` |
| ZRAM | `drivers/block/zram/zram_drv.c`, путь записи `zram_bvec_write`. Здесь используются компрессор `zcomp_compress` из `drivers/block/zram/zcomp.c` и пул `zs_malloc` из `mm/zsmalloc.c`. | `ZRAM=y`, `ZSMALLOC=y` |
| MGLRU | `mm/vmscan.c`, `lru_gen_age_node` в пути старения страниц. Варианты реализации зависят от препроцессора. Условия MMU и модели памяти перечислены в `mm/Kconfig`. | `LRU_GEN=y`, `LRU_GEN_ENABLED=y`, получен `mm/vmscan.o` |
| HybridSwap и NANDswap | Отдельная реализация под именем HybridSwap не обнаружена. В `drivers/oplus/nandswap_core.c` функция `nandswap_init` запускает `swapoutd_fn`. Код reclaim вызывает `nswap_reclaim_page_list` из `mm/vmscan.c`. Название драйвера само по себе не устанавливает физический носитель swap. | `OPLUS_NANDSWAP=y`. Собрана сторона `mm/vmscan.o` |
| kswapd | `mm/vmscan.c`, `kswapd_run`, поток `kswapd`, прямой вызов `balance_pgdat`. Для перехода к фоновой обработке конкретного узла начни с этих символов. | `MMU=y`, получен `mm/vmscan.o` |
| SELinux | `security/selinux/hooks.c`, `selinux_init` передаёт таблицу `selinux_hooks` в `security_add_hooks`. Для решения по конкретной операции проследи соответствующий элемент таблицы. | `SECURITY_SELINUX=y` |
| Seccomp | `kernel/seccomp.c`, вход `__secure_computing`. В режиме фильтра `__seccomp_filter` вызывает `seccomp_run_filters`. | `SECCOMP=y`, `SECCOMP_FILTER=y` |
| BakaSU | `.gitmodules`, `drivers/Kconfig`, `drivers/Makefile`: `drivers/kernelsu` ведёт в `KernelSU/kernel`. Состав объектов в `KernelSU/kernel/Kbuild`, инициализация `kernelsu_init` и выбор ветки `ksu_hook_init` в `KernelSU/kernel/core/init.c`. | `KSU=y`, исходный аналитический срез на rc3 |
| SUSFS | `fs/Makefile` выбирает `fs/susfs.o` по `CONFIG_KSU_SUSFS`. `susfs_init` определена в `fs/susfs.c`, вызов под условием в `KernelSU/kernel/core/init.c`. | `KSU_SUSFS` выключен |
| Device Tree | `arch/arm64/boot/dts/vendor/qcom/munch-sm8250-overlay.dts` включает соседние `munch-sm8250.dtsi` и `munch-sm8250-camera-sensor-mtp.dtsi`. Также существует `arch/arm64/boot/dts/vendor/xiaomi/munch-sm8250-overlay.dts`. Выбор DTB проверять по команде dtbs и содержимому пакета. | `OF=y`, DTB здесь не собирался |
| Сборка и AnyKernel3 | `build.sh` выбирает defconfig устройства, вызывает `apply_ksu_config`, изменяет конфигурацию для ColorOS, собирает Image и DTB. `stage_kernel_image` кладёт образ в `anykernel/kernels/coloros/Image`. Упаковщик копирует `anykernel_template/anykernel.sh` и `anykernel_template/tools/ak3-core.sh`. | Для релиза r2 проверены ZIP и загрузка (см. ниже) |

## Загруженная база ColorOS 17

На munch после ручной установки ZIP r2 ADB подтвердил GNU Build ID `cebb88ccb69473b91268abcca08352bbb1bcc3f5` и `sys.boot_completed=1`. SHA-256 конфигурации запущенного ядра, предыдущего Ki v1.7 и релизного Image совпадает. В релизном профиле включены KSU, SUSFS, SELinux, Seccomp и TSENS. Индекс релиза использует `.kernel-index/coloros17-ci`. Для самостоятельной проверки старой аналитической таблицы явно выбери `--build .kernel-index/build`.

| Подсистема | Наблюдение на загруженной базе |
|---|---|
| BakaSU и SUSFS | В журнале ядра есть события хука BakaSU. В проверенном бинарнике собран SUSFS v2.4.0. Начало загрузки выпало из доступного окна, состояние SUSFS отдельно в рантайме подтвердить не удалось. |
| SELinux и Seccomp | Поле `enforcing` в `/sys/fs/selinux/status` равно 0. Счётчик аудита для наблюдаемого окна содержал 623 записи AVC с `permissive=1`. Seccomp в режиме фильтра (2) у system_server и SystemUI. |
| Термозащита | Зоны CPU/GPU отвечают, датчики и cooling devices зарегистрированы, mi_thermald работает. Служба Android сообщает `HAL Ready: false`. Реакция на перегрев не испытывалась. |
| Vendor | У 11 файлов .ko SHA-256 совпадает с прежней прошивкой. На момент чтения в /proc/modules нет записей. У шести модулей есть импорты, отсутствующие в Module.symvers Ki. |
| Системные службы | Загрузка Android завершена. Zygote, SurfaceFlinger, servicemanager, hwservicemanager, vndservicemanager, vold, audioserver, cameraserver и netd работают. |

Временные окна журналов и ограничения сравнения описаны в отчёте. [Воспроизведение](baseline/README.md) · [Диагностика](baseline/diagnostics.md)

Версии модулей и пересечения с Thermal HAL Fix собраны в [реестре модулей KernelSU](installed-modules.md). Для проверенного в TWRP раздела `vendor_a` подготовлены [исправленный образ, резервная копия и ручной порядок установки и отката](thermal-hal-manual.md). После загрузки проверены [ответы HAL по типам и причина пустой общей выборки](thermal-hal-readout.md).

## Воспроизводимость аналитической сборки

Сборочный каталог — `.kernel-index/build`. Для отсутствующих целей симлинков в checkout использованы только Kconfig в каталоге вывода: `fs/nomount/Kconfig` из NoMount (`kernel/src/Kconfig`, ревизия `dcd77d03e991`), `security/baseband-guard/Kconfig` из Baseband-guard (`Kconfig`, `a54e0dc6cf0a`). Полные ревизии и URL заданы в `.github/workflows/build-sm8250.yml`. Этого достаточно для чтения конфигурации и сборки выбранных объектов. Для сборки самих внешних модулей нужны соответствующие исходники.

После подготовки этих двух файлов и host-зависимостей Kbuild (в том числе bc) команды из корня:

```fish
set args O=.kernel-index/build ARCH=arm64 CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy CROSS_COMPILE=aarch64-linux-gnu- CLANG_FLAGS=--target=aarch64-linux-gnu LLVM_IAS=1
make $args munch_defconfig
make $args -j4 drivers/oplus/oplus_hans.o kernel/sched/walt.o mm/vmscan.o
python3 .agents/skills/kernel-map/scripts/map.py update --build .kernel-index/build
```

Снимок разрешённых параметров хранится в `.kernel-index/config.snapshot`, его SHA-256 и SHA-256 базы команд выдаёт `status`. При сравнении конфигураций учитывай версию компилятора и флаги. Успешная компиляция отдельного объекта не подтверждает линковку Image, попадание в ZIP или выполнение на устройстве.

## Контрольные запросы для этого среза

| Запрос после актуализации | Результат для сверки |
|---|---|
| `query symbol update_task_ravg --path kernel/sched/` | Определение в `walt.c:2130`, прототип и условная реализация в `walt.h`. |
| `query callers balance_pgdat` | `kswapd` в `mm/vmscan.c:6977`. |
| `query refs hans_handler` | Поле `.doit` в `drivers/oplus/oplus_hans.c:142`. |
| `query deps OPLUS_HANS` | Условие `OPLUS_PORT || E404_OPLUS` и выбор `oplus_hans.o` в `drivers/oplus/Makefile`. |

Для HANS clangd выбрал собственную команду AArch64 из базы и построил AST. Полный `--check` этой версии clangd также пробует редакторские преобразования и сообщает об ошибке `SwapBinaryOperands` на макросе `ARRAY_SIZE`. При проверке с `--tweaks=-SwapBinaryOperands` результат — 0 ошибок. Наличие символов `hans_handler`, `update_task_ravg` и `kswapd` в трёх полученных объектах дополнительно проверено через `llvm-nm`.
