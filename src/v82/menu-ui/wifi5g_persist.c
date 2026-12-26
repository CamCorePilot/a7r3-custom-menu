#include "wifi5g_persist.h"

static unsigned int w5gp_strlen(const char *s) {
  unsigned int n = 0;
  while (s[n]) n++;
  return n;
}
static void w5gp_memcpy(char *d, const char *s, unsigned int n) {
  unsigned int i;
  for (i = 0; i < n; i++) d[i] = s[i];
}

#define W5GP_TMP_SUFFIX ".tmp"
#define W5GP_PATH_MAX   120
#define W5GP_WRITE_TRIES 3

int w5gp_save(const struct w5gp_ops *ops, const char *path, uint32_t opt) {
  if (!ops || !path || !path[0] || opt > 2u) return W5GP_EARG;
  char tmp[W5GP_PATH_MAX];
  unsigned int n = w5gp_strlen(path);
  if (n + sizeof(W5GP_TMP_SUFFIX) >= sizeof tmp) return W5GP_EARG;
  w5gp_memcpy(tmp, path, n);
  w5gp_memcpy(tmp + n, W5GP_TMP_SUFFIX, (unsigned int)sizeof(W5GP_TMP_SUFFIX));

  long fd = ops->open(tmp, W5GP_F_WRONLY | W5GP_F_CREAT | W5GP_F_TRUNC, 0644);
  if (fd < 0) return W5GP_EOPEN;

  uint8_t b = (uint8_t)opt;
  long done = 0;
  int rc = W5GP_OK;
  while (done < 1) {
    long r = ops->write(fd, &b + done, 1 - done);
    if (r > 0) { done += r; continue; }
    rc = W5GP_EWRITE; /* r==0 亦视为失败，防死循环 */
    break;
  }
  if (done < 1) { (void)ops->close(fd); (void)ops->unlink(tmp); return rc; }

  if (ops->fsync(fd) < 0) { (void)ops->close(fd); (void)ops->unlink(tmp); return W5GP_EFSYNC; }
  if (ops->close(fd) < 0) { (void)ops->unlink(tmp); return W5GP_ECLOSE; }
  if (ops->rename(tmp, path) < 0) { (void)ops->unlink(tmp); return W5GP_ERENAME; }

  /* 读回校验：不一致报错；文件保留（写入本身已成功，由调用方决定是否重试） */
  long fd2 = ops->open(path, W5GP_F_RDONLY, 0);
  if (fd2 < 0) return W5GP_EVERIFY;
  uint8_t v = 0xffu;
  long r = ops->read(fd2, &v, 1);
  (void)ops->close(fd2);
  if (r != 1 || v != b) return W5GP_EVERIFY;
  return W5GP_OK;
}

int w5gp_load(const struct w5gp_ops *ops, const char *path, uint32_t *opt) {
  if (!ops || !path || !path[0] || !opt) return W5GP_EARG;
  long fd = ops->open(path, W5GP_F_RDONLY, 0);
  if (fd < 0) return W5GP_LD_MISSING;
  uint8_t b = 0xffu;
  long r = ops->read(fd, &b, 1);
  (void)ops->close(fd);
  if (r != 1 || b > 2u) return W5GP_LD_CORRUPT;
  *opt = b;
  return W5GP_LD_OK;
}
