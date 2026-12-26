/* Play 1.6.0: the firmware layouts its two images share (RT1062 and Kinetis K66: one source tree, one ABI; read back
 * on the virtual K66) where they differ from the Play+'s. The layouts every board shares: src/layout.h. Included by
 * rt1062/target.h and k66/target.h. Verified in docs/RE_NOTES.md ("Play 1.6.0 port"). */
#ifndef PLAY160_H
#define PLAY160_H

#define APP_MENU_CTX 0x2e90 /* the menu controller (layout.h MENU_CTX_*) inside the app */
#define PM_VARIATIONS 0x158 /* variation manager within APP_PATMGR */
#define APP_PATMGR 0x2e60   /* pattern manager inside the app (app ctor 0x600407f4 -> pm ctor 0x6005162c) */
#define UI_TOAST 0x144      /* UI manager: toast widget for fw_toast_show (Play+: 0x148) */
#define UI_CUR_SCREEN 0x2fc /* UI manager: currently shown screen (Play+: 0x300) */
#define UIM_CHROME_SHIFT 4  /* UI manager: chrome slot fields 4 bytes lower than on the Play+ (chrome.c) */
#define EXPORT_STEMS 10     /* File > Export stems: TRACK1..8, DELAY, REVERB */
#define BEAT_SLICER         /* analyse resident mono samples, using spare stream memory */
#define ST_MAXCH 1          /* channels a pool sample keeps: the Play loads every sample mono (its loader clamps them to 1) */

/* the playing buffer and the sample reader (mod.c): track t's step k at BUF_STEP0 + t x BUF_TRACK_STRIDE + k x
 * BUF_STEP_SIZE */
#define INST_PITCH 0x198    /* the sample instrument's pitch: s32 base in cents (note x 100 - 6000, set at note on, RT
                             * 0x60076258); the Note target (5) adds to it */
#define BUF_STEP0 0x138
#define BUF_TRACK_STRIDE 0xba8
#define RD_START 0x28      /* frames, low .. high (swapped for reverse) */
#define RD_END 0x2c
#define RD_BLOCK0 0x30     /* the same / 128 */
#define RD_BLOCK1 0x34
#define RD_REVERSE 0x39    /* u8 */
#define RD_STEP 0x3c       /* pitch step (float, frames a frame) */
#define RD_POS 0x44        /* frame now */
#define RD_ATTACK_END 0x58 /* block the fade in ends */
#define RD_DECAY_START 0x5c
#define RD_GAIN 0x60       /* 16.16, this block */
#define RD_LEVEL 0x52      /* s16: the output level the block ramps from (to RD_GAIN x the volume), stored back */

/* sample-track filter node (svf.c, RE_NOTES "Audio engines"): in the sample instrument at SVF_IN_INST */
#define SVF_IN_INST 0x140
#define SVF_MODE 0x3c    /* u8 stock mode (0 off, 1 LP, 2 HP); +1 last rendered (svf.c), +3 active */
#define SVF_DRIVE 0x40   /* overdrive amount (int, != 0 = on) */
#define SVF_CHANS 1      /* channel states at +0x28, 16 bytes each */
#define READER_BITS 0x66 /* u8, the sample reader's padding before the filter node (mask +0x64, node +0x68): the Bit Depth
                          * value (svf.c cfw_crush_bits) */

#endif
