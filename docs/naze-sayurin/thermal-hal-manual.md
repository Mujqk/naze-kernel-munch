# Ручное испытание Qualcomm Thermal HAL на POCO F4

Образ готов для ручного теста на проверенном POCO F4 munch с ColorOS 17 и активным слотом `a`. Резервная копия получена из TWRP до записи каких-либо образов. Команды ниже предназначены для Fish на ноутбуке. Прошивку выполняет владелец.

| Файл | Размер | SHA-256 |
|---|---:|---|
| [Исправленный vendor](../../release/coloros17-munch/thermal-hal/vendor-thermal-test.img) | 945647616 | `cbbb470865f711ea0f41c5dcbcebcc2291026219a3b881f3e530612a09e42ee3` |
| [Оригинальный vendor с телефона](../../release/coloros17-munch/thermal-hal/vendor_a-original-twrp.img) | 945647616 | `0b11f09d8c29867615fef60bb185bc328f39ed5cb343dfb2b66a148cac32c9ff` |

## Проверенная цель

В TWRP свойство `ro.boot.slot_suffix` равно `_a`. Физический `super` — `/dev/block/by-name/super` → `/dev/block/sda29`, 9126805504 байта. Метаданные LP слота 0 описывают группу `qti_dynamic_partitions_a` с разделами `odm_a`, `product_a`, `system_a`, `system_ext_a` и `vendor_a`. У соответствующих разделов группы `b` в этой таблице нет экстентов. Для `vendor_a` выделен один линейный экстент от сектора 15605760 длиной 1846968 секторов по 512 байт. При снятии копии `/dev/block/mapper/vendor_a` указывал на `/dev/block/dm-4`. Номер `dm-4` может измениться между загрузками.

На ноутбуке SHA-256 копии совпал с SHA-256, вычисленным TWRP непосредственно на блочном устройстве. `cmp` подтвердил полное совпадение с исходным vendor из KiProject. У обоих образов прошла полная проверка данных EROFS. Исправленная ФС занимает 944918528 байт, хвост дополнен 729088 нулевыми байтами до точного размера раздела. Для сравнения содержимого в предыдущей проверке у всех 2398 исходных путей совпали данные и метаданные; добавлено пять файлов.

У заводского сервиса режим `0755`, владелец `0:2000`, тип SELinux `hal_thermal_default_exec`. У RC и VINTF XML режим `0644`, `0:0`, тип `vendor_configs_file`; у двух HIDL-библиотек — `0644`, `0:0`, тип `vendor_file`. RC задаёт класс `hal`, службу `android.thermal-hal` и экземпляр `default` для HIDL 1.0 и 2.0; XML объявляет их через hwbinder. Ранее по библиотекам этого телефона разрешились все обязательные ELF-импорты. В recovery повторно проверены байты, атрибуты и зависимости этих же ELF в итоговом образе.

В TWRP до теста наблюдались `verifiedbootstate=orange` и флаги верхнего заголовка `vbmeta_a` равные 2. Для установки используется существующее состояние загрузчика и AVB. Команды относятся только к `vendor_a`; при отказе проверки или записи остановитесь. Загрузку изменённого vendor и работу HAL подтвердит испытание на телефоне.

## 1. Проверить файлы и устройство

Начните в TWRP. Оставьте подключённым только этот телефон. На ноутбуке выполните:

```fish
cd /home/naze/Android/naze-sayurin-kernel/release/coloros17-munch/thermal-hal
sha256sum -c SHA256SUMS
sha256sum -c vendor_a-original-twrp.sha256
adb devices -l
adb -d shell getprop ro.boot.slot_suffix
adb -d shell blockdev --getsize64 /dev/block/mapper/vendor_a
adb -d shell sha256sum /dev/block/mapper/vendor_a
```

Перед **первой установкой** должны совпасть все локальные суммы, USB-цель должна быть `munch` в recovery, слот — `_a`, размер — `945647616`, хеш раздела — из строки оригинала. При несовпадении сохраните текущее состояние и остановитесь.

## 2. Перейти в Fastbootd и проверить раздел

```fish
adb -d reboot fastboot
fastboot devices
fastboot getvar is-userspace
fastboot getvar current-slot
fastboot getvar is-logical:vendor_a
fastboot getvar partition-size:vendor_a
fastboot getvar snapshot-update-status
```

Продолжайте при одном ожидаемом устройстве и значениях `yes`, `a`, `yes`, `0x385d7000` (допустимы ведущие нули), статусе снимков `none`. Если режим, статус обновления или цель не подтверждены, остановитесь перед записью. Способ перехода из recovery и команды для логических разделов описаны в [документации Android Fastbootd](https://source.android.com/docs/core/architecture/bootloader/fastbootd).

## 3. Записать исправленный vendor и сверить его до загрузки Android

```fish
fastboot flash vendor_a vendor-thermal-test.img
```

Дождитесь успешного завершения всей команды. Затем вернитесь в TWRP для чтения записанного раздела:

```fish
fastboot reboot recovery
adb devices -l
adb -d shell getprop ro.boot.slot_suffix
adb -d shell sha256sum /dev/block/mapper/vendor_a
```

Ожидаются `_a` и `cbbb470865f711ea0f41c5dcbcebcc2291026219a3b881f3e530612a09e42ee3`. При совпадении выберите **Reboot → System** в TWRP. При ошибке записи или ином хеше останьтесь в recovery/Fastbootd и перейдите к восстановлению.

## 4. Проверить результат в Android

После полной загрузки и подключения ADB выполните:

```fish
adb -d shell getprop sys.boot_completed
adb -d shell getprop init.svc.android.thermal-hal
adb -d shell getprop init.svc.mi_thermald
adb -d shell 'lshal list -i | grep -F android.hardware.thermal'
adb -d shell dumpsys thermalservice
adb -d shell 'for z in /sys/class/thermal/thermal_zone*; do t=$(cat "$z/type"); case "$t" in cpu-0-0-usr|gpuss-0-usr|gpuss-1-usr|battery) echo "$t $(cat "$z/temp")";; esac; done'
```

Критерии успеха — загрузка завершена, обе init-службы `running`, в HIDL-реестре появился `android.hardware.thermal@2.0::IThermal/default`, Android сообщает `HAL Ready: true` и возвращает правдоподобные температуры. Сопоставьте опубликованные CPU/GPU/батарею с соответствующими зонами, учитывая миллиградусы в sysfs и время между чтениями. Отсутствующий тип датчика запишите отдельно. Если HAL недоступен, проверьте видимость `/vendor/etc/vintf/manifest/android.hardware.thermal@2.0-service.qti.xml` после применения Hybrid Mount и сообщения `init`, `linker`, `hwservicemanager`, `thermal_hal`. Статус ручного AIDL-теста из All-in-One не служит проверкой HIDL.

## Восстановить исходный vendor

Если Android не загрузился, вернитесь в TWRP аппаратным способом. Если вы уже в Fastbootd, оставайтесь в нём. На ноутбуке из того же каталога проверьте `sha256sum -c vendor_a-original-twrp.sha256`. Из TWRP войдите в Fastbootd по шагу 2. Перед записью заново проверьте устройство, режим, слот `a`, логический `vendor_a`, размер и состояние снимков по этому же шагу.

```fish
fastboot flash vendor_a vendor_a-original-twrp.img
```

После успешной записи:

```fish
fastboot reboot recovery
adb devices -l
adb -d shell getprop ro.boot.slot_suffix
adb -d shell sha256sum /dev/block/mapper/vendor_a
```

Откат подтверждён при слоте `_a` и хеше `0b11f09d8c29867615fef60bb185bc328f39ed5cb343dfb2b66a148cac32c9ff`. После совпадения выберите **Reboot → System**. При несовпадении сохраните вывод Fastbootd и оставайтесь в recovery.
