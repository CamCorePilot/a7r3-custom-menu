#!/bin/bash
awk '/^#if|^#endif|^#else|wait4_/{printf "%d: %s\n", NR, $0}' ~/emu/fx224-src/menu-ui/product.c | head -60