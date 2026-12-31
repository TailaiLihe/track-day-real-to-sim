#!/usr/bin/env python3
# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Build a private, single-file circuit review board from local stills."""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import zlib


MIB = 1024 * 1024
IMAGE_LIMIT = 12 * MIB
TOTAL_LIMIT = 64 * MIB
PIXEL_LIMIT = 36_000_000
ROW_LIMIT = 240
KINDS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}
STAGES = ("real", "clay", "old", "new")
FIELDS = ("station", "time", "title", *STAGES, "note")
PNG = b"\x89PNG\r\n\x1a\n"


def require(condition, message="Damaged or unsupported image container. Export a new still"):
    if not condition:
        raise ValueError(message)


def dimensions(w, h):
    require(0 < w <= 16384 and 0 < h <= 16384 and w * h <= PIXEL_LIMIT,
            "Image dimensions invalid or over the limit")
    return w, h


def exif_orientation(data):
    """Fail closed on rotated EXIF. Removing orientation must not silently turn a frame."""
    if data.startswith(b"Exif\0\0"):
        data = data[6:]
    require(data[:2] in (b"II", b"MM") and len(data) >= 8)
    order = "<" if data[:2] == b"II" else ">"
    magic, start = struct.unpack_from(order + "HI", data, 2)
    require(magic == 42 and start + 2 <= len(data))
    n = struct.unpack_from(order + "H", data, start)[0]
    require(start + 2 + n * 12 <= len(data))
    for i in range(n):
        tag, kind, count, value = struct.unpack_from(order + "HHIH", data, start + 2 + 12 * i)
        if tag == 274:
            require(kind == 3 and count == 1 and value == 1,
                    "Image relies on an orientation tag. Rotate it upright before exporting")


def png(data):
    """Pass only display chunks with valid CRC. Bound non-interlaced raster expansion."""
    require(data.startswith(PNG))
    i, seen_idat, palette, count = 8, False, False, 0
    out = bytearray(PNG)
    inflater = zlib.decompressobj()
    while i + 12 <= len(data):
        size, tag = struct.unpack_from(">I4s", data, i)
        end = i + size + 12
        require(end <= len(data))
        payload = data[i + 8:end - 4]
        require(zlib.crc32(data[i + 4:end - 4]) == int.from_bytes(data[end - 4:end], "big"))
        require(tag not in (b"acTL", b"fcTL", b"fdAT"), "Animated images are unsupported")
        if i == 8:
            require(tag == b"IHDR" and size == 13)
            w, h, bits, mode, comp, filt, interlace = struct.unpack(">IIBBBBB", payload)
            dimensions(w, h)
            allowed = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                       4: (8, 16), 6: (8, 16)}
            require(bits in allowed.get(mode, ()) and comp == filt == interlace == 0,
                    "Export a non-interlaced PNG")
            channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[mode]
            stride = 1 + (w * channels * bits + 7) // 8
        elif tag == b"PLTE":
            require(not seen_idat and not palette and 0 < size <= 768 and size % 3 == 0)
            palette = True
        elif tag == b"tRNS":
            require(not seen_idat and 0 < size <= 256)
        elif tag == b"IDAT":
            require(mode != 3 or palette)
            seen_idat = True
            while payload:
                block = inflater.decompress(payload, 262144)
                require(not inflater.unused_data and count + len(block) <= stride * h)
                require(all(b <= 4 for b in block[(-count) % stride::stride]))
                count += len(block)
                payload = inflater.unconsumed_tail
        elif tag == b"IEND":
            require(size == 0 and end == len(data) and seen_idat and inflater.eof)
            require(count == stride * h)
            out.extend(data[i:end])
            return w, h, bytes(out)
        else:
            if tag == b"eXIf":
                exif_orientation(payload)
            require(97 <= tag[0] <= 122)
            i = end
            continue
        out.extend(data[i:end])
        i = end
    raise ValueError("PNG is missing its end chunk")


def jpeg(data):
    """Keep JPEG coding markers and entropy scans, discard metadata and thumbnails."""
    require(data[:2] == b"\xff\xd8")
    i, size, scans, dqt, markers = 2, None, 0, False, 0
    out = bytearray(data[:2])
    while i + 2 <= len(data):
        markers += 1
        require(markers <= 4096 and data[i] == 255)
        while i + 2 <= len(data) and data[i + 1] == 255:
            i += 1
        tag = data[i + 1]
        if tag == 217:
            require(i + 2 == len(data) and size and scans and dqt)
            out.extend(data[i:])
            return *size, bytes(out)
        require(i + 4 <= len(data))
        n = int.from_bytes(data[i + 2:i + 4], "big")
        end = i + 2 + n
        require(n >= 2 and end <= len(data))
        payload = data[i + 4:end]
        if 224 <= tag <= 239 or tag == 254:
            if tag == 225 and payload.startswith(b"Exif\0\0"):
                exif_orientation(payload)
            i = end
            continue
        if tag in (192, 193, 194):
            require(size is None and len(payload) >= 6 and payload[0] == 8)
            h, w, components = struct.unpack_from(">HHB", payload, 1)
            require(components in (1, 3) and n == 8 + 3 * components,
                    "Convert to grayscale or sRGB JPEG first")
            size = dimensions(w, h)
        elif tag == 219:
            require(65 <= len(payload) <= 516)
            dqt = True
        elif tag == 196:
            require(17 <= len(payload) <= 2200)
        elif tag == 221:
            require(n == 4)
        elif tag == 218:
            require(size and payload and 1 <= payload[0] <= 3 and n == 6 + 2 * payload[0])
            stop = end
            while True:
                stop = data.find(b"\xff", stop)
                require(stop >= 0 and stop + 1 < len(data))
                after = data[stop + 1]
                if after == 0 or 208 <= after <= 215:
                    stop += 2
                else:
                    break
            require(stop > end)
            scans += 1
            end = stop
        else:
            raise ValueError("Unsupported JPEG encoding")
        out.extend(data[i:end])
        i = end
    raise ValueError("JPEG has no end marker")


def webp(data):
    """Allow a single VP8 or VP8L frame with optional alpha, never animation."""
    require(data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    require(int.from_bytes(data[4:8], "little") + 8 == len(data))
    i, size, canvas, alpha = 12, None, None, False
    out = bytearray(b"WEBP")
    while i < len(data):
        require(i + 8 <= len(data))
        tag, n = struct.unpack_from("<4sI", data, i)
        end = i + 8 + n
        require(end + (n & 1) <= len(data))
        payload = data[i + 8:end]
        if tag == b"VP8X":
            require(i == 12 and n == 10 and not (payload[0] & 2), "Animated WebP images are unsupported")
            canvas = dimensions(1 + int.from_bytes(payload[4:7], "little"),
                                1 + int.from_bytes(payload[7:10], "little"))
            payload = bytes([payload[0] & 16, 0, 0, 0]) + payload[4:]
        elif tag == b"VP8 ":
            require(not size and n > 10 and not (payload[0] & 1) and payload[3:6] == b"\x9d\x01*")
            w, h = struct.unpack_from("<HH", payload, 6)
            size = dimensions(w & 16383, h & 16383)
        elif tag == b"VP8L":
            require(not size and not alpha and n > 5 and payload[0] == 47)
            value = int.from_bytes(payload[1:5], "little")
            require(value >> 29 == 0)
            size = dimensions((value & 16383) + 1, ((value >> 14) & 16383) + 1)
        elif tag == b"ALPH":
            require(canvas and not size and not alpha and n > 1)
            alpha = True
        elif tag in (b"EXIF", b"ICCP", b"XMP "):
            if tag == b"EXIF":
                exif_orientation(payload)
            i = end + (n & 1)
            continue
        else:
            raise ValueError("Unsupported WebP chunk")
        out.extend(data[i:i + 8])
        out.extend(payload)
        if n & 1:
            out.append(0)
        i = end + (n & 1)
    require(size and (not canvas or canvas == size))
    return *size, b"RIFF" + struct.pack("<I", len(out)) + out


def read_still(root, name, budget):
    """Never expand paths, follow symlinks, read devices, or accept unknown suffixes."""
    parts = name.split("/")
    require(len(name) <= 512 and len(parts) <= 12 and not re.search(r'[\\:\x00-\x1f]', name),
            "Use a relative image path inside the CSV folder")
    p = root
    for part in parts:
        require(part and not part.startswith(".") and part == part.strip().rstrip(".")
                and not re.match(r"^(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|$)", part, re.I),
                "Hidden files, device names and directory traversal are unsupported")
        p = p / part
        require(not p.is_symlink() and not getattr(p, "is_junction", lambda: False)(),
                "Image paths cannot pass through links")
    fmt = KINDS.get(p.suffix.lower())
    require(fmt, "Use JPEG, PNG or WebP")
    require(root in p.resolve(strict=True).parents, "Image outside the CSV folder")
    info = p.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Use a regular image copy")
    limit = min(IMAGE_LIMIT, budget)
    require(0 < info.st_size <= limit, "Individual or total image size exceeds the limit")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(p, flags), "rb") as f:
        now = os.fstat(f.fileno())
        require(os.path.samestat(info, now) and stat.S_ISREG(now.st_mode), "File changed during reading")
        data = f.read(limit + 1)
    require(len(data) == info.st_size)
    w, h, raw = {"jpeg": jpeg, "png": png, "webp": webp}[fmt](data)
    url = "data:image/" + fmt + ";base64," + base64.b64encode(raw).decode("ascii")
    return len(data), {"w": w, "h": h, "url": url}


def collect(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.suffix.lower() == ".csv",
            "Choose a regular CSV file")
    with path.open("rb") as stream:
        raw = stream.read(MIB + 1)
    require(len(raw) <= MIB, "CSV exceeds 1 MiB")
    root = path.resolve().parent
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    require(len(set(header)) == len(header) and set(header) in (set(FIELDS), set(FIELDS) | {"route"}),
            "Use the template header. The route column is optional")
    rows, images, lookup, content, seen = [], [], {}, {}, set()
    budget = TOTAL_LIMIT
    for values in reader:
        if not values:
            continue
        label = f"CSV row {reader.line_num}"
        require(len(rows) < ROW_LIMIT and len(values) == len(header), label + " has an invalid row or column count")
        row = {name: v.strip() for name, v in zip(header, values)}
        route = row.setdefault("route", "")
        require(all(len(v) <= 800 and "\x00" not in v for v in row.values()), label + " contains invalid or oversized values")
        require(row["station"] and row["title"] and len(row["station"]) <= 48 and
                len(route) <= 80 and len(row["title"]) <= 160, label + " has an invalid station, route or title")
        key = (route, row["station"])
        require(key not in seen, label + " duplicates a station on the same route")
        seen.add(key)
        stamps = row["time"]
        require(not stamps or re.fullmatch(r"(?:\d{1,3}:)?\d{1,3}:[0-5]\d(?:\.\d{1,3})?", stamps),
                label + " needs minutes and seconds or hours, minutes and seconds with up to three fractional digits")
        slots = {}
        for field in STAGES:
            name = row.pop(field)
            if not name:
                continue
            if name not in lookup:
                try:
                    used, image = read_still(root, name, budget)
                except (OSError, ValueError, struct.error, zlib.error, RuntimeError) as exc:
                    why = str(exc) if isinstance(exc, ValueError) else "Cannot read or decode image"
                    raise ValueError(f"{label}, column {field}. {why}") from None
                budget -= used
                signature = hashlib.sha256(image["url"].encode("ascii")).digest()
                if signature not in content:
                    content[signature] = len(images)
                    images.append(image)
                lookup[name] = content[signature]
            slots[field] = lookup[name]
        require(slots, label + " needs at least one image")
        require("real" not in slots or all(value != slots["real"] for k, value in slots.items()
                                         if k != "real"), label + " uses a duplicate image for the onboard and render slots")
        row["slots"] = slots
        rows.append(row)
    require(rows, "CSV has no stations")
    return {"rows": rows, "images": images}


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'sha256-@@HASH@@'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>Circuit review · Local comparison</title>
<style>
:root{color-scheme:dark;--bg:#101415;--fg:#e9efee;--muted:#aec2c2;--line:#314144;--key:#bcebc6;--accent:#ffcc8a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
main{width:min(100% - 5vw,1820px);margin:24px auto}header,.row,.controls,.group,footer,.captions{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
header,.row,footer,.captions{justify-content:space-between}.brand{font-size:13px;letter-spacing:.12em;color:var(--muted)}
.brand:before{content:"";display:inline-block;width:21px;height:10px;transform:skew(-26deg);background:linear-gradient(90deg,var(--key) 42%,transparent 42% 55%,var(--key) 55%);margin:0 10px 0 3px}
header{padding-bottom:14px;border-bottom:1px solid var(--line)}h1{font-size:clamp(21px,2vw,34px);line-height:1.35;margin:4px 0;overflow-wrap:anywhere}
#titleWrap{min-width:0;flex:1 1 260px}.row{margin:20px 0 12px}small,#message,footer,.captions{font-size:13px;color:var(--muted)}
#stamp,#counter,.captions{font-family:ui-monospace,monospace;font-variant-numeric:tabular-nums}#stamp{color:var(--key);font-size:13px;overflow-wrap:anywhere}
select,button{background:#192124;color:var(--fg);padding:8px 12px;border:1px solid var(--line);border-radius:7px;font:inherit;cursor:pointer;min-height:41px;max-width:100%}
button:enabled:hover,select:hover{border-color:var(--key)}button[aria-pressed=true]{background:var(--key);color:#13241d;border-color:var(--key)}button:disabled{opacity:.45;cursor:default}
:focus-visible{outline:3px solid var(--accent);outline-offset:3px}#jump{max-width:min(70vw,450px)}#route{max-width:min(65vw,260px)}.controls{justify-content:space-between}.group{gap:6px}
#message{margin:8px 0}#canvas{display:grid;gap:10px;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}
figure{margin:0;background:#0a0e10;border-radius:8px;overflow:hidden;border:1px solid var(--line)}
figcaption,.captions{display:flex;justify-content:space-between;align-items:center;padding:8px 12px;background:#182022;font-size:13px}
figcaption small{font-size:12px}.left{color:var(--key)}.right{color:var(--accent)}
img{width:100%;height:auto;display:block;object-fit:contain}#canvas.single{grid-template-columns:1fr}
#canvas.single figure{width:min(100%,var(--max));margin:auto}#canvas.natural{display:block;background:#080b0b;overflow:auto;max-height:76vh}
#canvas.natural figure{border:0;width:max-content}#canvas.natural img{width:auto;max-width:none}
#swipe{max-width:var(--max);margin:auto;border:1px solid var(--line);border-radius:8px;overflow:hidden}
#stack{position:relative;touch-action:pan-y;cursor:ew-resize;user-select:none}
#stack img+img{position:absolute;inset:0;height:100%;clip-path:inset(0 calc(100% - var(--split)) 0 0)}
#stack:after{position:absolute;content:"";inset:0 auto 0 var(--split);width:2px;background:white;box-shadow:0 0 4px #000;pointer-events:none}
input[type=range]{display:block;width:calc(100% - 32px);margin:8px 16px;height:32px;accent-color:var(--key)}
#note{border-left:2px solid var(--accent);padding:4px 12px;margin:14px 0;overflow-wrap:anywhere;white-space:pre-wrap}
nav{border-top:1px solid var(--line);margin-top:18px;padding:16px 0 8px}#rail{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(36px,100%),1fr));gap:4px}
#rail button{font:12px/1.1 ui-monospace,monospace;min-height:32px;padding:3px 0;border-radius:4px;background:#223135;border:1px solid transparent;color:var(--muted)}
#rail button[aria-current=true]{background:var(--key);color:#142320}#rail button:hover{border-color:var(--accent)}
footer{margin-top:8px}#fail{color:var(--accent);font-weight:600}dialog{max-width:min(92vw,840px);color:var(--fg);background:var(--bg);border:1px solid var(--line)}
[hidden]{display:none!important}@media(max-width:720px){main{margin:12px auto;width:94vw}#canvas{grid-template-columns:1fr}
.group select{min-width:0;max-width:42vw}#jump{max-width:75vw}.row{margin-top:12px}button,select{padding:7px 10px}#rail button{min-height:38px}
footer{gap:4px}.controls{align-items:start}.captions{font-size:12px}.group{gap:5px}#note{font-size:14px}}
</style></head><body>
<main>
<header><div class="brand">Circuit review / Local comparison</div>
<div class="group"><select id="route" aria-label="Filter routes"></select><select id="jump" aria-label="Go to station"></select></div></header>
<noscript>Enable JavaScript to use this offline board.</noscript>
<div class="row"><div id="titleWrap" aria-live="polite"><span id="stamp"></span><h1 id="title">Loading station</h1></div>
<div class="group"><button type="button" id="prev" aria-label="Previous station">←</button><span id="counter"></span><button id="next" aria-label="Next station">→</button></div></div>
<div class="controls"><div class="group">
<select id="left" aria-label="Left image"></select><button id="swap" aria-label="Swap images">⇄</button><select id="right" aria-label="Right image"></select></div>
<div class="group"><button id="pair">Side by side</button><button id="wipe">Wipe</button><button id="first">Left 1:1</button><button id="second">Right 1:1</button></div></div>
<p id="message"></p><p id="fail" role="alert" hidden></p>
<div id="canvas"></div>
<section id="swipe" hidden><div class="captions"><span class="left" id="capL"></span><span class="right" id="capR"></span></div>
<div id="stack"></div><input aria-label="Comparison divider" type="range" id="split" min="0" max="100" value="50"></section>
<div id="note" hidden></div>
<nav aria-label="Lap stations"><div id="rail"></div></nav>
<footer><span>← → Station · Home / End First or last · W Wipe · X Swap · Esc Side by side</span><span>Private review only. This offline file contains embedded images.</span></footer>
</main>
<script type="application/json" id="payload">@@DATA@@</script><script>@@CODE@@</script>
</body></html>
"""

JS = r"""
"use strict";
const $ = id => document.getElementById(id);
const {rows,images} = JSON.parse($("payload").textContent);
const labels={real:"Onboard",clay:"Clay",old:"Earlier render",new:"Revised render"};
const keys=Object.keys(labels);
let visible=rows, ix=0, l="", r="", mode="pair", epoch=0;
const option=(id,title,value) => $(id).add(new Option(title,value));
const available=k => Object.prototype.hasOwnProperty.call(visible[ix].slots,k);
const picture=k => images[visible[ix].slots[k]];
function routes(){
  const routes=[...new Set(rows.map(row=>row.route))];
  option("route","All routes","");
  routes.forEach((route,index)=>option("route",route||"Ungrouped",String(index)));
  $("route").hidden=routes.length===1 && !routes[0];
  $("route").onchange=()=>{
    const v=$("route").value;
    visible=v===""?rows:rows.filter(row=>row.route===routes[Number(v)]);
    timeline();
  };
  timeline();
}
function timeline(){
  $("rail").replaceChildren(); $("jump").replaceChildren();
  visible.forEach((row,i)=>{
    const button=document.createElement("button");
    button.textContent=String(i+1).padStart(2,"0");
    button.title=[row.route,row.station,row.time,row.title].filter(Boolean).join(" · ");
    button.setAttribute("aria-label",button.title);
    button.onclick=()=>go(i);
    $("rail").append(button); option("jump",button.title,String(i));
  });
  go(0);
}
function go(i){
  ix=(i+visible.length)%visible.length;
  const row=visible[ix], have=keys.filter(available);
  $("jump").value=String(ix);
  $("stamp").textContent=[row.route,row.station,row.time].filter(Boolean).join("   /   ");
  $("title").textContent=row.title;
  $("note").textContent=row.note; $("note").hidden=!row.note;
  $("counter").textContent=(ix+1)+" / "+visible.length;
  [...$("rail").children].forEach((b,j)=>b.setAttribute("aria-current",String(j===ix)));
  ["left","right"].forEach(id=>{
    $(id).replaceChildren();
    keys.forEach(k=>{
      option(id,labels[k]+(available(k)?"":" · missing"),k);
      $(id).lastElementChild.disabled=!available(k);
    });
  });
  if(!available(l)||!available(r)||l===r){ l=have[0]; r=have.length>1?have[have.length-1]:""; }
  if(mode==="first"||mode==="second")mode="pair";
  render();
}
function caption(k){const a=picture(k);return labels[k]+"  "+a.w+" × "+a.h;}
function photo(k){
  const a=picture(k), img=document.createElement("img"), request=epoch;
  img.width=a.w; img.height=a.h; img.draggable=false;
  img.alt=visible[ix].station+" · "+labels[k];
  img.onload=()=>{
    if(img.naturalWidth!==a.w||img.naturalHeight!==a.h)error();
  };
  function error(){
    if(request!==epoch)return;
    $("fail").hidden=false; $("fail").textContent=labels[k]+" Image cannot be decoded at the recorded size. Export a new still.";
    $("wipe").disabled=true;
    if(mode==="wipe")$("swipe").hidden=true;
  }
  img.onerror=error; img.src=a.url; return img;
}
function figure(k,side){
  const box=document.createElement("figure"), head=document.createElement("figcaption"),
        label=document.createElement("span"), dims=document.createElement("small");
  label.textContent=labels[k]; label.className=side;
  dims.textContent=picture(k).w+" × "+picture(k).h;
  head.append(label,dims); box.append(head,photo(k)); return box;
}
function render(){
  epoch++;
  $("fail").hidden=true;
  $("left").value=l; $("right").value=r;
  ["right","swap","second"].forEach(id=>$(id).disabled=!r);
  const a=picture(l), b=r?picture(r):null;
  const matched=b && a.w*b.h===b.w*a.h;
  $("wipe").disabled=!matched;
  if((mode==="wipe"&&!matched)||(mode==="second"&&!b))mode="pair";
  ["pair","wipe","first","second"].forEach(id=>$(id).setAttribute("aria-pressed",String(id===mode)));
  const missing=keys.filter(k=>!available(k)).map(k=>labels[k]);
  const msg=(!b?"Single image":!matched?"Aspect ratios differ. Wipe disabled.":mode==="wipe"?"Drag the image or slider to inspect edges. Check framing and crop first.":
    mode==="pair"?"Equal widths with original aspect ratios":"Actual pixels. Scroll to inspect details");
  $("message").textContent=[msg,missing.length?"Missing · "+missing.join(", "):""].filter(Boolean).join(" / ");
  $("canvas").replaceChildren(); $("stack").replaceChildren();
  $("swipe").hidden=mode!=="wipe"; $("canvas").hidden=mode==="wipe";
  document.documentElement.style.setProperty("--max",(68*a.w/a.h)+"vh");
  if(mode==="wipe"){
    $("capL").textContent=caption(l); $("capR").textContent=caption(r);
    $("stack").append(photo(r),photo(l)); updateSplit();
  }else if(mode==="pair"){
    $("canvas").className=r?"":"single";
    $("canvas").append(figure(l,"left")); if(r)$("canvas").append(figure(r,"right"));
  }else{
    $("canvas").className="natural";
    $("canvas").append(mode==="first"?figure(l,"left"):figure(r,"right"));
    $("canvas").scrollTo(0,0);
  }
}
function swap(){if(r){[l,r]=[r,l];render();}}
function updateSplit(){$("stack").style.setProperty("--split",$("split").value+"%");}
function drag(e){
  const rect=$("stack").getBoundingClientRect();
  $("split").value=String(Math.round(100*(e.clientX-rect.left)/rect.width));updateSplit();
}
$("stack").onpointerdown=e=>{if(e.button===0){$("stack").setPointerCapture(e.pointerId);drag(e);}};
$("stack").onpointermove=e=>{if($("stack").hasPointerCapture(e.pointerId))drag(e);};
$("split").oninput=updateSplit;
$("left").onchange=()=>{if($("left").value===r)swap();else{l=$("left").value;render();}};
$("right").onchange=()=>{if($("right").value===l)swap();else{r=$("right").value;render();}};
$("prev").onclick=()=>go(ix-1); $("next").onclick=()=>go(ix+1);
$("jump").onchange=()=>go(Number($("jump").value)); $("swap").onclick=swap;
["pair","wipe","first","second"].forEach(id=>$(id).onclick=()=>{mode=id;render();});
document.addEventListener("keydown",e=>{
  if(e.ctrlKey||e.altKey||e.metaKey)return;
  if(e.key==="Escape"){mode="pair";render();return;}
  if(e.target.matches("input,select,textarea"))return;
  if(e.key==="ArrowLeft")go(ix-1);
  else if(e.key==="ArrowRight")go(ix+1);
  else if(e.key==="Home")go(0);
  else if(e.key==="End")go(visible.length-1);
  else if(e.key.toLowerCase()==="x")swap();
  else if(e.key.toLowerCase()==="w"&&!$("wipe").disabled){mode=mode==="wipe"?"pair":"wipe";render();}
  else return;
  e.preventDefault();
});
routes();
"""


# Delimit complete strings and localize the fixed templates before any CSV data is inserted.
ZH_LABELS = {
    '"en"': '"zh-CN"',
    '>Circuit review · Local comparison<': '>赛道审片 · 本地对照<',
    '>Circuit review / Local comparison<': '>赛道审片 / 本地对照<',
    '"Filter routes"': '"路线筛选"',
    '"Go to station"': '"跳转站位"',
    '>Enable JavaScript to use this offline board.<': '>此离线看板需要浏览器启用 JavaScript。<',
    '>Loading station<': '>载入站位<',
    '"Previous station"': '"上一站"',
    '"Next station"': '"下一站"',
    '"Left image"': '"左图"',
    '"Swap images"': '"交换左右图"',
    '"Right image"': '"右图"',
    '>Side by side<': '>并排<',
    '>Wipe<': '>拉帘<',
    '>Left 1:1<': '>左图原寸<',
    '>Right 1:1<': '>右图原寸<',
    '"Comparison divider"': '"左右分界"',
    '"Lap stations"': '"全圈站位"',
    '>← → Station · Home / End First or last · W Wipe · X Swap · Esc Side by side<': '>← → 换站\u3000Home / End 首尾\u3000W 拉帘\u3000X 交换\u3000Esc 返回并排<',
    '>Private review only. This offline file contains embedded images.<': '>离线文件含内嵌图片，仅供私下审片<',
    '"Onboard"': '"实拍"',
    '"Clay"': '"白模"',
    '"Earlier render"': '"旧版渲染"',
    '"Revised render"': '"新版渲染"',
    '"All routes"': '"全部路线"',
    '"Ungrouped"': '"未分组"',
    '" · missing"': '" · 缺图"',
    '" Image cannot be decoded at the recorded size. Export a new still."': '" 无法按记录尺寸解码，请重新导出这张静帧。"',
    '"Single image"': '"单图查看"',
    '"Aspect ratios differ. Wipe disabled."': '"宽高比不同，拉帘已停用"',
    '"Drag the image or slider to inspect edges. Check framing and crop first."': '"拖动画面或滑块检查边缘，先确认机位与裁切一致"',
    '"Equal widths with original aspect ratios"': '"等宽显示，保留各图比例"',
    '"Actual pixels. Scroll to inspect details"': '"按原始像素显示，可滚动查看局部"',
    '"Missing · "': '"缺图 · "',
    '", "': '"、"',
}


def build(source, output, *, zh=False):
    page, js = PAGE, JS
    if zh:
        for en, label in ZH_LABELS.items():
            page, js = page.replace(en, label), js.replace(en, label)
    output = Path(output)
    require(output.suffix.lower() == ".html", "Output filename must end in .html")
    require(not output.is_symlink() and not output.exists(), "Choose a new filename. Existing output will be preserved")
    data = collect(source)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char in "<>&\u2028\u2029":
        payload = payload.replace(char, "\\u%04x" % ord(char))
    pin = base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode("ascii")
    # Insert untrusted content last. Encoding '<' prevents closing the inert JSON block.
    prefix, suffix = page.replace("@@HASH@@", pin).replace("@@CODE@@", js).split("@@DATA@@")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.writelines([prefix, payload, suffix])
    return len(data["rows"]), len(data["images"])


def main():
    p = argparse.ArgumentParser(description="Build a private offline review board from local stills")
    p.add_argument("csv", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--zh", action="store_true", help="Use Simplified Chinese for board controls")
    a = p.parse_args()
    try:
        n, k = build(a.csv, a.out, zh=a.zh)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    print(f"Created an offline board with {n} stations and {k} images. Keep this file private. It includes images and notes.")


if __name__ == "__main__":
    main()
