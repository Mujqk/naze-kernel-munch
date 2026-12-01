# Naze-Sayurin v0.1 для POCO F4 munch

Тег `naze-sayurin-v0.1-baseline` хранит вручную установленный ZIP r2, его контрольную сумму, конфигурацию Image, входные данные сборки и два исправления AnyKernel3. Коммит исходного ядра Ki v1.7 — `687458ff66fc7759d0b415924c49f1ed5bc0fc82`. На телефоне и в собранном vmlinux совпал GNU Build ID `cebb88ccb69473b91268abcca08352bbb1bcc3f5`. [Результаты диагностики](diagnostics.md)

## Получение проверенного ZIP

Команды Fish извлекают пакет из локальной базы Git и проверяют его SHA-256.

```fish
set tag naze-sayurin-v0.1-baseline
set zip Naze-Sayurin-Ki-v1.7-ColorOS17-munch-r2.zip
git show "$tag:release/coloros17-munch/$zip" > /tmp/$zip
echo "0e6a2b7fd476edee9fde801b38548b8abdcbf08715daa601734481fbcec64db0  /tmp/$zip" | sha256sum -c -
```

## Пересборка из исходников

Используй отдельный checkout тега и полностью инициализированный подмодуль KernelSU с историей и тегами. Скрипт создаёт новый рабочий каталог, извлекает исходное дерево по закреплённому SHA, накладывает CI-патч и собирает Image, модули, оба профиля DTB, DTBO и ZIP. В конце он проверяет SHA-256 каждого релизного артефакта. Целевой хост — Linux x86_64 со штатными зависимостями Kbuild из `.github/workflows/build-sm8250.yml`, GNU tar, zstd и Python. Версии инструментов и содержимое ZIP приведены в [lock.json](lock.json).

```fish
set work (mktemp -d)
git clone --branch naze-sayurin-v0.1-baseline --recurse-submodules --no-hardlinks . "$work/source"
cd "$work/source"
set base docs/naze-sayurin/baseline
set archive "$work/neutron-clang-06092026.tar.zst"
curl -fL https://github.com/Neutron-Toolchains/clang-build-catalogue/releases/download/06092026/neutron-clang-06092026.tar.zst -o "$archive"
and echo "531083928c8e37f6b31e324dbfd0b5a8323f989b1c57ff2c1368b889b5b1bd30  $archive" | sha256sum -c -
and mkdir "$work/neutron"
and tar -xf "$archive" -C "$work/neutron"
and python3 "$base/rebuild.py" "$work/build" "$work/neutron" > "$work/build.log" 2>&1
```

Результаты лежат в `$work/build/artifacts/`. Для уже подготовленных зависимостей параметры `--nomount`, `--baseband` и `--anykernel` принимают абсолютные пути к локальным Git-репозиториям. Можно отдельно проверить ZIP из checkout командой `sha256sum -c docs/naze-sayurin/baseline/ZIP.sha256`.

| Вход сборки | Закреплённое состояние |
|---|---|
| BakaSU | `548d1dda060ca198823d8808804d01f5209ef4a9` + `.github/ci-patches/bakasu.patch` |
| NoMount | `dcd77d03e9912f397a586d7da81694d1628f170e` |
| Baseband-guard | `a54e0dc6cf0aff4dd87fec49644a02d2eb612905` |
| AnyKernel3 | kvsnr113/AnyKernel3 `a51e6471a538913604a8deb9c88932fb6263e64c`, шаблоны Ki, installer.patch, twrp-devicecheck.patch |
| Neutron Clang и LLD 24 | Релиз 06092026, LLVM `f42c87ba2c70219b1f4ad1f031a5b6a1ea6603fb` |
| munch.config | SHA-256 `72fc070ce8ce0b4e7c921e51171a636eee2af0c950a7d7642b5ddca62d8b5425` |

Для побайтового совпадения скрипт задаёт две исходные метки времени (compile.h и встроенный initramfs), номер сборки, имя узла и путь, записанный ассемблером в Image. Упаковщик выставляет исходные времена и права ZIP-записей. Список файлов и сжимаемые данные берутся из закреплённых исходников установщика и заново собранных артефактов.

## Подмодуль и откат

Gitlink указывает на `548d1dda`. В рабочем подмодуле поверх этого HEAD применён существующий патч Ki, как в сборке с версией `v4.2.0-rc3-548d1dda-dirty`. Изменённые и новые файлы этого патча видны в `git -C KernelSU status`. Для проверки применённого патча из корня проекта выполни `git -C KernelSU apply --reverse --check ../.github/ci-patches/bakasu.patch`.

Локальная ветка подмодуля `naze-sayurin-pre-baseline-rc3` указывает на прежний чистый `239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb`. Его можно открыть в отдельном дереве Fish-командой ниже. Это сохраняет рабочую базу и доступ к прежним исходникам одновременно.

```fish
git -C KernelSU worktree add --detach ../bakasu-rc3-rollback 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb
```

Чтобы вернуть исходное состояние прямо в рабочем подмодуле, сначала сверь его изменения с CI-патчем и сохрани любые последующие собственные правки. Для состояния, описанного в этом отчёте, последовательность такая.

```fish
git -C KernelSU apply --reverse --check ../.github/ci-patches/bakasu.patch
and git -C KernelSU apply --reverse ../.github/ci-patches/bakasu.patch
and git -C KernelSU switch --detach naze-sayurin-pre-baseline-rc3
```
