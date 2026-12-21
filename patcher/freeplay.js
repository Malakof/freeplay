/* Applies a FreePlay patch package to an official firmware file, in the browser (and opens Polyend's zip, and
 * writes the zip the installer hands out). The same steps as patcher/ppf.py
 * (patched, then appended), so the output is byte-identical to the tested build; the page checks that by SHA-256.
 *
 * A .ppf is Intel HEX text. Only the data bytes and the checksum of the lines that change are rewritten, and new lines
 * are inserted after the image's last line. Every other line stays exactly as it was. */
var FreePlay = (function () {
  'use strict';

  function hexByte(v) {
    return (v < 16 ? '0' : '') + v.toString(16).toUpperCase();
  }

  function hexToBytes(s) {
    var out = new Uint8Array(s.length / 2);
    for (var i = 0; i < out.length; i++) out[i] = parseInt(s.substr(i * 2, 2), 16);
    return out;
  }

  /* the file's lines, and the data records with their full addresses (Number, up to 2^32) */
  function parse(text) {
    var eol = text.slice(0, 4096).indexOf('\r\n') >= 0 ? '\r\n' : '\n';
    var lines = text.split(eol), records = [], upper = 0, seg = 0, segMode = false;
    for (var n = 0; n < lines.length; n++) {
      var line = lines[n];
      if (!line) continue;
      if (line.charAt(0) !== ':') throw new Error('Line ' + (n + 1) + ' is not Intel HEX');
      var count = parseInt(line.substr(1, 2), 16);
      var off = parseInt(line.substr(3, 4), 16);
      var type = parseInt(line.substr(7, 2), 16);
      if (line.length !== 11 + count * 2) throw new Error('Line ' + (n + 1) + ' has a bad length');
      if (type === 0) {
        records.push({ line: n, count: count, off: off, addr: upper + seg + off, segMode: segMode });
      } else if (type === 2) {
        seg = parseInt(line.substr(9, 4), 16) * 16;
        upper = 0;
        segMode = true;
      } else if (type === 4) {
        upper = parseInt(line.substr(9, 4), 16) * 65536;
        seg = 0;
        segMode = false;
      }
    }
    return { eol: eol, lines: lines, records: records };
  }

  /* in-place changes: data bytes and checksum only */
  function patch(f, patches) {
    var want = new Map();
    Object.keys(patches).forEach(function (k) {
      var a = parseInt(k, 16), d = hexToBytes(patches[k]);
      for (var i = 0; i < d.length; i++) want.set(a + i, d[i]);
    });
    var done = 0;
    f.records.forEach(function (r) {
      var hit = false, i;
      for (i = 0; i < r.count; i++) {
        if (want.has(r.addr + i)) { hit = true; break; }
      }
      if (!hit) return;
      var old = f.lines[r.line], b = hexToBytes(old.slice(1)), sum = 0;
      for (i = 0; i < r.count; i++) {
        if (want.has(r.addr + i)) {
          b[4 + i] = want.get(r.addr + i);
          done++;
        }
      }
      for (i = 0; i < 4 + r.count; i++) sum += b[i];
      b[4 + r.count] = (-sum) & 0xff;
      var s = ':';
      for (i = 0; i < b.length; i++) s += hexByte(b[i]);
      f.lines[r.line] = s;
    });
    if (done !== want.size) throw new Error('The firmware file does not have the expected layout');
  }

  function record(bytes) {
    var sum = 0, s = ':', i;
    for (i = 0; i < bytes.length; i++) sum += bytes[i];
    for (i = 0; i < bytes.length; i++) s += hexByte(bytes[i]);
    return s + hexByte((-sum) & 0xff);
  }

  /* type 04 (linear), or type 02 (segment = address >> 4) where the image uses those: the Play's K66 image */
  function addressRecord(upper16, segMode) {
    if (segMode) {
      if (upper16 > 0xf) throw new Error('The firmware file does not have the expected layout');
      return record([2, 0, 0, 2, (upper16 << 12) >> 8, 0]);
    }
    return record([2, 0, 0, 4, upper16 >> 8, upper16 & 0xff]);
  }

  /* new lines after the record that ends at `after`; a block crossing 64 KB gets an address record there */
  function append(f, after, blobs) {
    var anchors = f.records.filter(function (r) { return r.addr + r.count === after; });
    if (anchors.length !== 1) throw new Error('The firmware file does not have the expected layout');
    var anchor = anchors[0], base = anchor.addr - anchor.off, cur = base, fresh = [];
    Object.keys(blobs).map(function (k) { return parseInt(k, 16); }).sort(function (x, y) { return x - y; }).forEach(function (a) {
      var data = hexToBytes(blobs['0x' + a.toString(16)]), k = 0;
      while (k < data.length) {
        var ra = a + k, n = Math.min(16, 0x10000 - (ra % 0x10000), data.length - k);
        if (!(cur <= ra && ra < cur + 0x10000)) {
          cur = ra - (ra % 0x10000);
          fresh.push(addressRecord(cur / 0x10000, anchor.segMode));
        }
        var off = ra - cur, line = [n, off >> 8, off & 0xff, 0];
        for (var i = 0; i < n; i++) line.push(data[k + i]);
        fresh.push(record(line));
        k += n;
      }
    });
    if (cur !== base) fresh.push(addressRecord(base / 0x10000, anchor.segMode));
    Array.prototype.splice.apply(f.lines, [anchor.line + 1, 0].concat(fresh));
  }

  /* bytes in, bytes out */
  function apply(bytes, pkg) {
    var text = new TextDecoder('ascii').decode(bytes);
    var f = parse(text);
    patch(f, pkg.patches);
    var out = f;
    pkg.appends.forEach(function (ap) {
      /* parse again after each insertion, as ppf.py does: line numbers have moved */
      out = parse(out.lines.join(out.eol));
      append(out, parseInt(ap.after, 16), ap.blobs);
    });
    return new TextEncoder().encode(out.lines.join(out.eol));
  }

  /* the .ppf in a zip as Polyend serves it (stored or deflated, found through the zip's directory; macOS's
   * __MACOSX / "._" entries skipped); bytes that aren't a zip come back as they are. Errors: 'zip-no-ppf',
   * 'zip-unsupported' (a browser without DecompressionStream, or another method) */
  function unzip(u8) {
    var v = new DataView(u8.buffer, u8.byteOffset, u8.length), e = u8.length - 22;
    if (u8.length < 22 || v.getUint32(0, true) !== 0x04034b50) return Promise.resolve(u8);
    while (e > 0 && v.getUint32(e, true) !== 0x06054b50) e--;
    for (var i = 0, p = e > 0 ? v.getUint32(e + 16, true) : 0; e > 0 && i < v.getUint16(e + 10, true); i++) {
      var nl = v.getUint16(p + 28, true), name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nl));
      var method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), h = v.getUint32(p + 42, true);
      p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
      if (!/\.ppf$/i.test(name) || /(^|\/)(__MACOSX\/|\._)/.test(name)) continue;
      var d = h + 30 + v.getUint16(h + 26, true) + v.getUint16(h + 28, true), raw = u8.subarray(d, d + size);
      if (method === 0) return Promise.resolve(raw);
      if (method !== 8 || typeof DecompressionStream === 'undefined') return Promise.reject(new Error('zip-unsupported'));
      return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()
        .then(function (b) { return new Uint8Array(b); });
    }
    return Promise.reject(new Error('zip-no-ppf'));
  }

  var CRC = [];
  for (var n = 0, c, k; n < 256; CRC[n++] = c >>> 0) {
    for (c = n, k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ c >>> 1 : c >>> 1;
  }

  /* [[path, bytes]] -> a zip Blob (stored, UTF-8 names, dated now) */
  function zip(files) {
    var parts = [], dir = [], off = 0, size = 0, now = new Date(), enc = new TextEncoder();
    var date = (now.getFullYear() - 1980) << 9 | (now.getMonth() + 1) << 5 | now.getDate();
    var time = now.getHours() << 11 | now.getMinutes() << 5 | now.getSeconds() >> 1;
    files.forEach(function (f) {
      var name = enc.encode(f[0]), d = f[1], crc = -1, i;
      for (i = 0; i < d.length; i++) crc = CRC[(crc ^ d[i]) & 0xff] ^ crc >>> 8;
      var lh = new DataView(new ArrayBuffer(30)), ch = new DataView(new ArrayBuffer(46));
      [[lh, 4], [ch, 6]].forEach(function (x) {
        var w = x[0], o = x[1];
        w.setUint16(o, 20, true);             /* version needed */
        w.setUint16(o + 2, 0x800, true);      /* UTF-8 names */
        w.setUint16(o + 6, time, true);
        w.setUint16(o + 8, date, true);
        w.setUint32(o + 10, (crc ^ -1) >>> 0, true);
        w.setUint32(o + 14, d.length, true);
        w.setUint32(o + 18, d.length, true);
        w.setUint16(o + 22, name.length, true);
      });
      lh.setUint32(0, 0x04034b50, true);
      ch.setUint32(0, 0x02014b50, true);
      ch.setUint16(4, 20, true);
      ch.setUint32(42, off, true);
      parts.push(lh, name, d);
      dir.push(ch, name);
      off += 30 + name.length + d.length;
      size += 46 + name.length;
    });
    var end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, files.length, true);
    end.setUint16(10, files.length, true);
    end.setUint32(12, size, true);
    end.setUint32(16, off, true);
    return new Blob(parts.concat(dir, [end]), { type: 'application/zip' });
  }

  return { apply: apply, unzip: unzip, zip: zip };
})();
if (typeof module !== 'undefined') module.exports = FreePlay;
