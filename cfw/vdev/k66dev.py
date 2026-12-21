"""The original Play's K66 board in the virtual device: display chips on DSPI2, found by logging the
boot's SPI frames and GPIO edges (both chips share DSPI2 PCS0; each has its own GPIO chip select):
  * EVE (BT81x)  CS = PTD15 (low = selected)        -> eve.EVE, the same model as on the RT boards
  * ILI9341      CS = PTC18, D/C = PTB19 (0 = cmd)  -> display.ILI9341 (power-on / init traffic only)
"""
import display
import eve

PTB, PTC, PTD = 0x400FF040, 0x400FF080, 0x400FF0C0
EVE_CS = (PTD, 15)
ILI_CS, ILI_DC = (PTC, 18), (PTB, 19)


def attach(vp):
    e = eve.EVE(vp)
    d = display.ILI9341(vp)
    d.dc = lambda: (vp.mmio_w.get(ILI_DC[0], 0) >> ILI_DC[1]) & 1

    def cs_edge(vp, base, val):
        if base != EVE_CS[0]:
            return
        lvl = (val >> EVE_CS[1]) & 1
        if lvl == 0 and e.tx is None:
            e.tx = bytearray()
        elif lvl == 1 and e.tx is not None:
            e.end_transaction()
            e.tx = None
    e.cs_edge = cs_edge
    vp.gpio_watch.append(cs_edge)

    def dev(bus, word, pushr):
        if e.tx is not None:
            return e.spi(bus, word, pushr)
        if not (vp.mmio_w.get(ILI_CS[0], 0) >> ILI_CS[1]) & 1:
            return d.spi(bus, word, pushr)
        return 0
    vp.spi[2].device = dev
    vp.eve, vp.display = e, d
    install_card_detect(vp)
    install_sd_host(vp)
    return e


def install_sd_host(vp):
    """No SDHC model: the host init and the card's identification succeed at once; FatFs then reads the
    card through disk_read (hle.install_sd)."""
    import hle
    p = hle.PLAY_160_K66
    hle.hle(vp, p['sd_host_init'], lambda vp, *a: 0)
    hle.hle(vp, p['sd_card_init'], lambda vp, *a: 0, 'sd_card_init')
    for a in p['sd_card_cfg']:
        hle.hle(vp, a, lambda vp, *a: 0)


DIGITAL_READ = 0x13914      # Teensy digitalRead(pin)
CARD_DETECT_SITE = 0x376C   # HAL card poll 0x3744: digitalRead(card-detect pin) == 0 -> card present


def install_card_detect(vp):
    """The card-detect switch reads low while a card is in (vp.card_in, default True)."""
    from unicorn import arm_const as A
    vp.card_in = True

    def dr(vp):
        mu = vp.mu
        if (mu.reg_read(A.UC_ARM_REG_LR) & ~1) == CARD_DETECT_SITE:
            vp.card_pin = mu.reg_read(A.UC_ARM_REG_R0)
            mu.reg_write(A.UC_ARM_REG_R0, 0 if vp.card_in else 1)
            mu.reg_write(A.UC_ARM_REG_PC, mu.reg_read(A.UC_ARM_REG_LR))
    vp.hook_addr(DIGITAL_READ, dr)
