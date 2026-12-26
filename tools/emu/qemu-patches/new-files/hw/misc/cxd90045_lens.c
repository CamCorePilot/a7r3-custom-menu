/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * Sony E-Mount Body-Lens (BL) Physical Bus & Lens Motor Emulator.
 *
 * Hardware contracts derived from av-cam.bin E-Mount BL subsystem
 * (0x63827fb4..0x6382947a, 0x63a59aec..0x63a60660, 0x63d0cb58..0x63d12400),
 * BK4 preset 0x00F9050C/0D (P1.4 lens detect, GIC IRQ 141), and E0648:
 *
 *   1. Mount detect GPIO P1.4 (active-low: 0 = lens attached, 1 = bare mount).
 *   2. E-mount serial controller at UART1 (0xF2001000, size 0x1000, Linux IRQ
 *      0x97 = 151 -> GIC SPI 119).  PrimeCell ID bytes at +0xFE0..+0xFFC MUST
 *      remain 0x00 so Linux's AMBA bus skips uart1 during kernel boot and
 *      assigns ttyAM1 (/dev/ttyBT) to uart3 (0xF2003000)!
 *   3. PL080 DMAC Unit 0 at 0xF0102000 (Linux IRQ 0xAE = 174 -> GIC SPI 142):
 *      - Channel 0 (+0x100): M2P TX from guest RAM to UART1 DR (0xF2001000).
 *      - Channel 1 (+0x120): optional P2M RX from UART1 DR to guest RAM.
 *      - Channel 6 (+0x1C0): preserves E0641 work-dma M2M copy (0x1C491000)
 *        when work-dma=on is also active.
 *   4. Sony E-Mount BL Wire Framing (0x63d0ccc6):
 *      - Start byte:   0xF0
 *      - Length (LE16): N = payload_len + 8 (total wire frame bytes)
 *      - Flags/seq:    byte[3] (bits [2:0] = sequence/type)
 *      - Command ID:   byte[4] (0x01, 0x05, 0x06, 0x09, 0x0A, 0x1C, 0x1D,
 *                      0x1F, 0x3A, 0x3B, 0x3C, 0x41, 0x43, 0x44, 0x49, 0x4A,
 *                      0x5B)
 *      - Payload:      byte[5 .. N-4] (payload_len = N - 8 bytes)
 *      - Checksum16:   byte[N-3 .. N-2] = 16-bit LE sum of byte[1 .. N-4]
 *      - End byte:     byte[N-1] = 0x55
 *   5. Stateful Lens Motors (updated at 1 kHz virtual motor tick):
 *      - Focus stepping/linear motor: position (steps), target, velocity
 *        (steps/ms), limits [0 .. focus_max_steps], in-motion status flag.
 *      - Iris / aperture actuator: current F-number * 100 (e.g. 280 = F2.8)
 *        slewing smoothly toward commanded target aperture.
 *      - Power-zoom / zoom encoder: focal length (mm * 10) slewing smoothly
 *        within [min_focal_mm .. max_focal_mm] on PZ lenses (e.g. SELP1650).
 *      - Optical SteadyShot (OSS) shift stage: X/Y decentering status.
 */

#include "qemu/osdep.h"
#include "qemu/cutils.h"
#include "qapi/error.h"
#include "qapi/visitor.h"
#include "hw/core/sysbus.h"
#include "hw/core/irq.h"
#include "hw/misc/cxd90045_peripherals.h"
#include "migration/vmstate.h"
#include "system/address-spaces.h"
#include "qemu/fifo8.h"
#include "qemu/log.h"
#include "qemu/module.h"
#include "qemu/timer.h"
#include "cpu.h"
#include "qom/object.h"

#include <stdarg.h>
#include <stdlib.h>

/* RM3_LENSLOG=1: bounded timestamped raw lens events to stderr (lab diagnostics only) */
static int lenslog_on(void)
{
    static int v = -1;
    if (v < 0) {
        v = getenv("RM3_LENSLOG") ? 1 : 0;
    }
    return v;
}

static void lenslog_(const char *fmt, ...)
{
    static unsigned lines;
    static int cap = -1;
    va_list ap;
    if (!lenslog_on()) {
        return;
    }
    if (cap < 0) {
        const char *e = getenv("RM3_LENSCAP");
        cap = (e && atoi(e) > 0) ? atoi(e) : 12000;
    }
    if (lines >= (unsigned)cap) {
        return;
    }
    if (++lines == (unsigned)cap) {
        fprintf(stderr, "[lenslog] capped\n");
        return;
    }
    int64_t ms = qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) / 1000000;
    fprintf(stderr, "[lenslog] %lld.%03lld ", (long long)(ms / 1000),
            (long long)(ms % 1000));
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
}


/* RM3_FOCUSLOG=1: uncapped focus-move diagnostics to stderr */
static int focuslog_on(void)
{
    static int v = -1;
    if (v < 0) {
        v = getenv("RM3_FOCUSLOG") ? 1 : 0;
    }
    return v;
}

static void focuslog_(const char *fmt, ...)
{
    if (!focuslog_on()) {
        return;
    }
    int64_t ms = qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) / 1000000;
    fprintf(stderr, "[focuslog] %lld.%03lld ", (long long)(ms / 1000),
            (long long)(ms % 1000));
    va_list ap;
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
}

#define TYPE_CXD90045_EMOUNT_LENS "cxd90045-emount-lens"
OBJECT_DECLARE_SIMPLE_TYPE(Cxd90045LensState, CXD90045_EMOUNT_LENS)

#define LENS_UART1_BASE     0xF2001000ULL
#define LENS_UART1_SIZE     0x00001000ULL
#define LENS_PL080_BASE     0xF0102000ULL
#define LENS_PL080_SIZE     0x00001000ULL

#define LENS_DETECT_LINE    (1 * 32 + 4) /* GPIO P1.4 (active-low) */
#define LENS_RX_FIFO_CAP    2048
#define LENS_TX_BUF_CAP     1024
#define LENS_MOTOR_TICK_NS  (1000 * 1000LL) /* 1 ms motor physics step */

/* PL011-compatible UART1 bit definitions (without PrimeCell IDs at +0xFE0) */
#define UART_DR             0x00
#define UART_RSR            0x04
#define UART_FR             0x18
#define UART_IBRD           0x24
#define UART_FBRD           0x28
#define UART_LCR_H          0x2C
#define UART_CR             0x30
#define UART_IFLS           0x34
#define UART_IMSC           0x38
#define UART_RIS            0x3C
#define UART_MIS            0x40
#define UART_ICR            0x44
#define UART_DMACR          0x48

#define UART_FR_RXFE        0x10u
#define UART_FR_TXFF        0x20u
#define UART_FR_RXFF        0x40u
#define UART_FR_TXFE        0x80u

#define UART_INT_RX         0x10u
#define UART_INT_TX         0x20u
#define UART_INT_RT         0x40u

typedef struct EmountLensSpec {
    const char *id;
    const char *display_name;
    uint16_t lens_id;
    uint16_t min_focal_mm10;  /* mm * 10 (e.g. 160 = 16.0 mm) */
    uint16_t max_focal_mm10;  /* mm * 10 (e.g. 500 = 50.0 mm) */
    uint16_t min_fnum100;     /* F-number * 100 at wide end (e.g. 350 = F3.5) */
    uint16_t max_fnum100;     /* minimum aperture * 100 (e.g. 2200 = F22) */
    int32_t focus_max_steps;
    uint8_t actuator_type;    /* 0 = stepping motor, 1 = linear motor (E0649) */
    bool has_power_zoom;
    bool has_oss;
} EmountLensSpec;

static const EmountLensSpec emount_lens_catalog[] = {
    {
        .id              = "selp1650",
        .display_name    = "E PZ 16-50mm F3.5-5.6 OSS",
        .lens_id         = 0x801Du,
        .min_focal_mm10  = 160,
        .max_focal_mm10  = 500,
        .min_fnum100     = 350,
        .max_fnum100     = 2200,
        .focus_max_steps = 16384,
        .actuator_type   = 0,
        .has_power_zoom  = true,
        .has_oss         = true,
    },
    {
        .id              = "sigma1850",
        .display_name    = "Sigma 18-50mm F2.8 DC DN",
        .lens_id         = 0x8214u,
        .min_focal_mm10  = 180,
        .max_focal_mm10  = 500,
        .min_fnum100     = 280,
        .max_fnum100     = 2200,
        .focus_max_steps = 24000,
        .actuator_type   = 0,
        .has_power_zoom  = false,
        .has_oss         = false,
    },
    {
        .id              = "sel2470gm",
        .display_name    = "FE 24-70mm F2.8 GM",
        .lens_id         = 0x8027u,
        .min_focal_mm10  = 240,
        .max_focal_mm10  = 700,
        .min_fnum100     = 280,
        .max_fnum100     = 2200,
        .focus_max_steps = 32768,
        .actuator_type   = 1,
        .has_power_zoom  = false,
        .has_oss         = false,
    },
    {
        .id              = "fe50f18",
        .display_name    = "FE 50mm F1.8",
        .lens_id         = 0x8028u,
        .min_focal_mm10  = 500,
        .max_focal_mm10  = 500,
        .min_fnum100     = 180,
        .max_fnum100     = 2200,
        .focus_max_steps = 12000,
        .actuator_type   = 0,
        .has_power_zoom  = false,
        .has_oss         = false,
    },
};

struct Cxd90045LensState {
    SysBusDevice parent_obj;
    MemoryRegion uart_mr;
    MemoryRegion dmac_mr;
    qemu_irq uart_irq;
    qemu_irq dmac_irq;
    DeviceState *gpio;
    QEMUTimer *motor_timer;

    const EmountLensSpec *spec;
    bool attached;
    bool work_dma_enabled;

    /* UART1 state */
    uint32_t uart_ibrd;
    uint32_t uart_fbrd;
    uint32_t uart_lcr_h;
    uint32_t uart_cr;
    uint32_t uart_ifls;
    uint32_t uart_imsc;
    uint32_t uart_ris;
    uint32_t uart_dmacr;
    Fifo8 rx_fifo;

    /* Wire TX parser buffer (body -> lens) */
    uint8_t tx_buf[LENS_TX_BUF_CAP];
    uint32_t tx_len;

    /* PL080 DMAC Unit 0 @ 0xF0102000 (8 channels + work-dma ch6 coexistence) */
    uint32_t dmac_regs[LENS_PL080_SIZE >> 2];
    uint32_t dmac_tc_status;
    uint32_t dmac_err_status;

    /* Stateful physical lens motors */
    int32_t focus_pos;
    int32_t focus_target;
    int32_t focus_vel_steps_ms;
    bool focus_moving;

    uint16_t iris_fnum100;
    uint16_t iris_target_fnum100;
    bool iris_moving;

    uint16_t zoom_focal_mm10;
    uint16_t zoom_target_mm10;
    int16_t zoom_speed;
    bool zoom_moving;

    bool oss_active;
    int16_t oss_shift_x;
    int16_t oss_shift_y;

    /* Telemetry */
    uint64_t packets_tx;
    uint64_t packets_rx;
    uint8_t last_opcode;
    int ble_fd, ble_dir;
    int64_t ble_time;
    int32_t ble_origin; QEMUTimer *lc_timer;

    /* RM3_CYCLIC=1: lens-initiated status stream after first exchange */
    QEMUTimer *cyc_timer;
    bool cyc_on;
};

static const EmountLensSpec *lens_lookup_spec(const char *name)
{
    if (!name || !*name || strcmp(name, "none") == 0 ||
        strcmp(name, "off") == 0) {
        return NULL;
    }
    if (strcmp(name, "on") == 0 || strcmp(name, "default") == 0) {
        return &emount_lens_catalog[0];
    }
    for (size_t i = 0; i < ARRAY_SIZE(emount_lens_catalog); i++) {
        if (g_ascii_strcasecmp(name, emount_lens_catalog[i].id) == 0) {
            return &emount_lens_catalog[i];
        }
    }
    return &emount_lens_catalog[0];
}

static uint16_t lens_checksum16(const uint8_t *buf, size_t count)
{
    uint16_t sum = 0;
    for (size_t i = 0; i < count; i++) {
        sum = (uint16_t)(sum + buf[i]);
    }
    return sum;
}

static void lens_sync_mount_gpio(Cxd90045LensState *s)
{
    if (!s->gpio) {
        return;
    }
    /* P1.4 is active-low: 0 = lens mounted, 1 = no lens */
    qemu_set_irq(qdev_get_gpio_in(s->gpio, LENS_DETECT_LINE),
                 (s->attached && s->spec) ? 0 : 1);
}

static void lens_update_uart_irq(Cxd90045LensState *s)
{
    if (!fifo8_is_empty(&s->rx_fifo) && !(s->uart_dmacr & 1)) {
        s->uart_ris |= UART_INT_RX | UART_INT_RT;
    } else {
        s->uart_ris &= ~(UART_INT_RX | UART_INT_RT);
    }
    uint32_t mis = s->uart_ris & s->uart_imsc;
    qemu_set_irq(s->uart_irq, mis != 0 ? 1 : 0);
}

static void lens_update_dmac_irq(Cxd90045LensState *s)
{
    bool pending = (s->dmac_tc_status | s->dmac_err_status) != 0;
    qemu_set_irq(s->dmac_irq, pending ? 1 : 0);
}

/* Try draining RX FIFO into any armed PL080 P2M channel targeting UART1 DR */
static void lens_try_p2m_rx_dma(Cxd90045LensState *s)
{
    if (!(s->dmac_regs[0x030 >> 2] & 1u) || fifo8_is_empty(&s->rx_fifo)) {
        return;
    }
    for (unsigned ch = 0; ch < 8; ch++) {
        if (ch == 6) {
            continue;
        }
        uint32_t base = (0x100u + ch * 0x20u) >> 2;
        uint32_t src  = s->dmac_regs[base + 0];
        uint32_t dst  = s->dmac_regs[base + 1];
        uint32_t ctrl = s->dmac_regs[base + 3];
        uint32_t cfg  = s->dmac_regs[base + 4];
        uint32_t flow = (cfg >> 11) & 0x7u;

        if (!(cfg & 1u) || flow != 2u || src != LENS_UART1_BASE) {
            continue;
        }
        uint32_t sw2 = (ctrl >> 18) & 0x7u;
        uint32_t dw2 = (ctrl >> 21) & 0x7u;
        uint32_t w2 = sw2 > dw2 ? sw2 : dw2;
        uint32_t want = (ctrl & 0x0FFFu) << (w2 > 2u ? 2u : w2);
        uint32_t unit = 1u << MIN(w2,2u);
        uint32_t avail = fifo8_num_used(&s->rx_fifo);
        if(getenv("RM3_RXLOG")) fprintf(stderr,"RXLOG dma_pop %lld %u\n",(long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL),avail);
        want = MIN(want, avail & ~(unit-1u));
        if (!want || !(s->uart_dmacr & 1) || (s->uart_cr & 0x201)!=0x201 || (cfg & (1u<<18))) {
            continue;
        }
        uint8_t tmp[LENS_RX_FIFO_CAP];
        for (uint32_t i = 0; i < want; i++) {
            tmp[i] = fifo8_pop(&s->rx_fifo);
        }
        lenslog_("p2m ch=%u drain=%u dst=%08x", ch, want, dst);
        address_space_write(&address_space_memory, dst,
                            MEMTXATTRS_UNSPECIFIED, tmp, want);
        s->dmac_regs[base + 1] = dst + want;
        ctrl -= want / unit;
        s->dmac_regs[base + 3] = ctrl;
        if (ctrl & 4095) { continue; }
        s->dmac_regs[base + 3] = ctrl & ~0x0FFFu;
        s->dmac_regs[base + 4] = cfg & ~1u;
        if ((ctrl & (1u << 31)) && (cfg & (1u << 15))) {
            s->dmac_tc_status |= (1u << ch);
        }
        lens_update_dmac_irq(s);
    }
}

/* Frame and enqueue a Sony E-mount BL response packet:
 *   0xF0 <len_lo> <len_hi> <flags> <opcode> <payload...> <csum_lo> <csum_hi> 0x55
 */
static bool lens_sent_sel(unsigned id)
{
    const char *ss = getenv("RM3_SENTSEL");
    if (!ss) return false;
    while (*ss) {
        char *end;
        unsigned long v = strtoul(ss, &end, 16);
        if (end != ss && v == id) return true;
        ss = end;
        while (*ss == ',') ss++;
        if (end == ss) break;
    }
    return false;
}

static void lens_send_bl_reply(Cxd90045LensState *s, uint8_t flags,
                               uint8_t opcode, const uint8_t *payload,
                               uint16_t payload_len)
{
    uint16_t total_len = (uint16_t)(payload_len + 8u);
    uint8_t pkt[512];

    if (!s->attached || !s->spec || total_len > sizeof(pkt) ||
        fifo8_num_free(&s->rx_fifo) < total_len) {
        return;
    }

    pkt[0] = 0xF0;
    stw_le_p(&pkt[1], total_len);
    pkt[3] = flags & 0x07u;
    pkt[4] = opcode;
    if (payload_len > 0 && payload) {
        memcpy(&pkt[5], payload, payload_len);
    }
    uint16_t csum = lens_checksum16(&pkt[1], (size_t)payload_len + 4u);
    stw_le_p(&pkt[5 + payload_len], csum);
    pkt[7 + payload_len] = 0x55;

    fifo8_push_all(&s->rx_fifo, pkt, total_len);
    s->packets_rx++;
    timer_mod(s->lc_timer,qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL)+120000);
    if(getenv("RM3_WIRE") && (fifo8_num_used(&s->rx_fifo)!=total_len || !(s->uart_cr&512) || !(s->dmac_regs[0x110>>2]&1)))
        fprintf(stderr,"LATE %lld %u %x %x\n",(long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL),total_len,s->uart_cr,s->dmac_regs[0x110>>2]);
    lenslog_("reply op=%02x len=%u fifo=%u", opcode, total_len,
             fifo8_num_used(&s->rx_fifo));
    if (!s->cyc_on && getenv("RM3_CYCLIC") && s->cyc_timer && s->packets_rx == 1) {
        s->cyc_on = true;
        lenslog_("cyclic stream start");
        timer_mod(s->cyc_timer,
                  qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) + 50 * 1000 * 1000LL);
    }
    lens_try_p2m_rx_dma(s);
    lens_update_uart_irq(s);
}

static uint16_t lens_fill_cyclic_status(Cxd90045LensState *s, uint8_t *out);
static void lens_ble_poll(Cxd90045LensState *s);

static void lens_cyc_tick(void *opaque)
{
    Cxd90045LensState *s = opaque;
    uint8_t rsp[64];

    if (!s->cyc_on || !s->attached || !s->spec) {
        return;
    }
    lens_ble_poll(s);  /* fx226: BLE key pipe must drain on lens-side cyclic tick */
    if ((s->uart_cr & 0x201)==0x201)
        lens_send_bl_reply(s, 0, 0x41, rsp, lens_fill_cyclic_status(s, rsp));
    {
        static unsigned cn;
        if (cn < 2000) {
            lenslog_("cyc push n=%u pos=%d mv=%d", cn, s->focus_pos, s->focus_moving);
            cn++;
        }
    }
    timer_mod(s->cyc_timer,
              qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) + 50 * 1000 * 1000LL);
}

static void lens_schedule_motors(Cxd90045LensState *s)
{
    if (s->focus_moving || s->iris_moving || s->zoom_moving) {
        timer_mod(s->motor_timer,
                  qemu_clock_get_ns(QEMU_CLOCK_VIRTUAL) + LENS_MOTOR_TICK_NS);
    }
}

static void lens_motor_tick(void *opaque)
{
    Cxd90045LensState *s = opaque;

    if (!s->spec) {
        s->focus_moving = false;
        s->iris_moving = false;
        s->zoom_moving = false;
        return;
    }

    if (s->focus_moving) {
        int32_t step = s->focus_vel_steps_ms ? abs(s->focus_vel_steps_ms) : 32;
        int32_t diff = s->focus_target - s->focus_pos;
        if (abs(diff) <= step) {
            s->focus_pos = s->focus_target;
            s->focus_moving = false;
            focuslog_("FOCUS arrive pos=%d", s->focus_pos);
        } else {
            s->focus_pos += (diff > 0) ? step : -step;
        }
    }

    if (s->iris_moving) {
        int32_t diff = (int32_t)s->iris_target_fnum100 - (int32_t)s->iris_fnum100;
        if (abs(diff) <= 20) {
            s->iris_fnum100 = s->iris_target_fnum100;
            s->iris_moving = false;
        } else {
            s->iris_fnum100 = (uint16_t)((int32_t)s->iris_fnum100 +
                                         (diff > 0 ? 20 : -20));
        }
    }

    if (s->zoom_moving) {
        int32_t step = s->zoom_speed ? MAX(1, abs(s->zoom_speed)) : 4;
        int32_t diff = (int32_t)s->zoom_target_mm10 - (int32_t)s->zoom_focal_mm10;
        if (abs(diff) <= step) {
            s->zoom_focal_mm10 = s->zoom_target_mm10;
            s->zoom_moving = false;
        } else {
            s->zoom_focal_mm10 = (uint16_t)((int32_t)s->zoom_focal_mm10 +
                                            (diff > 0 ? step : -step));
        }
    }

    lens_schedule_motors(s);
}

static void lens_start_focus_move(Cxd90045LensState *s, int32_t target,
                                  int32_t vel_steps_ms, bool relative)
{
    if (!s->spec) {
        return;
    }
    int32_t dst = relative ? (s->focus_pos + target) : target;
    dst = CLAMP(dst, 0, s->spec->focus_max_steps);
    s->focus_target = dst;
    s->focus_vel_steps_ms = vel_steps_ms ? vel_steps_ms : 64;
    s->focus_moving = (s->focus_pos != s->focus_target);
    lens_schedule_motors(s);
}

/* Fill the cyclic lens status record (position, iris, zoom, motor busy bits) */
static uint16_t lens_fill_cyclic_status(Cxd90045LensState *s, uint8_t *out)
{
    memset(out, 0, 32);
    if (!s->spec) {
        return 32;
    }
    uint8_t status_bits = 0x01u; /* bit 0 = lens initialized/ready */
    if (s->focus_moving) {
        status_bits |= 0x02u;
    }
    if (s->iris_moving) {
        status_bits |= 0x04u;
    }
    if (s->zoom_moving) {
        status_bits |= 0x08u;
    }
    if (s->oss_active) {
        status_bits |= 0x10u;
    }
    out[0] = status_bits;
    out[1] = s->spec->actuator_type;
    stw_le_p(&out[2], s->spec->lens_id);
    stl_le_p(&out[4], (uint32_t)s->focus_pos);
    stl_le_p(&out[8], (uint32_t)s->focus_target);
    stw_le_p(&out[12], s->zoom_focal_mm10);
    stw_le_p(&out[14], s->iris_fnum100);
    stw_le_p(&out[16], (uint16_t)s->oss_shift_x);
    stw_le_p(&out[18], (uint16_t)s->oss_shift_y);
    stl_le_p(&out[20], (uint32_t)s->spec->focus_max_steps);
    return 32;
}

/* Optional high-level remote-key model. No frame counts, menu phase or trace input.
 * Velocity 250 model units per guest second is an experimental calibration. */
int rm3_exposure_position = 6000;
static void lens_ble_poll(Cxd90045LensState *s)
{
    if(s->ble_fd<0) return;
    int64_t now=qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL);
    if(s->ble_dir){
        int32_t delta=MIN((now-s->ble_time)/4, s->spec->focus_max_steps);
        lens_start_focus_move(s,s->ble_origin+s->ble_dir*delta,2,false);
    }
    uint32_t msg[4];
    while(read(s->ble_fd,msg,sizeof(msg))==sizeof(msg)) {
        int dir=msg[0]==0x1c000009?1:msg[0]==0x1c00000a?-1:0;
        fprintf(stderr,"BLE %lld key=%08x state=%u pos=%d target=%d\n",(long long)now,msg[0],msg[2],s->focus_pos,s->focus_target);
        if(dir && msg[2] && dir!=s->ble_dir) {
            s->ble_origin=s->focus_pos;
            s->ble_time=now;
            s->ble_dir=dir;
        } else if(dir && !msg[2] && dir==s->ble_dir) {
            s->ble_dir=0;
        }
    }
}

/* Execute one decoded BL command from av-cam (E0648 1st-gen + 2nd-gen opcodes) */
static void lens_handle_bl_command(Cxd90045LensState *s, uint8_t flags,
                                   uint8_t opcode, const uint8_t *pay,
                                   uint16_t pay_len)
{
    uint8_t rsp[504];
    memset(rsp, 0, sizeof(rsp));

    s->last_opcode = opcode;
    s->packets_tx++;

    if (!s->attached || !s->spec) {
        return;
    }

    lens_ble_poll(s);
    if(pay_len && pay[0]==0x19 && pay_len>=2 && pay[1]==3) rm3_exposure_position=s->focus_pos;
    if(pay_len && pay[0]==0x19 && pay_len>=2 && pay[1]==3)
        fprintf(stderr,"CAPTURE_REQ %lld pos=%d moving=%d\n",(long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL),s->focus_pos,s->focus_moving);
    if (pay_len && getenv("RM3_WIRE")) {
        fprintf(stderr,"WIRE %lld %02x %02x",(long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL),flags,opcode);
        for(int i=0;i<pay_len;i++) fprintf(stderr," %02x",pay[i]);
        fprintf(stderr,"\n");
    }
    {
        static const uint16_t tx[]={0,33,0,21,14,0,0,2,9,5,17,3,2,2,2,2,2,5,259,2,16,1032,2,0,11,2,3,6,1,5,5,14,2,3,3,15,17,2,2,6,2,1,1,2,1,1,3,3,15,450,8,21,24,2,8,8,12,8,24,8,8,24,9,2,0,4,0,12,4,20,4,0,0,8,12,3,8,24,4,8,8,33,16,12,16,0,0,0,0,0,56,5,0}, rx[]={0,33,8,0,0,255,255,35,202,12,17,3,2,2,2,2,2,5,259,33,2,2,2,3,9,2,0,11,2,2,2,2,0,2,3,2,8,17,5,6,36,0,0,2,65,2,3,0,7,410,8,0,24,40,8,8,12,16,24,492,4,64,12,66,2,4,6,8,4,4,0,4,4,4,8,2,8,8,4,0,61,33,12,16,4,33,6,6,4,4,56,6,7};
        unsigned off=0, n=0;
        while(off<pay_len){
            unsigned id=pay[off];
            if(id>=ARRAY_SIZE(tx)||!tx[id]||off+tx[id]>pay_len||n+(id==3?97:id==4?40:rx[id])>sizeof(rsp)){
                lenslog_("unhandled id=%02x off=%u n=%u",id,off,n);
                return;
            }
            lenslog_("id=%02x tx=%u rx=%u",id,tx[id],rx[id]);
            uint8_t *r=rsp+n;
            if(rx[id]) r[0]=id;
            if(id==3 || id==4) r[0]=id+2;
            if(id==1) {r[1]=0xff;r[2]=0xff;r[3]=0xff;r[4]=0xff;r[5]=0xff;r[6]=0xff;r[7]=0x08;r[8]=0x40;}
            /* P1 hypothesis: ack 2nd-gen cycle records by echoing their data fields */
            if ((id == 0x41 || id == 0x42 || id == 0x44 ||
                 (id >= 0x45 && id <= 0x48)) && rx[id] > 1 && tx[id] > 1) {
                unsigned en = tx[id] - 1;
                if (en > (unsigned)rx[id] - 1) {
                    en = (unsigned)rx[id] - 1;
                }
                memcpy(r + 1, pay + off + 1, en);
            }
            if (getenv("RM3_NATIVE_PROBE")) {
                if (id == 1) {
                    r[9] = 0xff;  /* 0x41..0x48 all supported (all-of gate at fn 0x6388a9b8) */
                    r[10] = 0x03; /* 0x49,0x4a */
                }
                if (id != 3 && id != 4 && id != 0x2f) {
                    fprintf(stderr, "BLREC %lld %02x", (long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL), id);
                    for (unsigned j=1; j<tx[id]; j++) fprintf(stderr," %02x",pay[off+j]);
                    fprintf(stderr,"\n");
                }
            }
            if(id==7){r[1]=1;stw_le_p(r+3,s->spec->lens_id);r[10]=1;
                const char*l7=getenv("RM3_L7B25"); if(l7) r[25]=(uint8_t)atoi(l7);}
            if(getenv("RM3_SENTINEL2") && id==1){
                for(unsigned bo=11;bo+4<=32;bo+=4) stw_le_p(r+bo, 0xDEAD4000u + ((bo-11)>>2));
            }
            /* fx203: record 8 reply byte10=1 by default -> uc_FocusActuatorType 0x2286
             * (2nd-gen AF protocol via 0x45/0x46, factor 2623 not set). Evidence: libObj
             * 0xa262f6/0xa2d2d4 field tables (raw==0 -> 0x2285, raw!=0 -> 0x2286),
             * fx196/197/198 dynamic single-field probes, fx201/202 native drive.
             * RM3_R8B override below still wins when set. */
            if(id==8 && rx[id]>10) r[10]=1;
            /* fx186 R11: env-gated single-byte override for record 8 reply (minimal
             * single-field probe of the 0xC06A parser mapping, struct[0x76]<->payload[5]). */
            { const char*r8b=getenv("RM3_R8B"); if(r8b && id==8){ const char*t=r8b; while(*t){ int off=(int)strtol(t,(char**)&t,10); if(*t==':'){ t++; int val=(int)strtol(t,(char**)&t,10); if(off>=1&&off<(int)rx[id]-1) r[off]=(uint8_t)val; } if(*t==',')t++; } } }
            if((getenv("RM3_SENTINEL") || lens_sent_sel(id)) && (id==7||id==8||id==9||id==0x3f)){
                for(unsigned wi=0;wi+4<=(unsigned)rx[id]-1;wi+=4){
                    unsigned bo=1+wi;
                    if(id==7 && ((bo==1)||(bo>=3&&bo<=6)||(bo==10))) continue;
                    /* fx188: env-gated skip of specific 4-byte words (bisect fx183 trigger) */
                    if(id==8){ const char*sk=getenv("RM3_R8SKIP"); if(sk){ const char*t=sk; bool skip=false;
                        while(*t){ int v=(int)strtol(t,(char**)&t,10); if(v==(int)(wi>>2)) skip=true; if(*t==',')t++; }
                        if(skip) continue; } }
                    stw_le_p(r+bo, 0xDEAD0000u + id*64u + (wi>>2));
                }
            }
            if(id==0xa) memcpy(r,pay+off,17);
            if(id==0xb) r[1]=pay[off+1];
            /* R10 P4: native BL record 0x1d focus drive (delta,spd); delta!=0 ->
             * relative focus move, delta==0 -> stop. Feedback via 0x41 cyclic. */
            if(id==0x1d && tx[id]>=5){
                int16_t d1=(int16_t)lduw_le_p(pay+off+1);
                int16_t d2=(int16_t)lduw_le_p(pay+off+3);
                lens_start_focus_move(s,(int32_t)d1,0,true);
                r[1]=s->focus_moving?1:0;
                lenslog_("1d d1=%d d2=%d pos=%d tgt=%d mv=%d",d1,d2,
                         s->focus_pos,s->focus_target,s->focus_moving);
                focuslog_("1D d1=%d d2=%d pos=%d tgt=%d mv=%d",d1,d2,
                          s->focus_pos,s->focus_target,s->focus_moving);
            }
            /* fx201: env-gated 2nd-gen 0x45/0x46 focus-drive protocol (R8B=10:1 mode). */
            if(id==0x46 && !getenv("RM3_NOAF4546") && tx[id]>=4){
                int16_t t46=(int16_t)lduw_le_p(pay+off+1);
                lens_start_focus_move(s,(int32_t)t46,0,false);
                r[1]=s->focus_moving?1:0;
                lenslog_("46 tgt=%d pos=%d mv=%d",(int)t46,s->focus_pos,s->focus_moving);
                focuslog_("46 tgt=%d pos=%d mv=%d",(int)t46,s->focus_pos,s->focus_moving);
            }
            if(id==0x45 && !getenv("RM3_NOAF4546") && tx[id]>=20){
                focuslog_("45 p4=%02x p5=%02x p6=%02x pos=%d",pay[off+4],pay[off+5],pay[off+6],s->focus_pos);
            }
            if(id==0x3f && getenv("RM3_PAD")){
                unsigned ext=atoi(getenv("RM3_PAD"));
                if(n+ext<sizeof(rsp)){memset(rsp+n,0x77,ext); n+=ext;}
            }
            off+=tx[id]; n+=id==3?97:id==4?40:rx[id];
        }
        if(n) lens_send_bl_reply(s,flags,flags==1&&pay[0]==4?(opcode==0xef?0:opcode+1):opcode,rsp,n);
        return;
    }
}

/* Feed one byte written to UART1 DR (either CPU PIO or PL080 M2P DMA) */
static void lens_feed_tx_byte(Cxd90045LensState *s, uint8_t b)
{
    if (s->tx_len == 0 && b != 0xF0) {
        static unsigned hunt;
        if (hunt < 64 || !(hunt % 256)) {
            lenslog_("hunt drop %02x n=%u", b, hunt);
        }
        hunt++;
        return; /* Hunt for start-of-frame 0xF0 */
    }
    if (s->tx_len < sizeof(s->tx_buf)) {
        s->tx_buf[s->tx_len++] = b;
    } else {
        s->tx_len = 0;
        return;
    }

    if (s->tx_len >= 3) {
        uint16_t frame_len = lduw_le_p(&s->tx_buf[1]);
        if (frame_len < 8 || frame_len > sizeof(s->tx_buf)) {
            lenslog_("frame bad-len %u head=%02x", frame_len, s->tx_buf[0]);
            s->tx_len = 0;
            return;
        }
        if (s->tx_len == frame_len) {
            uint16_t pay_len = (uint16_t)(frame_len - 8u);
            uint16_t want_csum = lens_checksum16(&s->tx_buf[1], pay_len + 4u);
            uint16_t got_csum = lduw_le_p(&s->tx_buf[5 + pay_len]);

            {
                static unsigned fd;
                if (fd < 60) {
                    char hx[3 * 128 + 1];
                    unsigned lim = frame_len < 128 ? frame_len : 128;
                    for (unsigned i = 0; i < lim; i++) {
                        static const char hdt[] = "0123456789abcdef";
                        hx[3 * i] = hdt[s->tx_buf[i] >> 4];
                        hx[3 * i + 1] = hdt[s->tx_buf[i] & 15];
                        hx[3 * i + 2] = ' ';
                    }
                    hx[3 * lim] = 0;
                    lenslog_("framehex len=%u %s", frame_len, hx);
                    fd++;
                }
            }
            if (s->tx_buf[frame_len - 1] == 0x55 && want_csum == got_csum) {
                lenslog_("frame len=%u op=%02x fl=%02x ok", frame_len,
                         s->tx_buf[4], s->tx_buf[3]);
                lens_handle_bl_command(s, s->tx_buf[3], s->tx_buf[4],
                                       &s->tx_buf[5], pay_len);
            } else {
                lenslog_("frame len=%u op=%02x BAD tail=%02x csum=%04x/%04x",
                         frame_len, s->tx_buf[4], s->tx_buf[frame_len - 1],
                         got_csum, want_csum);
            }
            s->tx_len = 0;
        }
    }
}

static uint64_t lens_uart1_read(void *opaque, hwaddr off, unsigned size)
{
    Cxd90045LensState *s = opaque;
    uint32_t v = 0;

    switch (off & ~3ULL) {
    case UART_DR:
        if (getenv("RM3_RXLOG") && !fifo8_is_empty(&s->rx_fifo)) fprintf(stderr,"RXLOG pio_read %lld\n",(long long)qemu_clock_get_ms(QEMU_CLOCK_VIRTUAL));
        if (!fifo8_is_empty(&s->rx_fifo)) {
            static unsigned rr;
            v = fifo8_pop(&s->rx_fifo);
            if (rr < 200 || !(rr % 64)) {
                lenslog_("rxrd %02x n=%u", v, rr);
            }
            rr++;
            lens_update_uart_irq(s);
        }
        break;
    case UART_RSR:
        v = 0;
        break;
    case UART_FR:
        v = UART_FR_TXFE |
            (fifo8_is_empty(&s->rx_fifo) ? UART_FR_RXFE : 0u) |
            (fifo8_is_full(&s->rx_fifo) ? UART_FR_RXFF : 0u);
        break;
    case UART_IBRD:  v = s->uart_ibrd; break;
    case UART_FBRD:  v = s->uart_fbrd; break;
    case UART_LCR_H: v = s->uart_lcr_h; break;
    case UART_CR:    v = s->uart_cr; break;
    case UART_IFLS:  v = s->uart_ifls; break;
    case UART_IMSC:  v = s->uart_imsc; break;
    case UART_RIS:   v = s->uart_ris; break;
    case UART_MIS:   v = s->uart_ris & s->uart_imsc; break;
    case UART_DMACR: v = s->uart_dmacr; break;
    default:
        /* +0xFE0..+0xFFC MUST read 0 so Linux AMBA skips uart1! */
        v = 0;
        break;
    }
    return v;
}

static void lens_uart1_write(void *opaque, hwaddr off, uint64_t val,
                             unsigned size)
{
    Cxd90045LensState *s = opaque;
    uint32_t v = (uint32_t)val;

    switch (off & ~3ULL) {
    case UART_DR: {
        uint8_t cb = (uint8_t)(v & 0xFFu);
        static unsigned cw;
        if (cw < 200 || !(cw % 64)) {
            lenslog_("cpuw %02x n=%u", cb, cw);
        }
        cw++;
        lens_feed_tx_byte(s, cb);
        s->uart_ris |= UART_INT_TX;
        lens_update_uart_irq(s);
        break;
    }
    case UART_RSR:
        break;
    case UART_IBRD:  s->uart_ibrd = v & 0xFFFFu; lenslog_("uart ibrd=%u", s->uart_ibrd); break;
    case UART_FBRD:  s->uart_fbrd = v & 0x3Fu; lenslog_("uart fbrd=%u", s->uart_fbrd); break;
    case UART_LCR_H: s->uart_lcr_h = v & 0xFFu; break;
    case UART_CR:    s->uart_cr = v & 0xFFFFu; lenslog_("uart cr=%04x", s->uart_cr); lens_try_p2m_rx_dma(s); lens_update_uart_irq(s); break;
    case UART_IFLS:  s->uart_ifls = v & 0x3Fu; break;
    case UART_IMSC:
        s->uart_imsc = v & 0x7FFu;
        lenslog_("uart imsc=%03x", s->uart_imsc);
        lens_update_uart_irq(s);
        break;
    case UART_ICR:
        s->uart_ris &= ~(v & 0x7FFu);
        lens_update_uart_irq(s);
        break;
    case UART_DMACR:
        s->uart_dmacr = v & 0x07u;
        lenslog_("uart dmacr=%u", s->uart_dmacr);
        lens_try_p2m_rx_dma(s);
        break;
    default:
        break;
    }
}

static const MemoryRegionOps lens_uart1_ops = {
    .read = lens_uart1_read,
    .write = lens_uart1_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 1, .max_access_size = 4 },
    .impl = { .min_access_size = 1, .max_access_size = 4 },
};

/* PL080 DMAC Unit 0 @ 0xF0102000: supports BL M2P/P2M on ch0..5 + E0641 ch6 */
static uint64_t lens_dmac_read(void *opaque, hwaddr off, unsigned size)
{
    Cxd90045LensState *s = opaque;

    switch (off) {
    case 0x000: /* DMACIntStatus */
        return s->dmac_tc_status | s->dmac_err_status;
    case 0x004: /* DMACIntTCStatus */
        return s->dmac_tc_status;
    case 0x00C: /* DMACIntErrorStatus */
        return s->dmac_err_status;
    case 0x01C: /* DMACEnbldChns (synchronous completion -> ch6 clear) */
        return s->dmac_regs[0x01C >> 2] & ~0x40u;
    default:
        return s->dmac_regs[off >> 2];
    }
}

static void lens_dmac_run_channel(Cxd90045LensState *s, unsigned ch)
{
    uint32_t base = (0x100u + ch * 0x20u) >> 2;
    uint32_t src  = s->dmac_regs[base + 0];
    uint32_t dst  = s->dmac_regs[base + 1];
    uint32_t lli  = s->dmac_regs[base + 2];
    uint32_t ctrl = s->dmac_regs[base + 3];
    uint32_t cfg  = s->dmac_regs[base + 4];
    lenslog_("run2 ch=%u src=%08x dst=%08x lli=%08x ctrl=%08x cfg=%08x",
             ch, src, dst, lli, ctrl, cfg);

    if (!(s->dmac_regs[0x030 >> 2] & 1u)) {
        return;
    }

    /* Preserve E0641 work-dma channel 6 M2M copy when work_dma_enabled */
    if (ch == 6 && s->work_dma_enabled) {
        if ((ctrl & 0xFFFFF000u) == 0x1C491000u && ((src | dst) & 3u) == 0) {
            uint32_t words = (ctrl & 0xFFFu) ? (ctrl & 0xFFFu) : 0x1000u;
            uint8_t buf[4096];
            lenslog_("m2m ch6 words=%u src=%08x dst=%08x", words, src, dst);
            for (uint32_t off = 0, rem = words * 4u; rem > 0; ) {
                uint32_t chunk = MIN(rem, (uint32_t)sizeof(buf));
                address_space_read(&address_space_memory, src + off,
                                   MEMTXATTRS_UNSPECIFIED, buf, chunk);
                address_space_write(&address_space_memory, dst + off,
                                    MEMTXATTRS_UNSPECIFIED, buf, chunk);
                off += chunk;
                rem -= chunk;
            }
        }
        s->dmac_regs[base + 4] = 0;
        return;
    }

    uint32_t flow = (cfg >> 11) & 0x7u;
    uint32_t count = ctrl & 0x0FFFu;
    uint32_t sw = (ctrl >> 18) & 0x7u;
    uint32_t dw = (ctrl >> 21) & 0x7u;
    uint32_t width = sw > dw ? sw : dw;       /* bytes = count << max(st,dt) width */
    uint32_t nbytes = count << (width > 2u ? 2u : width);

    if (flow == 1u && dst == LENS_UART1_BASE && nbytes > 0) {
        /* M2P TX from guest RAM buffer to E-Mount UART1 DR */
        uint8_t buf[4096];
        lenslog_("m2p ch=%u src=%08x count=%u sw=%u dw=%u nbytes=%u", ch, src,
                 count, sw, dw, nbytes);
        for (uint32_t off = 0, rem = nbytes; rem > 0; ) {
            uint32_t chunk = MIN(rem, (uint32_t)sizeof(buf));
            address_space_read(&address_space_memory, src + off,
                               MEMTXATTRS_UNSPECIFIED, buf, chunk);
            for (uint32_t i = 0; i < chunk; i++) {
                lens_feed_tx_byte(s, buf[i]);
            }
            off += chunk;
            rem -= chunk;
        }
        lenslog_("m2p done ch=%u", ch);
        s->dmac_regs[base + 0] = src + nbytes;
        s->dmac_regs[base + 3] = ctrl & ~0x0FFFu;
        s->dmac_regs[base + 4] = cfg & ~1u;
        if ((ctrl & (1u << 31)) || (cfg & (1u << 15))) {
            s->dmac_tc_status |= (1u << ch);
            lens_update_dmac_irq(s);
        }
    } else if (flow == 2u && src == LENS_UART1_BASE) {
        /* P2M RX from UART1 DR: drain immediately if bytes already queued */
        lens_try_p2m_rx_dma(s);
    }
}

static void lens_dmac_write(void *opaque, hwaddr off, uint64_t val,
                            unsigned size)
{
    Cxd90045LensState *s = opaque;
    uint32_t v = (uint32_t)val;

    switch (off) {
    case 0x008: /* DMACIntTCClear */
        s->dmac_tc_status &= ~v;
        lens_update_dmac_irq(s);
        return;
    case 0x010: /* DMACIntErrClr */
        s->dmac_err_status &= ~v;
        lens_update_dmac_irq(s);
        return;
    default:
        break;
    }

    s->dmac_regs[off >> 2] = v;

    if (off == 0x030) {
        lenslog_("dmac enable=%08x", v);
    }
    if (off >= 0x100 && off < 0x200) {
        static unsigned rw;
        if (rw < 1500) {
            uint64_t pc = current_cpu ? (uint64_t)current_cpu->mem_io_pc : ~0ULL;
            lenslog_("regw off=%03x val=%08x pc=%08x n=%u", (unsigned)off, v,
                     (unsigned)pc, rw);
            rw++;
        }
    }
    if (off >= 0x100 && off < 0x200 && ((off - 0x100) & 0x1F) == 0x10) {
        unsigned ch = (unsigned)((off - 0x100) >> 5);
        if (v & 1u) {
            lenslog_("dmac run ch=%u cfg=%08x", ch, v);
            lens_dmac_run_channel(s, ch);
        }
    }
}

static const MemoryRegionOps lens_dmac_ops = {
    .read = lens_dmac_read,
    .write = lens_dmac_write,
    .endianness = DEVICE_LITTLE_ENDIAN,
    .valid = { .min_access_size = 4, .max_access_size = 4 },
};

static void lens_reset(DeviceState *dev)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(dev);

    timer_del(s->motor_timer); timer_del(s->lc_timer);
    if (s->cyc_timer) {
        timer_del(s->cyc_timer);
    }
    s->cyc_on = false;
    fifo8_reset(&s->rx_fifo);
    s->tx_len = 0;
    s->uart_ibrd = 0;
    s->uart_fbrd = 0;
    s->uart_lcr_h = 0;
    s->uart_cr = 0x0300;
    s->uart_ifls = 0x12;
    s->uart_imsc = 0;
    s->uart_ris = 0;
    s->uart_dmacr = 0;
    memset(s->dmac_regs, 0, sizeof(s->dmac_regs));
    s->dmac_tc_status = 0;
    s->dmac_err_status = 0;

    s->ble_dir=0; s->focus_pos = s->spec ? s->spec->focus_max_steps/2 : 0;
    s->focus_target = s->focus_pos;
    s->focus_vel_steps_ms = 64;
    s->focus_moving = false;
    s->iris_fnum100 = s->spec ? s->spec->min_fnum100 : 350;
    s->iris_target_fnum100 = s->iris_fnum100;
    s->iris_moving = false;
    s->zoom_focal_mm10 = s->spec ? s->spec->min_focal_mm10 : 160;
    s->zoom_target_mm10 = s->zoom_focal_mm10;
    s->zoom_speed = 0;
    s->zoom_moving = false;
    s->oss_active = s->spec ? s->spec->has_oss : false;
    s->oss_shift_x = 0;
    s->oss_shift_y = 0;

    lens_sync_mount_gpio(s);
    lens_update_uart_irq(s);
    lens_update_dmac_irq(s);
}

static void lens_lc_complete(void *opaque)
{
    Cxd90045LensState *s=opaque;
    if(s->gpio) qemu_set_irq(qdev_get_gpio_in(s->gpio,38),1);
}
static void lens_realize(DeviceState *dev, Error **errp)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(dev);

    fifo8_create(&s->rx_fifo, LENS_RX_FIFO_CAP);
    s->lc_timer=timer_new_ns(QEMU_CLOCK_VIRTUAL,lens_lc_complete,s); s->motor_timer = timer_new_ns(QEMU_CLOCK_VIRTUAL, lens_motor_tick, s);
    s->cyc_timer = timer_new_ns(QEMU_CLOCK_VIRTUAL, lens_cyc_tick, s);
    memory_region_init_io(&s->uart_mr, OBJECT(dev), &lens_uart1_ops, s,
                          "cxd90045.emount-uart1", LENS_UART1_SIZE);
    memory_region_init_io(&s->dmac_mr, OBJECT(dev), &lens_dmac_ops, s,
                          "cxd90045.emount-pl080", LENS_PL080_SIZE);
    sysbus_init_mmio(SYS_BUS_DEVICE(dev), &s->uart_mr);
    sysbus_init_mmio(SYS_BUS_DEVICE(dev), &s->dmac_mr);
    sysbus_init_irq(SYS_BUS_DEVICE(dev), &s->uart_irq);
    sysbus_init_irq(SYS_BUS_DEVICE(dev), &s->dmac_irq);
}

static char *lens_get_model(Object *obj, Error **errp)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(obj);
    return g_strdup(s->spec ? s->spec->id : "none");
}

static bool lens_get_attached(Object *obj, Error **errp)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(obj);
    return s->attached && s->spec != NULL;
}

static void lens_set_attached(Object *obj, bool val, Error **errp)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(obj);

    if (s->attached != val) {
        s->attached = val;
        lens_sync_mount_gpio(s);
    }
}

static bool lens_get_oss(Object *obj, Error **errp)
{
    return CXD90045_EMOUNT_LENS(obj)->oss_active;
}

static void lens_get_u64(Object *obj, Visitor *v, const char *name,
                         void *opaque, Error **errp)
{
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(obj);
    uint64_t val = 0;

    if (strcmp(name, "focus-position") == 0) {
        val = (uint64_t)s->focus_pos;
    } else if (strcmp(name, "focus-target") == 0) {
        val = (uint64_t)s->focus_target;
    } else if (strcmp(name, "aperture-f100") == 0) {
        val = s->iris_fnum100;
    } else if (strcmp(name, "zoom-focal-mm10") == 0) {
        val = s->zoom_focal_mm10;
    } else if (strcmp(name, "bl-packets-tx") == 0) {
        val = s->packets_tx;
    } else if (strcmp(name, "bl-packets-rx") == 0) {
        val = s->packets_rx;
    }
    visit_type_uint64(v, name, &val, errp);
}

static int lens_post_load(void *opaque, int version_id)
{
    Cxd90045LensState *s = opaque;

    if (s->tx_len > sizeof(s->tx_buf)) {
        return -EINVAL;
    }

    /*
     * Re-drive the GPIO/IRQ lines from the restored state with the device's own
     * helpers.  VMSTATE_TIMER_PTR already restores any saved motor_timer
     * deadline, so only fallback-arm if a motor is moving and not yet pending,
     * or stop the timer if all motors are idle.
     */
    lens_sync_mount_gpio(s);
    lens_update_uart_irq(s);
    lens_update_dmac_irq(s);
    if (s->focus_moving || s->iris_moving || s->zoom_moving) {
        if (!timer_pending(s->motor_timer)) {
            lens_schedule_motors(s);
        }
    } else {
        timer_del(s->motor_timer);
    }
    return 0;
}

/*
 * VMState (E0791): UART1 config/status, the BL TX parser, the PL080 register
 * file/status words, the motor positions and the telemetry are migrated.
 * Deliberately excluded:
 *   - spec: pointer into the static emount_lens_catalog[] selected by the
 *     machine's emount-lens property at creation time; a snapshot must be
 *     loaded with the same lens model (the machine recreates it identically).
 *   - attached: migrated (it is QOM-writable at runtime and gates replies).
 *   - gpio / uart_irq / dmac_irq / uart_mr / dmac_mr: board wiring, not state.
 *   - work_dma_enabled: migrated; it changes channel-6 behaviour, so restore
 *     the value the snapshot was taken with.
 */
static const VMStateDescription vmstate_cxd90045_emount_lens = {
    .name = TYPE_CXD90045_EMOUNT_LENS,
    .version_id = 1,
    .minimum_version_id = 1,
    .post_load = lens_post_load,
    .fields = (const VMStateField[]) {
        VMSTATE_BOOL(attached, Cxd90045LensState),
        VMSTATE_BOOL(work_dma_enabled, Cxd90045LensState),
        VMSTATE_UINT32(uart_ibrd, Cxd90045LensState),
        VMSTATE_UINT32(uart_fbrd, Cxd90045LensState),
        VMSTATE_UINT32(uart_lcr_h, Cxd90045LensState),
        VMSTATE_UINT32(uart_cr, Cxd90045LensState),
        VMSTATE_UINT32(uart_ifls, Cxd90045LensState),
        VMSTATE_UINT32(uart_imsc, Cxd90045LensState),
        VMSTATE_UINT32(uart_ris, Cxd90045LensState),
        VMSTATE_UINT32(uart_dmacr, Cxd90045LensState),
        VMSTATE_FIFO8(rx_fifo, Cxd90045LensState),
        VMSTATE_UINT8_ARRAY(tx_buf, Cxd90045LensState, LENS_TX_BUF_CAP),
        VMSTATE_UINT32(tx_len, Cxd90045LensState),
        VMSTATE_UINT32_ARRAY(dmac_regs, Cxd90045LensState,
                             LENS_PL080_SIZE >> 2),
        VMSTATE_UINT32(dmac_tc_status, Cxd90045LensState),
        VMSTATE_UINT32(dmac_err_status, Cxd90045LensState),
        VMSTATE_INT32(focus_pos, Cxd90045LensState),
        VMSTATE_INT32(focus_target, Cxd90045LensState),
        VMSTATE_INT32(focus_vel_steps_ms, Cxd90045LensState),
        VMSTATE_BOOL(focus_moving, Cxd90045LensState),
        VMSTATE_UINT16(iris_fnum100, Cxd90045LensState),
        VMSTATE_UINT16(iris_target_fnum100, Cxd90045LensState),
        VMSTATE_BOOL(iris_moving, Cxd90045LensState),
        VMSTATE_UINT16(zoom_focal_mm10, Cxd90045LensState),
        VMSTATE_UINT16(zoom_target_mm10, Cxd90045LensState),
        VMSTATE_INT16(zoom_speed, Cxd90045LensState),
        VMSTATE_BOOL(zoom_moving, Cxd90045LensState),
        VMSTATE_BOOL(oss_active, Cxd90045LensState),
        VMSTATE_INT16(oss_shift_x, Cxd90045LensState),
        VMSTATE_INT16(oss_shift_y, Cxd90045LensState),
        VMSTATE_UINT64(packets_tx, Cxd90045LensState),
        VMSTATE_UINT64(packets_rx, Cxd90045LensState),
        VMSTATE_UINT8(last_opcode, Cxd90045LensState),
        VMSTATE_TIMER_PTR(motor_timer, Cxd90045LensState),
        VMSTATE_END_OF_LIST()
    }
};

static void lens_class_init(ObjectClass *klass, const void *data)
{
    DeviceClass *dc = DEVICE_CLASS(klass);

    dc->vmsd = &vmstate_cxd90045_emount_lens;
    dc->realize = lens_realize;
    device_class_set_legacy_reset(dc, lens_reset);
    object_class_property_add_str(klass, "lens-model", lens_get_model, NULL);
    object_class_property_add_bool(klass, "lens-attached",
                                   lens_get_attached, lens_set_attached);
    object_class_property_add_bool(klass, "oss-active", lens_get_oss, NULL);
    object_class_property_add(klass, "focus-position", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
    object_class_property_add(klass, "focus-target", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
    object_class_property_add(klass, "aperture-f100", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
    object_class_property_add(klass, "zoom-focal-mm10", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
    object_class_property_add(klass, "bl-packets-tx", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
    object_class_property_add(klass, "bl-packets-rx", "uint64",
                              lens_get_u64, NULL, NULL, NULL);
}

static const TypeInfo lens_info = {
    .name          = TYPE_CXD90045_EMOUNT_LENS,
    .parent        = TYPE_SYS_BUS_DEVICE,
    .instance_size = sizeof(Cxd90045LensState),
    .class_init    = lens_class_init,
};

static void lens_register_types(void)
{
    type_register_static(&lens_info);
}
type_init(lens_register_types)

static void lens_body_pin(void *opaque,int line,int level)
{
    Cxd90045LensState *s=opaque;
    lenslog_("body pin=%d level=%d",line,level);
    if(line==7 && level && s->uart_cr && s->uart_ibrd) return;
    qemu_set_irq(qdev_get_gpio_in(s->gpio, line==7 ? 38 : 74),level);
}

DeviceState *cxd90045_emount_lens_create(MachineState *machine,
                                         MemoryRegion *sysmem,
                                         qemu_irq uart1_irq,
                                         qemu_irq dmac_irq,
                                         DeviceState *gpio,
                                         const char *lens_model,
                                         bool work_dma_enabled)
{
    DeviceState *dev = qdev_new(TYPE_CXD90045_EMOUNT_LENS);
    Cxd90045LensState *s = CXD90045_EMOUNT_LENS(dev);

    s->ble_fd = -1;
    if(getenv("RM3_BLE_PIPE")) {
        s->ble_fd=open(getenv("RM3_BLE_PIPE"),O_RDONLY|O_NONBLOCK);
        if(s->ble_fd<0) g_error("cannot open lab key FIFO");
    }
    s->gpio = gpio;
    if(getenv("RM3_HS")) {
        qdev_connect_gpio_out_named(gpio,"out",71,qemu_allocate_irq(lens_body_pin,s,7));
        qdev_connect_gpio_out_named(gpio,"out",75,qemu_allocate_irq(lens_body_pin,s,11));
    }
    s->spec = lens_lookup_spec(lens_model);
    s->attached = (s->spec != NULL);
    s->work_dma_enabled = work_dma_enabled;

    object_property_add_child(OBJECT(machine), "cxd90045-emount-lens",
                              OBJECT(dev));
    sysbus_realize_and_unref(SYS_BUS_DEVICE(dev), &error_fatal);
    sysbus_mmio_map_overlap(SYS_BUS_DEVICE(dev), 0, LENS_UART1_BASE, 1);
    sysbus_mmio_map_overlap(SYS_BUS_DEVICE(dev), 1, LENS_PL080_BASE, 1);
    sysbus_connect_irq(SYS_BUS_DEVICE(dev), 0, uart1_irq);
    sysbus_connect_irq(SYS_BUS_DEVICE(dev), 1, dmac_irq);
    lens_reset(dev);
    return dev;
}
