#include <stdio.h>
#include <qemu-plugin.h>
QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;
static uint64_t n;
static void tb(qemu_plugin_id_t id, struct qemu_plugin_tb *t) { qemu_plugin_register_vcpu_tb_exec_inline(t, QEMU_PLUGIN_INLINE_ADD_U64, &n, qemu_plugin_tb_n_insns(t)); }
static void fin(qemu_plugin_id_t id, void *u) { fprintf(stderr, "%lu\n", (unsigned long)n); }
QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id, const qemu_info_t *i, int c, char **v) { qemu_plugin_register_vcpu_tb_trans_cb(id, tb); qemu_plugin_register_atexit_cb(id, fin, 0); return 0; }
