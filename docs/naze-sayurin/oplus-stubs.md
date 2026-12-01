# Реестр интерфейсов Oplus

Срез `687458ff66fc`. Основание классификации — цепочка регистрация узла → таблица операций → наблюдаемый эффект обработчика. Основной файл `drivers/oplus/oplus_stub_nodes.c`, инициализация `oplus_stub_nodes_init`, ключ `CONFIG_OPLUS_STUB_NODES` и внешнее условие в `drivers/oplus/Makefile`. Статус относится к конкретной операции.

| Статус | Интерфейс | Проверенное поведение |
|---|---|---|
| Подтверждена заглушка | `/proc/oplus_frame_boost/ctrl`, `fbg_pid`; `/proc/oplus_binder/async_ux_enable`, `ux_flag` | Регистрация с `dummy_sink_fops`. Запись возвращает count, ioctl возвращает 0 без обработки аргументов. |
| Подтверждена заглушка | `sched_assist/ux_task`, `ux_task_app`, `sched_assist_scene` в дереве `oplus_scheduler` | `dummy_sink_fops` ведёт к тем же операциям. Для `inherit_ux` и `sched_assist_enabled` используется `dummy_one_fops`, чтение константы. |
| Подтверждена фиксированная выдача | `oplus_frame_boost/fbg_fps`, `sched_assist/sf_target_time` | `fbg_fps_read` возвращает «120», `sf_target_time_read` — «16666666». Обе таблицы принимают запись через `dummy_sink_write`. |
| Подтверждена заглушка | Proc-узлы HANS `hans_ctrl`, `hans_type`, `pkg_list` | Узлы зарегистрированы с `dummy_sink_fops`. В отдельном `drivers/oplus/oplus_hans.c` проверка сообщения и отправка ответов через `genlmsg_unicast` имеют реальный эффект. |
| Подтверждена заглушка | Display sysfs `hbm`, `seed` | `__ATTR` связывает их с `oplus_display_zero_show` и `oplus_display_dummy_store`. Запись возвращает число байтов. |
| Подозрение на настройку без потребителя | sysctl `fbg/frame_boost_enabled`, `fbg/slide_min_util` | `proc_dointvec` действительно меняет локальные int. У этих двух static-переменных найдены только объявление и привязка к таблице. Для подтверждения эффекта на кадры нужен потребитель состояния. |
| Частичная реализация | `shell_temp_fops` | `shell_temp_read` запрашивает `POWER_SUPPLY_PROP_TEMP` и использует запасное значение при ошибке. `shell_temp_write` поглощает запись. |

Для новой записи сохрани конкретный узел, обработчик, путь регистрации, условие Kbuild и основание классификации. Проверку на устройстве фиксируй отдельно от статического вывода.
