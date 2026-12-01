# Состояние проекта

Обновлено 2026-12-01T11:38:43+00:00

## Последняя задача

Подтверждена вручную загруженная база Naze-Sayurin v0.1 для POCO F4 с ColorOS 17. Выполнены диагностика ADB только для чтения, привязка исходников, чистая пересборка и сохранение пакета в локальном Git.

## Git

- HEAD `c1e6bc41a3835ae5a02d9bd63082ef34af573f69`, ветка `naze-sayurin`.
- Рабочая ревизия `548d1dda060ca198823d8808804d01f5209ef4a9 KernelSU (v4.2.0-rc3-88-g548d1dda)`.
- Gitlink `548d1dda060ca198823d8808804d01f5209ef4a9 KernelSU (v4.2.0-rc3-88-g548d1dda)`.

## Результат

- Тег naze-sayurin-v0.1-baseline указывает на c1e6bc41a3835ae5a02d9bd63082ef34af573f69. Код Ki взят из 687458ff66fc7759d0b415924c49f1ed5bc0fc82. Локальный ZIP r2 находится в release/coloros17-munch/ и в дереве тега. SHA-256 0e6a2b7fd476edee9fde801b38548b8abdcbf08715daa601734481fbcec64db0. Автор созданных объектов Codex <codex@localhost>, поскольку пользовательская идентичность Git не настроена. Ничего не отправлено на удалённый сервер.
- Снимок ADB подтверждает плату munch, ColorOS V17.0.0, активный слот _a и sys.boot_completed=1. GNU Build ID cebb88ccb69473b91268abcca08352bbb1bcc3f5 совпал с релизным vmlinux. Версия ядра и toolchain те же, что в Ki v1.7 27 ноября, метка нового ядра 1 декабря 17:02:50 +06. SHA-256 новой и прежней фактической конфигурации и конфига из Image — 72fc070ce8ce0b4e7c921e51171a636eee2af0c950a7d7642b5ddca62d8b5425.
- Gitlink родителя и HEAD подмодуля совпали на 548d1dda060ca198823d8808804d01f5209ef4a9. Рабочий патч .github/ci-patches/bakasu.patch применяется так же, как в исходном CI. Ветка подмодуля naze-sayurin-pre-baseline-rc3 хранит предыдущее состояние 239e1e8871b8. Изменённые файлы внутри подмодуля ожидаемы. Базовый коммит не меняет функциональные исходники ядра. Точные зависимости, инструменты, конфиг, установщик и порядок отката сохранены в docs/naze-sayurin/baseline/.
- Точные данные диагностики и границы сравнения — docs/naze-sayurin/baseline/diagnostics.md. Обновлена docs/naze-sayurin/architecture.md. Работают основные службы Android. У BakaSU видны события хука, у system_server и SystemUI Seccomp=2. Зоны CPU/GPU активны, mi_thermald работает.
- Изменения .gitignore, AGENTS.md, локальных навыков и реестра oplus-stubs.md существовали до задачи. Первоначальные два отчёта в docs/naze-sayurin/handoffs/ сохраняются для цепочки ссылок. Этот отчёт фиксирует HEAD тега перед отдельным коммитом передачи состояния.

## Файлы задачи

- KernelSU
- docs/naze-sayurin/architecture.md
- docs/naze-sayurin/baseline/README.md
- docs/naze-sayurin/baseline/ZIP.sha256
- docs/naze-sayurin/baseline/diagnostics.md
- docs/naze-sayurin/baseline/installer.patch
- docs/naze-sayurin/baseline/lock.json
- docs/naze-sayurin/baseline/munch.config
- docs/naze-sayurin/baseline/package.py
- docs/naze-sayurin/baseline/rebuild.py
- docs/naze-sayurin/baseline/twrp-devicecheck.patch
- release/coloros17-munch/Naze-Sayurin-Ki-v1.7-ColorOS17-munch-r2.zip
- KernelSU/kernel/feature/avc_spoof.c
- KernelSU/kernel/feature/avc_spoof.h
- KernelSU/kernel/feature/hide_bootloader.c
- KernelSU/kernel/feature/hide_bootloader.h
- KernelSU/kernel/feature/mount_view_filter.c
- KernelSU/kernel/feature/mount_view_filter.h
- KernelSU/kernel/feature/netisolate.c
- KernelSU/kernel/feature/netisolate.h
- KernelSU/uapi/netisolate.h
- KernelSU/kernel/Kbuild
- KernelSU/kernel/Kconfig
- KernelSU/kernel/core/init.c
- KernelSU/kernel/feature/dynamic_manager.c
- KernelSU/kernel/feature/sucompat.c
- KernelSU/kernel/manager/apk_sign.c
- KernelSU/kernel/manager/manager_sign.h
- KernelSU/kernel/manager/pkg_observer.c
- KernelSU/kernel/manager/throne_tracker.c
- KernelSU/kernel/policy/allowlist.c
- KernelSU/kernel/policy/feature.c
- KernelSU/kernel/supercall/dispatch.c
- KernelSU/uapi/feature.h
- KernelSU/uapi/supercall.h
- STATUS.md
- docs/naze-sayurin/handoffs/0bb2643b391d6471ca84eb513ae4d434517390614163a77424350597c81c9fdb.md
- docs/naze-sayurin/handoffs/afe13911a1bb280755c197719e79ff4963fc55fb9eb6839ce5dfc8eb62acd13f.md
- docs/naze-sayurin/handoffs/bd87368eaf44af1950a03ae01e412e832a1cdb0ffa330403790b3056fc8cc8df.md
- .kernel-index/adb/baseline-v01/config.gz
- .kernel-index/adb/baseline-v01/details.txt
- .kernel-index/adb/baseline-v01/followup.txt
- .kernel-index/adb/baseline-v01/kernel.notes
- .kernel-index/adb/baseline-v01/log-thermal.txt
- .kernel-index/adb/baseline-v01/snapshot.txt
- .kernel-index/adb/tmpfwb8ybqq/summary.txt
- .kernel-index/baseline-clean.log

## Проверки

- kernel-map инкрементально обновлён для релизного O=.kernel-index/coloros17-ci, 4077 единиц трансляции. После смены подмодуля проверены config KSU_SUSFS и symbol susfs_init. kernel-build check подтвердил KSU, SUSFS, SELinux, Seccomp и TSENS. Манифест .kernel-index/build-runs/20261201-173300-9z2i5m04/manifest.json.
- Проверено содержимое 706 отслеживаемых и неигнорируемых файлов рабочего BakaSU и фактического сборочного checkout, включая режимы и ссылки. Оба отпечатка cf9f6f502936afc6d33461cdf7d0227718c0fe7448c59742d11923e6dbc4f912. Обратный git apply --check успешен.
- Пересборка с нуля в другом пути из закреплённых ревизий и повторная упаковка завершены с кодом 0. Побайтно совпали Image, 13 .ko, DTB stock и OC, munch-sm8250-overlay.dtbo, dtbo.img и ZIP r2. Полный лог .kernel-index/baseline-clean.log. У kernel-build verify прошли проверки Image, DTB и CRC ZIP. SHA-256 ZIP из git show тега также совпал.
- На телефоне использовались текущие права ADB shell. Диагностика опирается на /sys/kernel/notes, /proc/config.gz, dmesg, хеши vendor, procfs, sysfs, dumpsys и состояние init. Локальные снимки .kernel-index/adb/baseline-v01/ и .kernel-index/adb/tmpfwb8ybqq/; прежние сведения .kernel-index/adb/coloros17/.

## Известные ограничения

- SELinux Permissive по enforcing=0 в странице статуса и 623 сообщениям AVC permissive=1 в выборке. Android Thermal HAL спустя несколько минут после загрузки возвратил HAL Ready: false, кэш температур пуст, одна зона soc disabled. Прежних эквивалентных замеров нет. Аппаратный троттлинг под нагрузкой не испытывался.
- Наблюдались ошибки Binder и I²C/NFC -107. В первом окне одно неспецифическое совпадение с фильтром серьёзных сообщений; контекст вытеснен. В повторном окне 7636 строк после 206-й секунды — 0 совпадений и 0 ошибок линковки модулей. Значение tainted=4. Начало загрузки и вызов инициализации SUSFS в буфере недоступны.
- Хеши всех 11 .ko vendor совпадают со старым снимком, при наблюдении ни один не был загружен. Прежняя статическая несовместимость шести файлов с экспортами ядра сохраняется. Подгрузка для проверки не выполнялась.

## Следующие шаги

- При дальнейшей работе сначала выяснить источник режима SELinux и недоступности thermal HAL средствами чтения, сопоставив boot/vendor с известным рабочим Ki при наличии сравнимых данных. Для воспроизведения использовать docs/naze-sayurin/baseline/README.md и lock.json.

[Предыдущий STATUS](docs/naze-sayurin/handoffs/0bb2643b391d6471ca84eb513ae4d434517390614163a77424350597c81c9fdb.md)
