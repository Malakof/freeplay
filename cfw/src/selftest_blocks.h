/* selftest.c's blocks: a person making music, as a script. Each block is data: 4-byte steps {op, a, b, wait} run by one
 * small interpreter (run_ops), waits in 20 ms units (a human's: each wait and each key / pad hold gets a few ms of
 * seeded jitter); C steps (calls[]) do what data can't say: the menus by their labels, stock's dialogs, the pack, a
 * Fill with its fallback, a sample by its name, the per-visit choices (C_PICK -> the block's variables V0..V7), the
 * clean-up after each block (c_home). Included by selftest.c only.
 *
 * The keys pressed are FreePlay's controls as they are now (user, 2026-12-07): Shift + a side key latches a knob page's
 * extra value (the knob / encoder turn it; the key again or Back lets go), the Start / End page's Shift + top latches
 * ENGINE; the Chance page's Shift + top / bottom = the previous / next pair; a held trig + knob = a p-lock, a held step +
 * the encoder click = a lock trig; Back on the home toggles stock's Live Rec, in a knob view it closes the view. */

/* the keys and knobs (layout.h BTN_*, RE_NOTES "Knob ids -> pages") */
#define K_FILL 1  /* stock: Fill (Shift: Delete Steps) */
#define K_PAT 2   /* stock: the pattern screen (Shift: bank 1 / 2) */
#define K_RND 4   /* stock: on the Randomize page, apply */
#define K_COPY 5  /* stock: Copy (Shift: Paste) */
#define KN_NOTE 1
#define KN_SMP 2
#define KN_FX 3
#define KN_CH 4
#define KN_TEMPO 5
#define KN_VOL 6
#define KN_SE 7
#define KN_DRIVE 8
#define KN_RND 9
#define KN_LEN 10
#define KN_FILT 11
#define KN_ENV 12
#define KN_REP 13
#define C_MUTE 16 /* the side pads: mute, solo, variations, select (SELECT_COL) */
#define C_SOLO 17
#define C_VAR 18
#define PERF_MODE (CTRL_MODE + 0x24) /* Perform's pad mode object (RE_NOTES "Pad modes") */
#define MODE_VAR 0x118               /* step mode: the rows in variation view (bit = track) */
#define MODE_SOLO 0x120              /* step mode: the solo mask */
#define MODE_KB 0x14                 /* step mode: its small keyboard (+4 shown; iso.c SM_KB) */

enum {
    O_END,   /* the block's end */
    O_TAP,   /* key a, a human tap (held 60-120 ms) */
    O_DOWN,  /* key a pressed (held until O_UP) */
    O_UP,    /* key a released */
    O_SHK,   /* Shift + key a: Shift down, the key tapped, Shift up */
    O_PAD,   /* pad: row a, column b, tapped */
    O_ROW,   /* the block's track: row a (its select pad tapped) */
    O_PDN,   /* pad row a, column b pressed and held (until O_PUP) */
    O_PUP,   /* the held pad released */
    O_KNOB,  /* knob a touched, turned by (s8)b (0: only touched; RD: -8..8), let go */
    O_SWEEP, /* knob a touched, turned by (s8)b one click every 40 ms, let go: a hand's sweep */
    O_ENC,   /* the encoder by (s8)b (RD: -6..6) */
    O_ENCTO, /* the encoder to the top of its list, then down a */
    O_TAPN,  /* key a tapped b times */
    O_LOOP,  /* back to the block's step a, b times in all (b 0: 2..5, random) */
    O_SKIP,  /* skip the next a steps with probability b % */
    O_UNLESS, /* skip the next a steps unless b holds (CO_*) */
    O_PLAY,  /* playback on (a 1) / stopped (a 0): Play tapped only when it differs */
    O_BAR,   /* wait for a bars of track 1 (2.5 s a bar when stopped) */
    O_NOP,   /* only the wait */
    O_CALL,  /* C step a (calls[]), argument b: it returns its wait itself (0 = done, go on) */
};
#define S(op, a, b, w) op, (u8)(a), (u8)(b), (u8)(w)
#define W(ms) ((ms) / 20)
#define V(i) (0x80 + (i)) /* a: the block's variable i; b too (deltas never reach -121) */
#define RD 0x88           /* b: a random amount */
#define RR 0xff           /* a: a random row 0..7 */
#define CR 0xfe           /* a: the block's row */
#define RK 0xfd           /* a: a random lock knob */
#define CT 0xff           /* b: a column with a trig on the row */
#define CE 0xfe           /* b: an empty column */
#define CL 0xfd           /* b: the column pressed last */
#define CA 0xfc           /* b: any column */
enum { CO_TRIGS, CO_EMPTY, CO_V0 }; /* O_UNLESS: the row has trigs / has none / V0 != 0 */

static const u8 lock_knobs[] = {KN_NOTE, KN_FX, KN_VOL, KN_SE, KN_DRIVE, KN_FILT, KN_ENV, KN_REP}; /* a trig's parameters */

/* ---- the song as it is (the shown pattern) ---------------------------------------------------------------------- */
struct song {
    u16 trigs, chance, tl; /* trigs; with a chance (pair 1 or 2 / 3); lock trigs */
    u16 tmask, lfo;        /* tracks with trigs; LFO routes */
};
static void *pview(struct st *s) { return PTR((char *)s->app + APP_CTRL + CTRL_SEL, SEL_PVIEW); }
static u32 mask_at(const u8 *st) { return st[STEP_MASK] | st[STEP_MASK + 1] << 8 | st[STEP_MASK + 2] << 16 | (u32)st[STEP_MASK + 3] << 24; }
static const u8 *step_at(void *pv, u32 t, u32 k) { return (const u8 *)pv + BUF_STEP0 + t * BUF_TRACK_STRIDE + k * BUF_STEP_SIZE; }
static u32 row_track(struct st *s, u32 row)
{
    void *m = PTR((char *)s->app + APP_CTRL, CTRL_STEP_MODE);
    return row + (cfw_ptr_ok(m) && U8(m, MODE_BANK) ? 8u : 0u);
}
static u32 track_bits(struct st *s, u32 t) /* bit k: step k (of the first 16) has a trig */
{
    void *pv = pview(s);
    u32 b = 0;
    for (u32 k = 0; cfw_ptr_ok(pv) && k < PAD_COLS; k++)
        b |= (mask_at(step_at(pv, t, k)) >> 31) << k;
    return b;
}
static void song(struct st *s, struct song *x)
{
    void *pv = pview(s);
    struct mod_save *ms = cfw_mod_save_data();
    cfw_zero(x, sizeof *x);
    for (u32 t = 0; cfw_ptr_ok(pv) && t < NUM_TRACKS; t++)
        for (u32 k = 0; k < NUM_STEPS; k++) {
            const u8 *st = step_at(pv, t, k);
            u32 m = mask_at(st);
            if (!(m >> 31))
                continue;
            s16 c = 0; /* (stock's lock bits say nothing: a new trig has all of them) */
            VFN((void *)st, STEP_VT_GET_PARAM, u8, u32, s16 *)((void *)st, SP_CHANCE, &c);
            x->trigs++;
            x->tmask |= (u16)(1u << t);
            u8 q[6];
            cfw_cx_get(st, q);
            x->chance += (c && !q[3]) || (q[1] | q[2]) != 0; /* pair 1 (not a lock trig's), or 2 / 3 */
            x->tl += q[3];
        }
    for (u32 i = 0; ms && i < sizeof ms->amt; i++)
        x->lfo += ((s8 *)ms->amt)[i] != 0;
}
static char *put_song(char *p, const struct song *x)
{
    p = cfw_put_str(cfw_put_uint(p, (u32)__builtin_popcount(x->tmask & 0xff)), " tracks + ");
    p = cfw_put_str(cfw_put_uint(p, (u32)__builtin_popcount(x->tmask >> 8)), " in bank 2, ");
    p = cfw_put_str(cfw_put_uint(p, x->trigs), " trigs, ");
    p = cfw_put_str(cfw_put_uint(p, x->chance), " chance, ");
    p = cfw_put_str(cfw_put_uint(p, x->tl), " lock trigs, LFO ");
    return cfw_put_uint(p, x->lfo);
}

/* the block's line: name, played, the song, the pattern */
static void block_line(struct st *s, const char *name)
{
    struct song x;
    char b[200], *p = cfw_put_str(b, name);
    song(s, &x);
    p = put_pct(cfw_put_str(p, ": played "), s->bplay, s->bms);
    p = put_song(cfw_put_str(p, ", "), &x);
    void *pm = (char *)s->app + APP_PATMGR;
    *cfw_put_uint(cfw_put_str(p, ", pattern "), U32(pm, PM_PLAYING) + 1) = 0;
    log_line(s, b);
}

/* ---- C steps --------------------------------------------------------------------------------------------------- */
enum { P_NEWPROJ, P_PACK, P_SAVE, P_LOADF, P_LFO };
static const char *const menu_paths[] = {
    "File\0New Project\0",             /* 0 */
    "Samples\0Load Sample Pack\0",     /* 1 */
    "File\0Save Project\0",            /* 2 */
    "Samples\0Load Files or Folders\0", /* 3 */
    "LFO\0",                           /* 4 */
};

static int on_scr(struct st *s, u32 off)
{
    void *ui = ui_of(s);
    return cfw_ptr_ok(ui) && PTR(ui, UI_CUR_SCREEN) == PTR(ui, off);
}

/* the menu, then each label of path b in turn (a row: the encoder to the top, down to it, key 0 pressed: rows act on
 * the press); 0 when the last row was entered */
static u32 c_menu(struct st *s, u32 b)
{
    void *m = menu_scr(s);
    const char *p = menu_paths[b];
    for (u32 i = 0; i < s->c0 && *p; i++)
        p += slen(p) + 1;
    if (!*p)
        return 0;
    if (!m) {
        if (s->c0 || s->c1++ > 3)
            return 0; /* (it closed on the way: the row opened a screen of its own) */
        tap(s, BTN_CLICK); /* (the Menu opens on the release) */
        return 600;
    }
    char *sub = PTR(m, SCR_SUBMENU);
    const char *const *labs = cfw_ptr_ok(sub) ? PTR(sub, SUB_LABELS) : 0; /* (every row kind's label) */
    u32 n = cfw_ptr_ok(sub) ? U32(sub, SUB_N) : 0;
    for (u32 i = 0; cfw_ptr_ok((void *)labs) && i < n && i < 64; i++) {
        const char *lab = labs[i];
        if (cfw_ptr_ok((void *)lab) && cfw_str_eq(lab, p)) {
            enc(s, -64);
            enc(s, (s32)i);
            tap(s, BTN_TOP);
            s->c0++;
            return 700;
        }
    }
    if (!s->c0 && s->c2++ < 4) { /* the first label not here: a submenu was left open, up */
        tap(s, BTN_BACK);
        return 500;
    }
    char b2[64];
    *cfw_put_str(cfw_put_str(cfw_put_str(b2, "  (menu row not found: "), p), ")") = 0;
    log_line(s, b2);
    s->misses++;
    return 0;
}

/* let go: the key / pad a tap holds; everything held (the held pad, keys down, Shift) */
static void release_pend(struct st *s)
{
    if (s->pend >> 16)
        pad(s, (s->pend & 0xffff) - 1u, IN_RELEASE);
    else if (s->pend)
        key(s, s->pend - 1u, IN_RELEASE);
    s->pend = 0;
}
static void let_go(struct st *s)
{
    release_pend(s);
    if (s->held)
        pad(s, s->held - 1u, IN_RELEASE);
    for (u32 k = 0; k < 16; k++)
        if (s->down >> k & 1)
            key(s, k, IN_RELEASE);
    s->held = s->down = 0;
    key(s, BTN_SHIFT, IN_RELEASE);
}

/* the row's track the only one selected: the others' select pads tapped (they let go), then its own if it isn't */
static void sel_row(struct st *s, u32 row)
{
    u32 sel = U32((char *)s->app + APP_CTRL + CTRL_SEL, SEL_TRACKS) >> row_track(s, 0) & 0xff;
    for (u32 r = 0; r < PAD_ROWS; r++)
        if ((r == row) != (sel >> r & 1))
            ptap(s, r, SELECT_COL);
    s->row = (u8)row;
}

/* track t's length (the shown pattern) */
static u32 track_len(struct st *s, u32 t)
{
    void *pv = pview(s), *trk = cfw_ptr_ok(pv) ? VFN(pv, PV_VT_TRACK, void *, int)(pv, (int)t) : 0;
    return cfw_ptr_ok(trk) ? VFN(trk, TRACK_VT_LEN, u32)(trk) : 16;
}
/* the row's track to length n, a step a call (*ph: 0 first; the page a touch shows is up on the next pass, its top row
 * picked on its own pass): selected, the length knob's page, the top row, turned by the difference; 0 when done */
static u32 len_to(struct st *s, u32 row, u32 n, u32 *ph)
{
    u32 p = (*ph)++;
    if (p == 0)
        sel_row(s, row), knob(s, KN_LEN, 0);
    else if (p == 1)
        tap(s, BTN_TOP);
    else {
        knob(s, KN_LEN, (s32)n - (s32)track_len(s, row_track(s, row)));
        *ph = 0;
        return 0;
    }
    return 300;
}

/* 1: put the device back as a block found it, one thing a pass (each with a human's wait): the menu / a screen / a knob
 * view or latch closed (Back), Perform / the pattern screen / bank 2 / a keyboard left, Live Rec off, rows out of
 * variation view, solo and mute let go, the sample tracks' length 16 again. The ones a block should have put back
 * itself (Shift, a latch, Live Rec, variation view, solo, mute, bank 2, a pad mode, a short track) are logged */
enum { L_SHIFT, L_LATCH, L_REC, L_VAR, L_SOLO, L_MUTE, L_LEN, L_BANK, L_MODE };
static const char left_names[] = "shift\0latch\0rec\0var\0solo\0mute\0length\0bank\0mode";
static u32 c_home(struct st *s, u32 b)
{
    (void)b;
    void *ui = ui_of(s), *ctrl = (char *)s->app + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE), *sm = PTR(ctrl, CTRL_STEP_MODE);
    u32 open = cfw_pages_open(), bank = cfw_ptr_ok(sm) && U8(sm, MODE_BANK), r;
    if (s->c1++ > 40) /* (it doesn't go: logged below as left) */
        goto done;
    if (s->pend || s->held || s->down || (cfw_ram.view.shift & 1)) {
        s->c0 |= cfw_ram.view.shift & 1 ? 1u << L_SHIFT : 0;
        let_go(s);
        return 200;
    }
    if (cfw_ptr_ok(mode) && mode != sm && !menu_scr(s)) { /* Perform, the pattern screen, multi-track: its key again */
        s->c0 |= 1u << L_MODE;
        tap(s, mode == PTR(ctrl, PERF_MODE) ? BTN_PERFORM : mode == PTR(ctrl, CTRL_PAT_MODE) ? K_PAT : BTN_VIEW);
        return 400;
    }
    if (menu_scr(s) || (cfw_ptr_ok(ui) && !cfw_param_screen(ui)) || cfw_fill_screen(ui) || open) {
        s->c0 |= open & 2 ? 1u << L_LATCH : 0;
        tap(s, BTN_BACK);
        return 350;
    }
    if (!cfw_ptr_ok(sm))
        goto done;
    if (cfw_iso_on() || U8(sm, MODE_KB + 4)) { /* a keyboard: View (small -> isometric -> plain) */
        tap(s, BTN_VIEW);
        return 400;
    }
    if (bank) {
        s->c0 |= 1u << L_BANK;
        key(s, BTN_SHIFT, IN_PRESS), tap(s, K_PAT), key(s, BTN_SHIFT, IN_RELEASE);
        return 400;
    }
    if (U8(sm, MODE_LIVE_REC)) {
        s->c0 |= 1u << L_REC;
        tap(s, BTN_BACK);
        return 300;
    }
    static const u16 side[3] = {MODE_VAR, MODE_SOLO, MODE_MUTE};
    for (u32 i = 0; i < 3; i++)
        if ((r = U32(sm, side[i]) & 0xff) != 0) {
            s->c0 |= 1u << (L_VAR + i);
            ptap(s, (u32)__builtin_ctz(r), C_VAR - i);
            return 300;
        }
    for (u32 t = 0; t < MOD_TRACKS; t++)
        if (track_len(s, t) < 16 && s->c2 < 24) { /* (c2: the passes, three each try) */
            u32 ph = s->c2 % 3;
            s->c0 |= 1u << L_LEN;
            s->c2++;
            return len_to(s, t, 16, &ph) | 300;
        }
done:
    if (s->c0) {
        char m[96], *p = cfw_put_str(m, "  (left on: ");
        for (u32 i = 0; i <= L_MODE; i++)
            if (s->c0 >> i & 1) {
                const char *n = left_names;
                for (u32 j = 0; j < i; j++)
                    n += slen(n) + 1;
                p = cfw_put_str(cfw_put_str(p, n), " ");
            }
        *cfw_put_str(p, "put back)") = 0;
        log_line(s, m);
        s->left++;
    }
    return 0;
}

/* 2: after New Project: stock's question (unsaved changes) answered No (key 3, on the press), until the knob pages
 * are back (at most 4 s) */
static u32 c_newproj(struct st *s, u32 b)
{
    (void)b;
    if (on_scr(s, UI_QUESTION)) {
        tap(s, BTN_BOT);
        return 300;
    }
    if (cfw_param_screen(ui_of(s)) || s->c0++ > 80)
        return 0;
    return 50;
}

extern int fw_f_opendir(void *dir, const char *path);
extern int fw_f_readdir(void *dir, void *fno);
extern int fw_f_closedir(void *dir);
/* the .wav sizes in KB in folder path, and (sub) in each folder in it (as browser.c's pack preview counts them) */
static u32 dir_kb(const char *path, int sub)
{
    u8 d[DIR_SIZE] __attribute__((aligned(4))), fno[FNO_SIZE] __attribute__((aligned(4)));
    char p[96];
    u32 kb = 0;
    cfw_zero(d, DIR_SIZE);
    if (fw_f_opendir(d, path))
        return 0;
    while (!fw_f_readdir(d, fno) && fno[FNO_NAME]) {
        const char *nm = (const char *)fno + FNO_NAME;
        if (nm[0] == '.')
            continue;
        if (!(fno[FNO_ATTR] & AM_DIR)) {
            if (ui_has(nm, ".wav") || ui_has(nm, ".WAV"))
                kb += U32(fno, 0) >> 10;
        } else if (sub && slen(path) + slen(nm) < 90) {
            *cfw_put_str(cfw_put_str(cfw_put_str(p, path), "/"), nm) = 0;
            kb += dir_kb(p, 0);
        }
    }
    fw_f_closedir(d);
    return kb;
}

/* 3: the pack list (Load Sample Pack): the largest pack that fits the pool's room, loaded (key 9, Load Pack) */
static u32 c_pack(struct st *s, u32 b)
{
    (void)b;
    char *br = PTR(ui_of(s), UI_BROWSER_SCREEN);
    if (!on_scr(s, UI_BROWSER_SCREEN) || U32(br, BR_MODE) != 3)
        return s->c0++ < 30 ? 200 : 0;
    char *pool = cfw_app_pool(s->app), p[96];
    u32 n = U32(br, BR_ROWS), best = 0, best_kb = 0, cap_kb = pool ? U32(pool, POOL_CAP) >> 9 : 0,
        used_kb = pool ? (U32(pool, POOL_USED) - U32(pool, POOL_DATA)) >> 10 : 0;
    const char *const *names = PTR(br, BR_NAMES);
    for (u32 i = 0; cfw_ptr_ok((void *)names) && i < n && i < 64; i++) {
        u32 kb = 0;
        if (cfw_ptr_ok((void *)names[i]) && names[i][0] == '/' && slen(names[i]) < 80) {
            *cfw_put_str(cfw_put_str(p, "Sample Packs"), names[i]) = 0;
            kb = dir_kb(p, 1);
        }
        if (kb > best_kb && used_kb + kb <= cap_kb)
            best = i, best_kb = kb;
    }
    char m[120], *q = cfw_put_str(m, "  (pack: "); /* (its name before the key: Load Pack frees the list) */
    if (cfw_ptr_ok((void *)names) && best < n && cfw_ptr_ok((void *)names[best]))
        for (const char *t = names[best] + 1; *t && q < m + 80; t++)
            *q++ = *t;
    enc(s, (s32)best - (s32)U32(br, BR_CURSOR));
    tap(s, BTN_PERFORM); /* Load Pack */
    q = cfw_put_str(cfw_put_uint(cfw_put_str(q, ", "), best_kb), " KB of ");
    *cfw_put_str(cfw_put_uint(q, cap_kb > used_kb ? cap_kb - used_kb : 0), " KB free)") = 0;
    log_line(s, m);
    TRAIL(TR_SELFTEST, 254); /* (which: the log's line) */
    return 0;
}

static u32 pool_n(struct st *s)
{
    void *pool = cfw_app_pool(s->app);
    u32 bytes;
    return pool ? cfw_pool_stats(pool, &bytes) : 0;
}

/* 4: a load is over: the sample count still for 3 s (at least 4 s after it started) */
static u32 c_settle(struct st *s, u32 b)
{
    (void)b;
    u32 n = pool_n(s);
    if (!s->c2)
        s->c2 = fw_millis | 1, s->c1 = n, s->c0 = fw_millis;
    if (n != s->c1)
        s->c1 = n, s->c0 = fw_millis;
    if (fw_millis - s->c0 >= 3000 && fw_millis - s->c2 >= 4000) { /* still 3 s (the browser may stay up); a load that
                                                                  * never ends: the block's limit */
        char m[40];
        *cfw_put_str(cfw_put_uint(cfw_put_str(m, "  (samples in the pool: "), n), ")") = 0;
        log_line(s, m);
        return 0;
    }
    return 300;
}

/* 5: Save Project: a new project's list ("SD/Projects": key 9 Save), the name keyboard (key 9 Auto Name, key 0
 * CONFIRM), then until the menu is back (the save's own time, at most 3 min); a named project saves at once */
static u32 c_save(struct st *s, u32 b)
{
    (void)b;
    if (on_scr(s, UI_QUESTION) && !s->c0) {
        s->c0 = 1;
        tap(s, BTN_PERFORM); /* Save */
        return 600;
    }
    if (on_scr(s, 0x2c) && s->c0 < 2) { /* the name keyboard (UI manager +0x2c, both boards) */
        s->c0 = 2;
        tap(s, BTN_PERFORM); /* Auto Name */
        return 400;
    }
    if (on_scr(s, 0x2c) && s->c0 == 2) {
        s->c0 = 3;
        tap(s, BTN_TOP); /* CONFIRM */
        return 500;
    }
    if (on_scr(s, 0x2c) || on_scr(s, UI_QUESTION) || (!menu_scr(s) && !cfw_param_screen(ui_of(s)))) /* (the block's limit) */
        return 300;
    log_line(s, "  (project saved)");
    return 0;
}

/* 6: Load Files or Folders: a random file row, Load Wav (key 9), the newest pool folder (key 0) */
static u32 c_loadwav(struct st *s, u32 b)
{
    (void)b;
    char *br = PTR(ui_of(s), UI_BROWSER_SCREEN), *pool = cfw_app_pool(s->app), *meta = pool ? PTR(pool, POOL_META) : 0;
    if (s->c0 == 0) {
        if (!on_scr(s, UI_BROWSER_SCREEN))
            return s->c1++ < 15 ? 200 : 0;
        u32 n = U32(br, BR_ROWS);
        const char *const *names = PTR(br, BR_NAMES);
        for (u32 k = 0, r0 = rn(s, n ? n : 1); cfw_ptr_ok((void *)names) && k < n && n < 4096; k++) {
            u32 r = (r0 + k) % n;
            if (cfw_ptr_ok((void *)names[r]) && names[r][0] != '/') {
                enc(s, (s32)r - (s32)U32(br, BR_CURSOR));
                tap(s, BTN_PERFORM); /* Load Wav: the folder list */
                s->c0 = 1;
                return 900;
            }
        }
        return 0; /* no files here */
    }
    if (s->c0 == 1) {
        u32 nf = cfw_ptr_ok(meta) ? U32(meta, POOL_FOLDERS) : 0;
        enc(s, -64);
        if (nf)
            enc(s, (s32)nf - 1);
        tap(s, BTN_TOP);
        s->c0 = 2;
        return 2000;
    }
    return 0;
}

/* 7: the screensaver (Life / Cascade / Pipes by turn): playback stopped, Screensaver After 1 min (the user's own two
 * settings kept and put back), hands off until it is up (SAVER_ON) or 75 s, then left up 22 s (as a person away from
 * the device), woken with a pad (b 0: a select pad; any pad only wakes it, hooks.c) or a knob
 * (b 1: eaten); logged */
static u32 c_saver(struct st *s, u32 b)
{
    struct cfw_screen *sc = &cfw_ram.screen;
    u32 up = sc->kt_dropped & SAVER_ON;
    if (b && s->run_ms < RUN_MS / 2) /* (the knob's turn: a full run only) */
        return 0;
    if (!s->c0) {
        if (playing(s)) {
            tap(s, BTN_PLAY); /* stopped first (the idle clock holds while playing) */
            return 600;
        }
        s->c0 = 1, s->c2 = fw_millis;
        sc->saver = 1u + s->visit[7]++ % 3u, sc->saver_wait = 0; /* (Screensaver After: 1 min) */
        return 1000;
    }
    if (s->c0 == 1 && up) /* up: from now */
        s->c0 = 2, s->c2 = fw_millis;
    if ((s->c0 == 1 && fw_millis - s->c2 < 75000) || (s->c0 == 2 && up && fw_millis - s->c2 < 22000))
        return 1000;
    u32 t = s->c0 == 2 ? fw_millis - s->c2 : 0;
    if (t > s->saver_ms)
        s->saver_ms = t;
    char m[64], *p = cfw_put_str(m, s->c0 == 2 ? "  (screensaver up " : "  (the screensaver did not come up");
    if (s->c0 == 2)
        p = cfw_put_str(cfw_put_str(cfw_put_uint(p, t / 1000), " s, woken with a "), b ? "knob)" : "pad)");
    *p = 0;
    log_line(s, m);
    if (b) /* (it wakes) */
        knob(s, KN_VOL, 1);
    else
        ptap(s, 0, SELECT_COL);
    sc->saver = s->saver, sc->saver_wait = s->saver_wait;
    return 0;
}

/* 8: Fill on the block's row: recipe b (fills[]): its type and second row; the row still empty (stock's Beat / Kick /
 * Snare / HiHat need the card's /BeatFills, the vdev's card has none): the recipe's fallback; logged. The Fill screen's
 * encoder: stock's types up to Random+ (9), the scale fills past it one turn at a time (pages.c fill_turn) */
struct fillr {
    u8 type, val, fb_type, fb_val;
};
static const struct fillr fills[] = {
    {1, 2, 7, 4},   /* 0 kick: Kick, else Euclidean (EVENTS 5) */
    {2, 2, 2, 2},   /* 1 snare: Snare, else (no fallback) beats 2 and 4 tapped in (op_snare) */
    {3, 3, 7, 7},   /* 2 hats: HiHat, else Euclidean 8 */
    {9, 3, 8, 4},   /* 3 perc: Random+, else Random */
    {12, 2, 8, 4},  /* 4 bass: Bassline (PATTERN 3) */
    {13, 5, 10, 3}, /* 5 melody: Melodic Walk 60 %, else Scale Run */
    {10, 0, 8, 6},  /* 6 bank 2: Scale Run */
    {0, 1, 7, 5},   /* 7 Beat, else Euclidean */
    {7, 3, 8, 5},   /* 8 Euclidean 4 */
    {8, 5, 7, 3},   /* 9 Random */
    {11, 1, 10, 1}, /* 10 Harmonize (needs trigs), else Scale Run Down */
};
static const char fill_names[] = "Beat\0Kick\0Snare\0HiHat\0Chords+Bass\0Chords\0Bass\0Euclidean\0Random\0Random+\0Scale Run\0"
                                 "Harmonize\0Bassline\0Melodic Walk";
static u32 c_fill(struct st *s, u32 b)
{
    const struct fillr *f = &fills[b < sizeof fills / sizeof *fills ? b : 0];
    u32 st = s->c0 & 15, type = s->c0 & 16 ? f->fb_type : f->type, val = s->c0 & 16 ? f->fb_val : f->val;
    u32 t = row_track(s, s->row);
    if (!(s->c0 & 32)) /* (the trigs before) */
        s->c0 |= 32, s->c1 = track_bits(s, t);
    s->c0++;
    if (st == 0) /* the row's track (alone), the Fill screen */
        sel_row(s, s->row);
    if (st == 0 || st == 6)
        tap(s, K_FILL); /* the Fill screen; at the end: apply */
    else if (st == 1 || st == 4) {
        if (st == 1) /* its TYPE row; a scale fill left shown takes a whole turn back to Random+ (pages.c fill_turn) */
            tap(s, BTN_TOP), enc(s, -20);
        enc(s, -20); /* the top of the list / of the second row's values */
    }
    else if (st == 2)
        enc(s, (s32)(type < 9 ? type : 9));
    else if (st == 3) { /* past Random+: the scale fills; then the second row */
        if (type > 9)
            enc(s, (s32)type - 9);
        tap(s, BTN_BOT);
    } else if (st == 5)
        enc(s, (s32)val);
    if (st < 7)
        return st == 0 || st == 6 ? 700 : 250;
    if (cfw_fill_screen(ui_of(s))) /* (it stays up after the fill: Back leaves it, stock's) */
        tap(s, BTN_BACK);
    u32 now = track_bits(s, t);
    char m[80], *p = cfw_put_str(cfw_put_uint(cfw_put_str(m, "  (fill T"), t + 1), " ");
    p = cfw_put_str(cfw_put_uint(cfw_put_str(cfw_put_str(p, cfw_nth(fill_names, type)), ": "), (u32)__builtin_popcount(s->c1)),
                    " -> ");
    *cfw_put_str(cfw_put_uint(p, (u32)__builtin_popcount(now)), " trigs)") = 0;
    log_line(s, m);
    if ((now == s->c1 || !now) && !(s->c0 & 16) && f->fb_type != type) { /* nothing written: its fallback */
        s->c0 = (s->c0 & 32) | 16;
        return 300;
    }
    return 0;
}

/* 9: a sample for the row's track by its role (b: 0 kick, 1 snare, 2 hats, 3 perc, 4 any, 7 the longest: a break):
 * the first pool sample whose name says so, else one spread by the role; knob 2 (the track selected: every trig) */
static const char role_keys[] = "kick\0kik\0bd\0\0snare\0sd\0clap\0\0hat\0hh\0\0perc\0tom\0rim\0";
static int has_ci(const char *s, const char *k) /* k (lower case) in s, any case */
{
    for (; *s; s++) {
        u32 i = 0;
        while (k[i] && (s[i] | 0x20) == k[i])
            i++;
        if (!k[i])
            return 1;
    }
    return 0;
}
static u32 c_sample(struct st *s, u32 b)
{
    void *pool = cfw_app_pool(s->app);
    struct sample sm;
    u32 n = 0, pick = 0xffff, best = 0;
    const char *keys = role_keys;
    for (u32 r = 0; r < b && b < 4; r++) { /* (this role's names: each list ends with an empty one) */
        while (*keys)
            keys += slen(keys) + 1;
        keys++;
    }
    for (u32 i = 0; pool && i < POOL_SLOTS; i++) {
        if (!cfw_pool_sample(pool, i, &sm))
            continue;
        int hit = b == 7 ? sm.frames > best : 0;
        for (const char *k = keys; b < 4 && pick == 0xffff && *k && cfw_ptr_ok(sm.name); k += slen(k) + 1)
            hit |= has_ci(sm.name, k);
        if (hit)
            pick = n, best = sm.frames;
        n++;
    }
    if (!n)
        return 0;
    if (pick == 0xffff)
        pick = (b * 5u + 1u) % n;
    sel_row(s, s->row);
    knob(s, KN_SMP, -127);
    knob(s, KN_SMP, (s32)pick);
    return 0;
}

/* 11: the row's track to length b (an absolute value: the knob's turn may not be one step a click) */
static u32 c_len(struct st *s, u32 b) { return len_to(s, s->row, b, &s->c0); }

/* 10: the block's variables for this visit (b: what) */
enum { PK_LFO, PK_CHANCE, PK_REFILL, PK_ROWS, PK_SLICE, PK_RND };
/* LFO visits: the LFO, its track row, two knobs to map (each: its first parameter, then with Shift its second: all
 * 14 targets in four visits), shape and rate turns */
static const u8 lfo_plan[8][4] = {{0, 0, KN_FILT, KN_VOL}, {1, 2, KN_NOTE, KN_SE}, {2, 5, KN_DRIVE, KN_FX},
                                  {3, 6, KN_ENV, KN_FILT}, {0, 3, KN_VOL, KN_ENV}, {1, 1, KN_SE, KN_DRIVE},
                                  {2, 7, KN_FX, KN_NOTE}, {3, 4, KN_FILT, KN_SE}};
static u32 rows_with_trigs(struct st *s, u32 not)
{
    u32 m = 0;
    for (u32 r = 0; r < MOD_TRACKS; r++)
        if (r != not && track_bits(s, r))
            m |= 1u << r;
    return m;
}
static u32 pick_row(struct st *s, u32 m) /* a random row of mask m (0: any) */
{
    u32 n = (u32)__builtin_popcount(m), i = rn(s, n ? n : 8);
    for (u32 r = 0; n && r < 8; r++)
        if (m >> r & 1 && !i--)
            return r;
    return i;
}
static void pk_lfo(struct st *s, u8 *v, u32 n)
{
    const u8 *p = lfo_plan[n & 7];
    struct mod_ui *u = cfw_mod_ui();
    (void)s;
    v[0] = (u8)((p[0] - (u ? u->lfo : 0) + 4u) & 3u); /* top key taps to it */
    v[1] = p[1], v[2] = p[2], v[3] = p[3];
    v[4] = (u8)(1 + n % 3), v[5] = (u8)(n & 1 ? 3 : (u8)-2); /* Shape, Rate */
    v[6] = n % 3 == 2;                                     /* the Matrix too */
    v[7] = (u8)(n & 1 ? 1 : (u8)-1);                       /* Sync on for the second LFO of a visit, off for the first */
}
static void pk_chance(struct st *s, u8 *v, u32 n) /* a row; pair 1 (a chance, an action), pairs 2 and 3: their chances */
{
    v[0] = (u8)(n & 1 ? 2 : 1);
    v[1] = (u8)(1 + rn(s, 9)), v[2] = (u8)(1 + rn(s, 4)), v[3] = (u8)(11 + rn(s, 32)), v[4] = (u8)(1 + rn(s, 9));
}
static void pk_refill(struct st *s, u8 *v, u32 n) /* a row with trigs (not the break), a recipe */
{
    static const u8 rf[] = {7, 8, 9, 3, 5, 10};
    v[0] = (u8)pick_row(s, rows_with_trigs(s, 7)), v[1] = rf[n % sizeof rf];
}
static void pk_rows(struct st *s, u8 *v, u32 n) /* three rows with trigs, not the break */
{
    u32 m = rows_with_trigs(s, 7);
    (void)n;
    v[0] = (u8)pick_row(s, m), v[1] = (u8)pick_row(s, m & ~(1u << v[0])), v[2] = (u8)pick_row(s, m & ~(1u << v[0]));
}
static void pk_slice(struct st *s, u8 *v, u32 n) /* PLACE's way, the count turn */
{
    (void)s;
    v[0] = (u8)(n % 3), v[1] = (u8)(n & 1 ? 1 : (u8)-1);
}
static void pk_rnd(struct st *s, u8 *v, u32 n) /* the type (stock's and FreePlay's), a row */
{
    v[0] = (u8)(n * 5 % 18), v[1] = (u8)pick_row(s, rows_with_trigs(s, 7));
}
/* (a table, not an if-chain on b: that compiles to a jump table, which verify.py rejects) */
static void (*const pickers[])(struct st *, u8 *, u32) = {pk_lfo, pk_chance, pk_refill, pk_rows, pk_slice, pk_rnd};
static u32 c_pick(struct st *s, u32 b)
{
    u32 n = s->visit[b]++;
    cfw_zero(s->var, sizeof s->var);
    pickers[b](s, s->var, n);
    return 0;
}

#if EXPORT_STEMS == 13
#define DEV_TRACK9 32 /* the Play+: track 9 plays Synth 1 (Device: Jack 1..16, USB 1..16, Synth 1..3) */
#else
#define DEV_TRACK9 0  /* the Play: MIDI Jack 1 */
#endif
static u32 (*const calls[])(struct st *, u32) = {c_menu,  c_home,   c_newproj, c_pack, c_settle, c_save,
                                                 c_loadwav, c_saver, c_fill,  c_sample, c_pick, c_len};
enum { C_MENU, C_HOME, C_NEWPROJ, C_PACK, C_SETTLE, C_SAVE, C_LOADWAV, C_SAVER, C_FILL, C_SAMPLE, C_PICK, C_LEN };

/* ---- the interpreter ------------------------------------------------------------------------------------------- */
static u32 arg(struct st *s, u32 x) { return (x & 0xf8) == 0x80 ? s->var[x & 7] : x; }
static u32 jit(struct st *s, u32 ms) { return ms + rn(s, 41) - (ms > 20 ? 20u : 0u); } /* (never 0: that would end the block) */
static u32 col_of(struct st *s, u32 b) /* CT / CE / CL / CA / a column */
{
    if (b == CL)
        return s->lcol;
    if (b < CA)
        return b;
    u32 m = track_bits(s, row_track(s, s->row)), want = b == CT ? m : b == CE ? ~m & 0xffff : 0, n = (u32)__builtin_popcount(want);
    u32 i = rn(s, n ? n : 16);
    for (u32 c = 0; n && c < PAD_COLS; c++)
        if (want >> c & 1 && !i--)
            return c;
    return i;
}
static u32 bar_pos(struct st *s)
{
    void *seq = PTR(s->app, APP_SEQ_PTR), *buf = cfw_ptr_ok(seq) ? VFN(seq, SEQ_VT_PLAY_BUF, void *)(seq) : 0;
    return cfw_ptr_ok(buf) ? U32(buf, BUF_PLAYHEAD) & 15u : 0;
}

/* step o's work this tick: its wait while it goes on (s->sub: how far), 0 when done */
static u32 do_op(struct st *s, u32 op, u32 a, u32 b)
{
    u32 sub = s->sub++;
    if (op == O_ROW) {
        sel_row(s, a == RR ? rn(s, 8) : a);
        return 0;
    }
    if (op == O_TAP || op == O_PAD || op == O_SHK) { /* (O_SHK: Shift down first, up last) */
        u32 ph = sub - (op == O_SHK);
        if (op == O_SHK && sub == 0) {
            key(s, BTN_SHIFT, IN_PRESS);
            return jit(s, 100);
        }
        if (ph == 0) { /* the press: held 60-120 ms */
            if (op != O_PAD)
                s->pend = a + 1, key(s, a, IN_PRESS);
            else {
                u32 row = a == RR ? rn(s, 8) : a == CR ? s->row : a, col = col_of(s, b);
                s->lcol = (u8)col;
                s->pend = 0x10000u | (row * LED_COLS + col + 1), pad(s, row * LED_COLS + col, IN_PRESS);
            }
            return 60 + rn(s, 61);
        }
        if (ph == 1) {
            release_pend(s);
            return op == O_SHK ? jit(s, 60) : 0;
        }
        key(s, BTN_SHIFT, IN_RELEASE);
        return 0;
    }
    if (op == O_DOWN || op == O_UP) {
        key(s, a, op == O_DOWN ? IN_PRESS : IN_RELEASE);
        s->down = (u16)(op == O_DOWN ? s->down | 1u << a : s->down & ~(1u << a));
        return 0;
    }
    if (op == O_PDN) {
        u32 row = a == RR ? rn(s, 8) : a == CR ? s->row : a, col = col_of(s, b);
        s->lcol = (u8)col;
        s->held = row * LED_COLS + col + 1, pad(s, s->held - 1u, IN_PRESS);
        return 0;
    }
    if (op == O_PUP) {
        if (s->held)
            pad(s, s->held - 1u, IN_RELEASE), s->held = 0;
        return 0;
    }
    s32 d = b == RD ? (s32)rn(s, 17) - 8 : (s8)b;
    if (op == O_KNOB) {
        if (a == RK)
            a = lock_knobs[rn(s, sizeof lock_knobs)];
        knob(s, a, d);
        return 0;
    }
    if (op == O_SWEEP) { /* touch, a click every 40 ms, let go */
        u32 n = (u32)(d < 0 ? -d : d);
        if (sub == 0)
            inj(s, cfw_in_track, a, IN_PRESS);
        else if (sub <= n)
            inj(s, cfw_in_knob, a, (u32)(d < 0 ? -1 : 1));
        else {
            inj(s, cfw_in_track, a, IN_RELEASE);
            return 0;
        }
        return 40;
    }
    if (op == O_ENC) {
        enc(s, b == RD ? (s32)rn(s, 13) - 6 : d);
        return 0;
    }
    if (op == O_ENCTO) {
        if (sub == 0) {
            enc(s, -64);
            return 150;
        }
        enc(s, (s32)a);
        return 0;
    }
    if (op == O_TAPN) {
        if (sub >= b)
            return 0;
        tap(s, a);
        return jit(s, 200);
    }
    if (op == O_PLAY) {
        if ((u32)playing(s) == a || sub > 3)
            return 0;
        tap(s, BTN_PLAY);
        return 500;
    }
    if (op == O_BAR) { /* bars: track 1's step going round past 0 (c1: the last step + 1, c0: bars seen) */
        u32 ph = bar_pos(s);
        if (sub == 0)
            s->c0 = 0, s->c1 = ph + 1;
        if (ph + 1 < s->c1)
            s->c0++;
        s->c1 = ph + 1;
        if (s->c0 < a && sub * 50u < a * 2500u)
            return 50;
        s->c0 = s->c1 = 0;
        return 0;
    }
    if (op == O_CALL) {
        u32 r = a < sizeof calls / sizeof *calls ? calls[a](s, b) : 0;
        if (!r)
            s->c0 = s->c1 = s->c2 = 0;
        return r;
    }
    return 0; /* O_NOP */
}

static u32 run_ops(struct st *s, const u8 *ops)
{
    for (u32 guard = 0; guard < 64; guard++) {
        const u8 *o = ops + 4 * s->k;
        u32 op = o[0], a = arg(s, o[1]), b = arg(s, o[2]), w = o[3] * 20u;
        if (op == O_END)
            return 0;
        if (op == O_LOOP) { /* (its own count: loops nest) */
            u8 *c = &s->lc[s->k & 63];
            if (!*c)
                *c = (u8)(b ? b : 2 + rn(s, 4)); /* the times left, set when it is first reached */
            s->k = --*c ? a : s->k + 1;
            continue;
        }
        if (op == O_SKIP || op == O_UNLESS) {
            u32 t = track_bits(s, row_track(s, s->row));
            int ok = op == O_SKIP ? rn(s, 100) >= b : b == CO_TRIGS ? t != 0 : b == CO_EMPTY ? t == 0 : s->var[(b - CO_V0) & 7] != 0;
            s->k += 1 + (ok ? 0 : a);
            continue;
        }
        u32 r = do_op(s, op, a, b);
        if (r)
            return r;
        s->sub = 0, s->k++;
        return w ? jit(s, w) : 60;
    }
    return 0;
}

/* ---- the blocks ------------------------------------------------------------------------------------------------ */
struct block {
    const char *name;
    const u8 *ops;
    u16 max_s; /* it took longer (s): logged as not completed, put back */
};
#define HOME S(O_CALL, C_HOME, 0, W(200))
#define LISTEN(n) S(O_BAR, n, 0, 0)
#define END S(O_END, 0, 0, 0)
#define PLAY S(O_PLAY, 1, 0, W(200))

/* a block that went over its time: put back (c_home) */
static const u8 op_tidy[] = {HOME, END};

/* ---- setup: a new, empty project; the largest pack that fits -------------------------------------------------- */
static const u8 op_newproj[] = {S(O_CALL, C_MENU, P_NEWPROJ, W(100)), S(O_CALL, C_NEWPROJ, 0, W(1000)), HOME, END};
static const u8 op_pack[] = {S(O_CALL, C_MENU, P_PACK, W(600)), S(O_CALL, C_PACK, 0, W(300)), S(O_CALL, C_SETTLE, 0, W(1000)),
                             HOME, END};

/* ---- build: the song, track by track (playing from the kick on) ------------------------------------------------ */
static const u8 op_kick[] = { /* the kick: playing, Fill, its sample, a tapped ghost */
    S(O_ROW, 0, 0, W(300)), PLAY, S(O_CALL, C_FILL, 0, W(300)), S(O_CALL, C_SAMPLE, 0, W(300)), S(O_PAD, CR, CE, W(400)),
    LISTEN(2), HOME, END};
static const u8 op_snare[] = { /* the snare: Fill, else beats 2 and 4 tapped in; a ghost */
    PLAY, S(O_ROW, 1, 0, W(300)), S(O_CALL, C_FILL, 1, W(300)), S(O_UNLESS, 2, CO_EMPTY, 0), S(O_PAD, CR, 4, W(300)),
    S(O_PAD, CR, 12, W(300)), S(O_CALL, C_SAMPLE, 1, W(300)), S(O_PAD, CR, CE, W(400)), LISTEN(2), HOME, END};
static const u8 op_hats[] = { /* hats: Fill, the sample, two trigs ratcheted (held + the Repeat knob) */
    PLAY, S(O_ROW, 2, 0, W(300)), S(O_CALL, C_FILL, 2, W(300)), S(O_CALL, C_SAMPLE, 2, W(300)),
    S(O_PDN, CR, CT, W(150)), S(O_KNOB, KN_REP, 2, W(300)), S(O_PUP, 0, 0, W(400)), S(O_LOOP, 4, 2, 0), LISTEN(2), HOME,
    END};
static const u8 op_perc[] = {PLAY, S(O_ROW, 3, 0, W(300)), S(O_CALL, C_FILL, 3, W(300)), S(O_CALL, C_SAMPLE, 3, W(300)),
                             S(O_PAD, CR, CE, W(300)), LISTEN(2), HOME, END};
static const u8 op_fingers[] = { /* finger drums: a Live Rec take on stock's small keyboard, eighths over two bars */
    PLAY, S(O_ROW, 4, 0, W(300)), S(O_CALL, C_SAMPLE, 4, W(300)), HOME, LISTEN(1), S(O_TAP, BTN_BACK, 0, W(200)),
    S(O_TAP, BTN_VIEW, 0, W(300)), S(O_PAD, RR, 16, W(190)), S(O_PAD, RR, 18, W(190)), S(O_LOOP, 7, 4, 0),
    S(O_PAD, RR, 17, W(190)), S(O_PAD, RR, 19, W(190)), S(O_LOOP, 10, 4, 0), S(O_TAP, BTN_BACK, 0, W(300)), LISTEN(2),
    HOME, END};
static const u8 op_bass[] = { /* bass: the track's own ROOT / SCALE (latched with Shift + key), Bassline */
    PLAY, S(O_ROW, 5, 0, W(300)), S(O_KNOB, KN_NOTE, 0, W(400)), S(O_SHK, BTN_TOP, 0, W(300)), S(O_ENC, 0, 5, W(300)),
    S(O_TAP, BTN_TOP, 0, W(300)), S(O_SHK, BTN_BOT, 0, W(300)), S(O_ENC, 0, 3, W(300)), S(O_TAP, BTN_BACK, 0, W(300)),
    S(O_CALL, C_FILL, 4, W(300)), S(O_CALL, C_SAMPLE, 4, W(300)), LISTEN(2), HOME, END};
static const u8 op_melody[] = {PLAY, S(O_ROW, 6, 0, W(300)), S(O_CALL, C_FILL, 5, W(300)), S(O_CALL, C_SAMPLE, 4, W(300)),
                               LISTEN(2), HOME, END};
static const u8 op_break[] = { /* a break: the longest sample, a trig; the Slicer: ENGINE Slice, 8 slices, PLACE Like
                                * the sample */
    PLAY, S(O_ROW, 7, 0, W(300)), S(O_PAD, CR, 0, W(300)), S(O_CALL, C_SAMPLE, 7, W(300)), S(O_KNOB, KN_SE, 0, W(500)),
    S(O_SHK, BTN_TOP, 0, W(300)), S(O_ENC, 0, 1, W(400)), S(O_TAP, BTN_BACK, 0, W(500)), S(O_ENC, 0, -2, W(500)),
    S(O_SHK, BTN_BOT, 0, W(400)), S(O_ENCTO, 1, 0, W(400)), S(O_TAP, BTN_CLICK, 0, W(600)), LISTEN(2), HOME, END};
static const u8 op_bank2[] = { /* bank 2: track 9 (the Play+: Synth 1; the Play: MIDI Jack 1) Scale Run, track 10 MIDI
                                * Jack 1 a Bassline */
    PLAY, S(O_SHK, K_PAT, 0, W(400)), S(O_ROW, 0, 0, W(300)), S(O_CALL, C_FILL, 6, W(300)), S(O_KNOB, KN_SMP, -64, W(300)),
    S(O_KNOB, KN_SMP, DEV_TRACK9, W(400)), S(O_ROW, 1, 0, W(300)), S(O_CALL, C_FILL, 4, W(300)),
    S(O_KNOB, KN_SMP, -64, W(400)), LISTEN(2), S(O_SHK, K_PAT, 0, W(400)), HOME, END};

/* ---- perform: each block makes sure the song plays, does its thing, puts back what it changed, listens ---------- */
static const u8 op_filter[] = { /* a filter sweep down and up, the resonance, the TYPE latched and turned */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_KNOB, KN_FILT, 0, W(300)), S(O_SWEEP, KN_FILT, -30, W(200)),
    S(O_SWEEP, KN_FILT, 30, W(300)), S(O_TAP, BTN_BOT, 0, W(200)), S(O_SWEEP, KN_FILT, 25, W(200)),
    S(O_SWEEP, KN_FILT, -25, W(300)), S(O_TAP, BTN_TOP, 0, W(200)), S(O_SHK, BTN_TOP, 0, W(300)), S(O_ENC, 0, 1, 0),
    LISTEN(1), S(O_ENC, 0, -1, W(300)), S(O_TAP, BTN_TOP, 0, W(300)), HOME, LISTEN(2), END};
static const u8 op_drive[] = { /* Overdrive up and down, BITS latched */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_KNOB, KN_DRIVE, 0, W(300)), S(O_SWEEP, KN_DRIVE, 20, W(300)),
    S(O_SWEEP, KN_DRIVE, -20, W(300)), S(O_SHK, BTN_BOT, 0, W(300)), S(O_ENC, 0, 4, 0), LISTEN(1), S(O_ENC, 0, -4, W(300)),
    S(O_TAP, BTN_BACK, 0, W(300)), HOME, LISTEN(2), END};
static const u8 op_sends[] = { /* reverb / delay sends; their editors (Shift + key): a row taken, turned, let go */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_KNOB, KN_FX, 0, W(300)), S(O_SWEEP, KN_FX, 20, W(300)), S(O_TAP, BTN_BOT, 0, W(200)),
    S(O_SWEEP, KN_FX, 15, W(300)), S(O_SHK, BTN_TOP, 0, W(400)), S(O_ENC, 0, 2, W(300)), S(O_TAP, BTN_CLICK, 0, W(200)),
    S(O_ENC, 0, 2, W(300)), S(O_TAP, BTN_CLICK, 0, W(200)), S(O_TAP, BTN_BACK, 0, W(300)), S(O_SHK, BTN_BOT, 0, W(400)),
    S(O_ENC, 0, 1, W(300)), S(O_TAP, BTN_CLICK, 0, W(200)), S(O_ENC, 0, -2, W(300)), S(O_TAP, BTN_CLICK, 0, W(200)),
    S(O_TAP, BTN_BACK, 0, W(300)), LISTEN(1), S(O_SWEEP, KN_FX, -15, W(200)), S(O_TAP, BTN_TOP, 0, W(200)),
    S(O_SWEEP, KN_FX, -20, W(300)), HOME, LISTEN(2), END};
static const u8 op_locks[] = { /* p-locks: on three tracks, a held trig, two of its parameters turned */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_PDN, CR, CT, W(200)), S(O_KNOB, RK, RD, W(250)), S(O_KNOB, RK, RD, W(250)),
    S(O_PUP, 0, 0, W(400)), S(O_LOOP, 1, 3, 0), LISTEN(1), HOME, LISTEN(2), END};
static const u8 op_locktrig[] = { /* lock trigs: an empty step held + click (a lock trig), its filter locked; a trig made
                                   * a lock trig and back */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_PDN, CR, CE, W(200)), S(O_TAP, BTN_CLICK, 0, W(200)), S(O_KNOB, KN_FILT, -12, W(300)),
    S(O_PUP, 0, 0, W(400)), LISTEN(1), S(O_PDN, CR, CT, W(200)), S(O_TAP, BTN_CLICK, 0, W(300)), S(O_PUP, 0, 0, 0),
    LISTEN(1), S(O_PDN, CR, CL, W(200)), S(O_TAP, BTN_CLICK, 0, W(300)), S(O_PUP, 0, 0, W(300)), HOME, LISTEN(2), END};
static const u8 op_chance[] = { /* chance pairs on a held trig: pair 1 (chance, action), Shift + NEXT: pairs 2 and 3,
                                 * Shift + PREV back to 1; three empty steps held + knob: new trigs with a chance */
    PLAY, S(O_CALL, C_PICK, PK_CHANCE, 0), S(O_ROW, V(0), 0, W(300)), S(O_KNOB, KN_CH, 0, W(400)),
    S(O_PDN, CR, CT, W(200)), S(O_KNOB, KN_CH, V(1), W(300)), S(O_PUP, 0, 0, W(300)), S(O_TAP, BTN_BOT, 0, W(200)),
    S(O_PDN, CR, CL, W(200)), S(O_KNOB, KN_CH, V(2), W(300)), S(O_PUP, 0, 0, W(300)), S(O_TAP, BTN_TOP, 0, W(200)),
    S(O_SHK, BTN_BOT, 0, W(300)), S(O_PDN, CR, CL, W(200)), S(O_KNOB, KN_CH, V(3), W(300)), S(O_PUP, 0, 0, W(300)),
    S(O_SHK, BTN_BOT, 0, W(300)), S(O_PDN, CR, CL, W(200)), S(O_KNOB, KN_CH, V(4), W(300)), S(O_PUP, 0, 0, W(300)),
    S(O_SHK, BTN_TOP, 0, W(200)), S(O_SHK, BTN_TOP, 0, W(300)), S(O_PDN, CR, CE, W(200)), S(O_KNOB, KN_CH, V(4), W(300)),
    S(O_PUP, 0, 0, W(300)), S(O_LOOP, 22, 3, 0), HOME, LISTEN(2), END};
static const u8 op_lfo[] = { /* two LFOs (by turn): Menu > LFO, its track, Rate / Shape / Depth / Sync (Shift + encoder),
                              * Map held: two knobs' parameters (Shift: each knob's second); every third time the
                              * Matrix; then the mapped page shown while it moves */
    PLAY, S(O_CALL, C_PICK, PK_LFO, 0), S(O_CALL, C_MENU, P_LFO, W(600)), S(O_TAPN, BTN_TOP, V(0), W(300)),
    S(O_PAD, V(1), SELECT_COL, W(300)), S(O_ENC, 0, -8, W(200)), S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_ENC, 0, V(5), W(200)),
    S(O_UP, BTN_SHIFT, 0, W(150)), S(O_ENC, 0, 1, W(200)), S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_ENC, 0, V(4), W(200)),
    S(O_UP, BTN_SHIFT, 0, W(150)), S(O_ENC, 0, 1, W(200)), S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_ENC, 0, 12, W(200)),
    S(O_UP, BTN_SHIFT, 0, W(150)), S(O_ENC, 0, 1, W(200)), S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_ENC, 0, V(7), W(200)),
    S(O_UP, BTN_SHIFT, 0, W(300)), S(O_DOWN, BTN_BOT, 0, W(200)), S(O_KNOB, V(2), 20, W(300)),
    S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_KNOB, V(2), 10, W(300)), S(O_UP, BTN_SHIFT, 0, W(150)),
    S(O_KNOB, V(3), -15, W(300)), S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_KNOB, V(3), 25, W(300)),
    S(O_UP, BTN_SHIFT, 0, W(150)), S(O_UP, BTN_BOT, 0, W(400)), S(O_UNLESS, 3, CO_V0 + 6, 0), S(O_TAP, BTN_BOT, 0, W(500)),
    S(O_KNOB, 14, 4, W(400)), S(O_TAP, BTN_BACK, 0, W(500)), S(O_TAP, BTN_BACK, 0, W(500)), HOME,
    S(O_KNOB, V(2), 0, W(300)), LISTEN(2), HOME, S(O_LOOP, 1, 2, 0), END};
static const u8 op_refill[] = { /* a track filled again (another type); undone half the time; Delete Steps, undo */
    PLAY, S(O_CALL, C_PICK, PK_REFILL, 0), S(O_ROW, V(0), 0, W(300)), S(O_CALL, C_FILL, V(1), W(300)), LISTEN(2),
    S(O_SKIP, 1, 50, 0), S(O_SHK, BTN_BACK, 0, W(400)), S(O_SHK, K_FILL, 0, W(300)), LISTEN(1), S(O_SHK, BTN_BACK, 0, W(400)),
    HOME, LISTEN(2), END};
static const u8 op_vari[] = { /* a variation: the row's variation view, variation 2 queued, heard, filled if empty;
                               * variation 1 again, the view closed */
    PLAY, S(O_CALL, C_PICK, PK_ROWS, 0), S(O_ROW, V(0), 0, W(300)), S(O_PAD, CR, C_VAR, W(300)), S(O_PAD, CR, 1, W(300)),
    LISTEN(1), S(O_PAD, CR, C_VAR, W(400)), S(O_UNLESS, 1, CO_EMPTY, 0), S(O_CALL, C_FILL, 8, W(300)), LISTEN(2),
    S(O_PAD, CR, C_VAR, W(300)), S(O_PAD, CR, 0, W(300)), LISTEN(1), S(O_PAD, CR, C_VAR, W(300)), HOME, LISTEN(2), END};
static const u8 op_patterns[] = { /* pattern 2: (first) pattern 1 copied onto it; queued at the pattern's end, heard,
                                   * its colour, pattern 1 again */
    PLAY, S(O_TAP, K_PAT, 0, W(400)), S(O_PDN, 0, 0, W(200)), S(O_TAP, K_COPY, 0, W(300)), S(O_PUP, 0, 0, W(300)),
    S(O_PDN, 0, 1, W(200)), S(O_SHK, K_COPY, 0, W(300)), S(O_ENC, 0, 2, W(300)), S(O_PUP, 0, 0, W(300)),
    S(O_PAD, 0, 1, W(300)), S(O_TAP, K_PAT, 0, W(300)), LISTEN(2), S(O_CALL, C_PICK, PK_REFILL, 0),
    S(O_ROW, V(0), 0, W(300)), S(O_CALL, C_FILL, V(1), W(300)), LISTEN(2), S(O_TAP, K_PAT, 0, W(400)),
    S(O_PAD, 0, 0, W(300)), S(O_TAP, K_PAT, 0, W(300)), LISTEN(2), HOME, END};
static const u8 op_mutes[] = { /* mute two tracks in turn, back in; a solo, let go */
    PLAY, S(O_CALL, C_PICK, PK_ROWS, 0), S(O_PAD, V(0), C_MUTE, 0), LISTEN(1), S(O_PAD, V(1), C_MUTE, 0), LISTEN(2),
    S(O_PAD, V(0), C_MUTE, W(200)), S(O_PAD, V(1), C_MUTE, 0), LISTEN(1), S(O_PAD, V(2), C_SOLO, 0), LISTEN(2),
    S(O_PAD, V(2), C_SOLO, 0), HOME, LISTEN(2), END};
static const u8 op_perform[] = { /* Perform: a track, each effect group's pad held a beat (two rows of strength) */
    PLAY, S(O_TAP, BTN_PERFORM, 0, W(400)), S(O_PAD, RR, SELECT_COL, W(300)), S(O_PDN, 3, 0, W(500)), S(O_PUP, 0, 0, W(200)),
    S(O_PDN, 5, 2, W(500)), S(O_PUP, 0, 0, W(200)), S(O_PDN, 2, 4, W(500)), S(O_PUP, 0, 0, W(200)), S(O_PDN, 4, 6, W(500)),
    S(O_PUP, 0, 0, W(200)), S(O_PDN, 3, 8, W(500)), S(O_PUP, 0, 0, W(200)), S(O_PDN, 6, 10, W(500)),
    S(O_PUP, 0, 0, W(200)), S(O_PDN, 1, 12, W(500)), S(O_PUP, 0, 0, W(200)), S(O_PDN, 3, 14, W(500)),
    S(O_PUP, 0, 0, W(200)), S(O_TAP, BTN_PERFORM, 0, W(400)), HOME, LISTEN(2), END};
static const u8 op_liverec[] = { /* a Live Rec take on the isometric keyboard: the melody track, eighths, transposed */
    PLAY, S(O_ROW, 6, 0, W(300)), HOME, S(O_TAP, BTN_VIEW, 0, W(300)), S(O_TAP, BTN_VIEW, 0, W(400)), LISTEN(1),
    S(O_TAP, BTN_BACK, 0, W(150)), S(O_PAD, RR, CA, W(180)), S(O_LOOP, 7, 8, 0), S(O_ENC, 0, 2, W(100)),
    S(O_PAD, RR, CA, W(180)), S(O_LOOP, 10, 4, 0), S(O_TAP, BTN_BACK, 0, W(300)), S(O_TAP, BTN_VIEW, 0, W(300)), HOME,
    LISTEN(2), END};
static const u8 op_slicer[] = { /* the Slicer on the break: the count, a slice played, a cut moved / split / merged,
                                 * PLACE (a way by turn) */
    PLAY, S(O_CALL, C_PICK, PK_SLICE, 0), S(O_ROW, 7, 0, W(300)), S(O_KNOB, KN_SE, 0, W(500)), S(O_TAP, BTN_TOP, 0, W(200)),
    S(O_ENC, 0, V(1), W(400)), S(O_PAD, 0, 3, W(300)), S(O_TAP, BTN_BOT, 0, W(200)), S(O_ENC, 0, 3, W(300)),
    S(O_TAP, BTN_CLICK, 0, W(300)), S(O_SHK, BTN_CLICK, 0, W(300)), S(O_SHK, BTN_BOT, 0, W(400)),
    S(O_ENCTO, V(0), 0, W(400)), S(O_TAP, BTN_CLICK, 0, W(500)), HOME, LISTEN(2), END};
static const u8 op_tempo[] = { /* tempo: the knob up and back, then four taps (Shift + top key on its page) */
    PLAY, S(O_KNOB, KN_TEMPO, 0, W(300)), S(O_SWEEP, KN_TEMPO, 6, 0), LISTEN(1), S(O_SWEEP, KN_TEMPO, -6, W(300)),
    S(O_DOWN, BTN_SHIFT, 0, W(100)), S(O_TAP, BTN_TOP, 0, W(410)), S(O_LOOP, 6, 4, 0), S(O_UP, BTN_SHIFT, 0, W(300)), HOME,
    LISTEN(1), END};
static const u8 op_rnd[] = { /* Randomize: a type (stock's and FreePlay's), applied to a track, undone half the time */
    PLAY, S(O_CALL, C_PICK, PK_RND, 0), S(O_ROW, V(1), 0, W(300)), S(O_KNOB, KN_RND, 0, W(300)), S(O_TAP, BTN_BOT, 0, W(200)),
    S(O_ENCTO, V(0), 0, W(300)), S(O_TAP, BTN_TOP, 0, W(200)), S(O_KNOB, KN_RND, 30, W(300)), S(O_TAP, K_RND, 0, W(300)),
    LISTEN(2), S(O_SKIP, 1, 50, 0), S(O_SHK, BTN_BACK, 0, W(300)), HOME, LISTEN(2), END};
static const u8 op_copy[] = { /* copy / paste: a trig onto an empty step; undo, redo */
    PLAY, S(O_ROW, RR, 0, W(300)), S(O_PDN, CR, CT, W(150)), S(O_TAP, K_COPY, 0, W(200)), S(O_PUP, 0, 0, W(300)),
    S(O_PDN, CR, CE, W(150)), S(O_SHK, K_COPY, 0, W(200)), S(O_PUP, 0, 0, 0), LISTEN(1), S(O_SHK, BTN_BACK, 0, 0),
    LISTEN(1), S(O_SHK, BTN_PERFORM, 0, W(300)), HOME, LISTEN(2), END};
static const u8 op_startend[] = { /* Start / End: the cursor scrubbed, Start and End set, undone; the sample view */
    PLAY, S(O_CALL, C_PICK, PK_ROWS, 0), S(O_ROW, V(0), 0, W(300)), S(O_KNOB, KN_SE, 0, W(400)), S(O_ENC, 0, 20, W(300)),
    S(O_TAP, BTN_TOP, 0, W(300)), S(O_ENC, 0, 40, W(300)), S(O_TAP, BTN_BOT, 0, 0), LISTEN(2), S(O_SHK, BTN_BACK, 0, W(300)),
    S(O_SHK, BTN_BACK, 0, W(300)), HOME, S(O_TAP, BTN_BOT, 0, W(500)), S(O_ENC, 0, 1, W(500)), S(O_ENC, 0, -1, W(500)), HOME, LISTEN(2), END};
static const u8 op_b2perf[] = { /* bank 2: velocity swept, a note locked; the MIDI track's ARP on for two bars */
    PLAY, S(O_SHK, K_PAT, 0, W(400)), S(O_ROW, 0, 0, W(300)), S(O_KNOB, KN_VOL, 0, W(300)), S(O_SWEEP, KN_VOL, -20, W(200)),
    S(O_SWEEP, KN_VOL, 20, W(300)), S(O_PDN, CR, CT, W(200)), S(O_KNOB, KN_NOTE, 7, W(300)), S(O_PUP, 0, 0, W(300)),
#if EXPORT_STEMS == 13 /* the Play+: a held synth trig, its Patch lock (bottom key, knob 2) */
    S(O_PDN, CR, CT, W(200)), S(O_TAP, BTN_BOT, 0, W(300)), S(O_KNOB, KN_SMP, 1, W(300)), S(O_PUP, 0, 0, W(300)),
    S(O_TAP, BTN_TOP, 0, W(200)),
#endif
    S(O_ROW, 1, 0, W(300)), S(O_KNOB, KN_REP, 0, W(400)), S(O_SHK, BTN_TOP, 0, W(400)), S(O_TAP, BTN_CLICK, 0, W(200)),
    S(O_ENC, 0, 1, W(200)), S(O_TAP, BTN_CLICK, 0, 0), LISTEN(2), S(O_TAP, BTN_CLICK, 0, W(200)), S(O_ENC, 0, -1, W(200)),
    S(O_TAP, BTN_CLICK, 0, W(200)), S(O_TAP, BTN_BACK, 0, W(300)), S(O_TAP, BTN_BACK, 0, W(300)),
    S(O_SHK, K_PAT, 0, W(400)), HOME, LISTEN(2), END};
static const u8 op_load[] = { /* a sample loaded while the song plays */
    PLAY, S(O_CALL, C_MENU, P_LOADF, W(1500)), S(O_CALL, C_LOADWAV, 0, W(500)), S(O_CALL, C_SETTLE, 0, W(500)), HOME,
    LISTEN(1), END};
static const u8 op_length[] = { /* a track shortened to 12 for two bars, back to 16; Play Mode turned for a bar, back */
    PLAY, S(O_CALL, C_PICK, PK_ROWS, 0), S(O_ROW, V(0), 0, W(300)), S(O_CALL, C_LEN, 12, 0), LISTEN(2),
    S(O_CALL, C_LEN, 16, W(300)), S(O_TAP, BTN_BOT, 0, W(300)), S(O_KNOB, KN_LEN, 1, 0), LISTEN(1),
    S(O_TAP, BTN_BOT, 0, W(300)), S(O_KNOB, KN_LEN, -1, W(300)), S(O_TAP, BTN_TOP, 0, W(200)), HOME, LISTEN(2), END};

/* ---- the pause, the close ------------------------------------------------------------------------------------- */
static const u8 op_savep[] = {PLAY, S(O_CALL, C_MENU, P_SAVE, W(600)), S(O_CALL, C_SAVE, 0, W(1000)), HOME, LISTEN(1), END};
static const u8 op_saver[] = {S(O_CALL, C_SAVER, 0, W(1000)), PLAY, HOME, LISTEN(1), END}; /* (a pad wakes it) */
static const u8 op_saver2[] = {S(O_CALL, C_SAVER, 1, W(1000)), HOME, END};               /* (a knob) */
static const u8 op_save[] = {PLAY, S(O_CALL, C_MENU, P_SAVE, W(600)), S(O_CALL, C_SAVE, 0, W(1000)), HOME, END};

static const struct block setup[] = {{"new project", op_newproj, 60}, {"sample pack", op_pack, 240}};
static const struct block build[] = {
    {"kick", op_kick, 60},        {"snare", op_snare, 60},   {"hats", op_hats, 60},    {"perc", op_perc, 60},
    {"finger drums", op_fingers, 60}, {"bass", op_bass, 60}, {"melody", op_melody, 60}, {"break", op_break, 60},
    {"bank 2", op_bank2, 60}};
static const struct block perform[] = {
    {"filter sweep", op_filter, 60}, {"drive", op_drive, 60},       {"sends", op_sends, 60},    {"p-locks", op_locks, 60},
    {"lock trigs", op_locktrig, 60}, {"chance", op_chance, 60},     {"LFO", op_lfo, 90},        {"refill", op_refill, 60},
    {"variation", op_vari, 60},      {"patterns", op_patterns, 90}, {"mute / solo", op_mutes, 60}, {"perform", op_perform, 60},
    {"live rec", op_liverec, 60},    {"slicer", op_slicer, 60},     {"tempo", op_tempo, 60},    {"randomize", op_rnd, 60},
    {"copy / paste", op_copy, 60},   {"start / end", op_startend, 60}, {"bank 2", op_b2perf, 60}, {"load a sample", op_load, 200},
    {"length / play mode", op_length, 60}};
static const struct block pause[] = {{"save while playing", op_savep, 200}, {"screensaver", op_saver, 150}};
static const struct block closing[] = {{"screensaver (a knob)", op_saver2, 150}, {"save project", op_save, 200}};
#define NSETUP (sizeof setup / sizeof setup[0])
#define NBUILD (sizeof build / sizeof build[0])
#define NPERF (sizeof perform / sizeof perform[0])
#define NPAUSE (sizeof pause / sizeof pause[0])
#define NCLOSE (sizeof closing / sizeof closing[0])
_Static_assert(NPERF <= sizeof(((struct st *)0)->order), "order[] holds a pass");

/* ---- the end: stock's power-off (what holding the power key 1.5 s calls: the platform's vtable +0x34) ------------ */
#ifndef APP_POWER /* stock's power-key state inside the app: +4 the platform (Play+ FUN_600ce268, RT 0x60044cdc) */
#define APP_POWER (EXPORT_STEMS == 13 ? 0x46a0 : 0x30a0)
#endif
static void st_power_off(struct st *s)
{
    void *pl = cfw_ptr_ok(s->app) ? PTR((char *)s->app + APP_POWER, 4) : 0;
    if (cfw_ptr_ok(pl) && CFW_IS_CODE(U32(*(void **)pl, 0x34)))
        VFN(pl, 0x34, void)(pl);
}
