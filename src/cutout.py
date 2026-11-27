"""Logo ve ürün görselleri için arka plan temizleme + boyut eşitleme.

LOGOLAR   prepare_logo():  düz arka planı kaldırır, boşlukları kırpar ve TÜM logoları aynı tuvale,
                           aynı "görsel alan"a oturtur (geniş yazı logosu ile kare amblem eşit ağırlıkta görünür).
ÜRÜNLER   cutout_product(): rembg (yapay zekâ ile nesne/arka plan ayırma; görseli değiştirmez, yalnızca arka planı
                           siler) -> başarısız olursa kenar tabanlı klasik yöntem. Ardından kalıntıları (leke, delik,
                           beyaz kenar) temizler. Şeffaf PNG verilmişse dokunulmaz.

Sonuçlar cache/ altında saklanır; aynı dosya için tekrar hesaplanmaz.
"""
import hashlib
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from util import CACHE, info, load_json, warn

VERSION = "cut-v4"
LOGO_CANVAS = (1120, 388)      # 2x: marka sayfasındaki 560x194 iç alana oranlı
LOGO_AREA_FRAC = 0.32          # her logonun hedef görsel alanı (tuval alanının %32'si)
LOGO_MAX_W, LOGO_MAX_H = 0.92, 0.88
_session = {}


def _cfg():
    try:
        return load_json("config.json").get("cutout", {})
    except Exception:  # noqa: BLE001
        return {}


def _key(path, tag):
    h = hashlib.sha1(Path(path).read_bytes())
    h.update(f"{VERSION}|{tag}".encode())
    return h.hexdigest()[:16]


def _has_real_alpha(im):
    if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
        return False
    a = np.asarray(im.convert("RGBA"))[..., 3]
    return (a < 250).mean() > 0.02


def _flatten_on_white(im):
    rgba = im.convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    bg.alpha_composite(rgba)
    return bg.convert("RGB")


# ----------------------------------------------------------------- kenar tabanlı düz arka plan silme
def _border_ring(a, t=3):
    return np.concatenate([a[:t].reshape(-1, a.shape[-1]), a[-t:].reshape(-1, a.shape[-1]),
                           a[:, :t].reshape(-1, a.shape[-1]), a[:, -t:].reshape(-1, a.shape[-1])])


def flat_bg_alpha(rgb_u8, tol=None):
    """Kenara bağlı, kenar rengine yakın bölgeyi arka plan sayıp alfa üretir. (alpha uint8, uygulanabildi mi)"""
    lab = cv2.cvtColor(rgb_u8, cv2.COLOR_RGB2LAB).astype(np.float32)
    ring = _border_ring(lab)
    bg = np.median(ring, axis=0)
    spread = float(np.median(np.linalg.norm(ring - bg, axis=1)))
    if spread > 22:                                   # kenarlar tek renk değil (fotoğraf/degrade) -> uygulanmaz
        return None, False
    T = tol if tol is not None else float(np.clip(9 + 2.2 * spread, 10, 26))
    d = np.linalg.norm(lab - bg, axis=2)
    cand = (d < T).astype(np.uint8)
    n, cc = cv2.connectedComponents(cand, connectivity=4)
    edge = np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]]))
    bgmask = np.isin(cc, [e for e in edge if e != 0])
    alpha = np.where(bgmask, 0, 255).astype(np.uint8)
    # kenarı yumuşat: sınıra yakın piksellerde mesafeye göre kısmi saydamlık
    band = cv2.dilate(bgmask.astype(np.uint8), np.ones((5, 5), np.uint8)) & (~bgmask).astype(np.uint8)
    soft = np.clip((d - T * 0.55) / (T * 1.1), 0, 1) * 255
    alpha = np.where(band > 0, soft, alpha).astype(np.uint8)
    return alpha, True


# ----------------------------------------------------------------- alfa temizliği
def clean_alpha(alpha, min_island=0.03, fill_holes=0.004, fill_interior=False):
    """Küçük lekeleri siler, küçük delikleri doldurur, kenarı hafifçe yumuşatır.

    fill_interior=True: ürünün İÇİNDE kalan hiçbir bölge silinmez. Kenara (dış arka plana) bağlı olmayan
    bütün boşluklar ve ince çatlaklar dolu kabul edilir; yalnızca ürünün dışındaki arka plan kaldırılır."""
    a = alpha.copy()
    a[a < 14] = 0
    h, w = a.shape
    if fill_interior:
        solid0 = (a > 60).astype(np.uint8)
        k = max(3, int(round(max(h, w) * 0.008)) | 1)
        closed = cv2.morphologyEx(solid0, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        n0, lab0 = cv2.connectedComponents((1 - closed).astype(np.uint8), connectivity=4)
        edge0 = [e for e in np.unique(np.concatenate([lab0[0], lab0[-1], lab0[:, 0], lab0[:, -1]])) if e != 0]
        outside = np.isin(lab0, edge0)
        a = np.where((~outside) & (solid0 == 0), 255, a).astype(np.uint8)
    binm = (a > 60).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(binm, connectivity=8)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = [i + 1 for i, ar in enumerate(areas) if ar >= min_island * areas.max()]
        a = np.where(np.isin(lab, keep), a, 0).astype(np.uint8)
    solid = (a > 60).astype(np.uint8)
    inv = (1 - solid).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    border = set(np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])))
    for i in range(1, n2):
        if i not in border and (fill_interior or st2[i, cv2.CC_STAT_AREA] < fill_holes * h * w):
            a[lab2 == i] = 255
    a = cv2.erode(a, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(a, (0, 0), 0.9)


def defringe(rgb_u8, alpha):
    """Kenardaki eski arka plan renginin (beyaz hale) sızmasını azaltır: kenar piksellere iç renkleri yayar."""
    m = (alpha >= 245).astype(np.float32)
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    sig = max(2.0, max(rgb_u8.shape[:2]) / 600)
    num = cv2.GaussianBlur(rgb_u8.astype(np.float32) * m[..., None], (0, 0), sig)
    den = cv2.GaussianBlur(m, (0, 0), sig)[..., None] + 1e-4
    fill = num / den
    edge = ((alpha > 0) & (alpha < 245))[..., None]
    out = np.where(edge, np.where(den > 0.02, fill, rgb_u8), rgb_u8)
    return np.clip(out, 0, 255).astype(np.uint8)


def _bbox_crop(rgba, pad=0):
    bb = rgba.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    if not bb:
        return rgba
    return rgba.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, rgba.width), min(bb[3] + pad, rgba.height)))


# ----------------------------------------------------------------- ürün
def _rembg_alpha(im_rgb):
    """rembg ile alfa üretir (en uzun kenar 1600'e indirilerek); başarısızsa None."""
    try:
        from rembg import new_session, remove
    except Exception as e:  # noqa: BLE001
        warn(f"rembg yüklenemedi ({e}); klasik yöntem kullanılacak.")
        return None
    model = _cfg().get("model", "isnet-general-use")
    try:
        if model not in _session:
            _session[model] = new_session(model)
        w, h = im_rgb.size
        s = min(1.0, 1600 / max(w, h))
        small = im_rgb.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS) if s < 1 else im_rgb
        out = remove(small, session=_session[model], only_mask=True, post_process_mask=True)
        a = np.asarray(out.convert("L"))
        if s < 1:
            a = np.asarray(Image.fromarray(a).resize((w, h), Image.LANCZOS))
        return a
    except Exception as e:  # noqa: BLE001
        warn(f"rembg çalışmadı ({e}); klasik yöntem kullanılacak.")
        return None


def cutout_product(path):
    """Ürün fotoğrafını şeffaf arka planlı, kırpılmış RGBA olarak döner (önbellekli)."""
    cdir = CACHE / "cutouts"
    cdir.mkdir(parents=True, exist_ok=True)
    engine = _cfg().get("engine", "auto")
    out = cdir / f"{Path(path).stem}-{_key(path, engine)}.png"
    if out.exists():
        return Image.open(out).convert("RGBA")

    im = Image.open(path)
    name = Path(path).name
    if _has_real_alpha(im):
        rgba = im.convert("RGBA")
        alpha = np.asarray(rgba)[..., 3]
        method = "şeffaf PNG (olduğu gibi)"
    else:
        rgb_img = _flatten_on_white(im)
        rgb = np.asarray(rgb_img)
        alpha, method = None, ""
        if engine in ("auto", "rembg"):
            a = _rembg_alpha(rgb_img)
            if a is not None:
                cov = float((a > 128).mean())
                if 0.04 < cov < 0.97:
                    alpha, method = a, "rembg"
                else:
                    warn(f"{name}: rembg sonucu şüpheli (kaplama %{cov * 100:.0f}); klasik yönteme geçildi.")
        if alpha is None and engine != "none":
            a, ok = flat_bg_alpha(rgb)
            if ok:
                alpha, method = a, "klasik (kenar rengi)"
        if alpha is None:
            warn(f"{name}: arka plan otomatik temizlenemedi; görsel olduğu gibi kullanılıyor. "
                 "Şeffaf PNG koymanız önerilir.")
            alpha, method = np.full(rgb.shape[:2], 255, np.uint8), "temizlenmedi"
        alpha = clean_alpha(alpha, fill_interior=_cfg().get("fill_interior", True))
        rgba = Image.fromarray(np.dstack([defringe(rgb, alpha), alpha]), "RGBA")
    rgba = _bbox_crop(rgba)
    rgba.save(out)
    info(f"  arka plan temizlendi: {name} → {method}")
    return rgba


# ----------------------------------------------------------------- logo
def prepare_logo(path, name=""):
    """Logoyu hazırlar: arka plan sil, kırp, aynı tuvale/aynı görsel alana oturt.
    Döner: (işlenmiş PNG yolu, ton)  ton: 'light' (beyaz zemin) | 'navy' (çok açık renkli logolar için koyu zemin)."""
    cdir = CACHE / "logos"
    cdir.mkdir(parents=True, exist_ok=True)
    out = cdir / f"{Path(path).stem}-{_key(path, 'logo')}.png"
    tone_f = out.with_suffix(".tone")
    if out.exists() and tone_f.exists():
        return out, tone_f.read_text().strip()

    im = Image.open(path)
    if _has_real_alpha(im):
        rgba = im.convert("RGBA")
    else:
        rgb = np.asarray(_flatten_on_white(im))
        alpha, ok = flat_bg_alpha(rgb)
        if not ok:
            warn(f"{name or path}: logonun arka planı tek renk değil; olduğu gibi kullanılıyor "
                 "(şeffaf PNG/SVG tercih edilir).")
            alpha = np.full(rgb.shape[:2], 255, np.uint8)
        else:
            alpha = cv2.GaussianBlur(cv2.erode(alpha, np.ones((2, 2), np.uint8)), (0, 0), 0.7)
        rgba = Image.fromarray(np.dstack([defringe(rgb, alpha), alpha]), "RGBA")
    rgba = _bbox_crop(rgba)

    # boyut eşitleme (eşit görsel alan, sınır kutusuyla sınırlı)
    CW, CH = LOGO_CANVAS
    w, h = rgba.size
    s = min(math.sqrt(LOGO_AREA_FRAC * CW * CH / (w * h)), LOGO_MAX_W * CW / w, LOGO_MAX_H * CH / h)
    resized = rgba.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    canvas = Image.new("RGBA", LOGO_CANVAS, (0, 0, 0, 0))
    canvas.alpha_composite(resized, ((CW - resized.width) // 2, (CH - resized.height) // 2))
    canvas.save(out)

    arr = np.asarray(canvas).astype(np.float32)
    a = arr[..., 3] / 255
    lum = (0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]) / 255
    very_light = float(((lum > 0.88) * a).sum() / max(a.sum(), 1))
    tone = "navy" if very_light > 0.6 else "light"
    tone_f.write_text(tone)
    return out, tone
