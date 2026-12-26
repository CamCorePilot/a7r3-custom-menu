#ifndef A7R3_WIFI5G_PERSIST_H
#define A7R3_WIFI5G_PERSIST_H
#include <stdint.h>

/* Wi-Fi 5GHz 选项持久化：文件操作全部经 ops 注入。
 * 设备端（product.c）用 tsc 系统调用适配；宿主测试用内存文件系统模拟短写/错误路径。
 * 写入流程：临时文件 -> 全量写校验 -> fsync -> close 校验 -> rename 原子替换 -> 读回校验；
 * 任一步失败即返回错误且不触碰旧文件，调用方保留上次有效值。 */
struct w5gp_ops {
  long (*open)(const char *path, int flags, int mode);
  long (*read)(int fd, void *buf, long len);
  long (*write)(int fd, const void *buf, long len);
  long (*fsync)(int fd);
  long (*close)(int fd);
  long (*rename)(const char *from, const char *to);
  long (*unlink)(const char *path);
};

/* 与目标平台一致的 open 标志（ARM EABI/Linux 数值） */
#define W5GP_F_RDONLY 0
#define W5GP_F_WRONLY 1
#define W5GP_F_CREAT  64
#define W5GP_F_TRUNC  512

#define W5GP_OK       0
#define W5GP_EARG    -1   /* 参数非法或选项越界：未写任何文件 */
#define W5GP_EOPEN   -2   /* 临时文件打开失败 */
#define W5GP_EWRITE  -3   /* 短写或写入错误 */
#define W5GP_EFSYNC  -4   /* fsync 失败 */
#define W5GP_ECLOSE  -5   /* close 失败（数据可能未落盘） */
#define W5GP_ERENAME -6   /* 原子替换失败 */
#define W5GP_EVERIFY -7   /* 读回校验不一致 */

#define W5GP_LD_OK      0
#define W5GP_LD_MISSING -1  /* 文件不存在：用默认值，不算错误 */
#define W5GP_LD_CORRUPT -2  /* 短读或内容越界：用默认值，不覆盖文件 */

int w5gp_save(const struct w5gp_ops *ops, const char *path, uint32_t opt);
int w5gp_load(const struct w5gp_ops *ops, const char *path, uint32_t *opt);

#endif
