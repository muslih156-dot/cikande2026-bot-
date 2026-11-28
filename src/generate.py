import hashlib
import json
import os
import textwrap
from datetime import datetime
import feedparser
from PIL import Image, ImageDraw, ImageFont

RSS_URL = "https://news.google.com/rss/search?q=Cikande+when:2d&hl=id&gl=ID&ceid=ID:id"
STATE_FILE = "data/state.json"
PENDING_FILE = "output/pending.json"
OUTPUT_DIR = "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs("data", exist_ok=True)


def load_state():
    if not os.path.exists(STATE_FILE):
        return {"posted_hashes": []}
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_image(title, source, filename):
    W, H = 1080, 1080
    bg_color = (18, 18, 22)
    red_brand = (200, 16, 46)
    white = (255, 255, 255)
    gray = (190, 190, 195)

    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    # Header bar merah
    draw.rectangle([(0, 0), (W, 170)], fill=red_brand)
    font_brand = get_font(54, bold=True)
    font_sub = get_font(28, bold=False)
    draw.text((70, 42), "BERITA CIKANDE", fill=white, font=font_brand)
    draw.text((70, 108), "@cikande2026  •  INFO TERKINI", fill=(255, 225, 225), font=font_sub)

    # Badge kategori
    draw.rounded_rectangle([(70, 230), (360, 290)], radius=12, fill=red_brand)
    draw.text((95, 245), "KABAR CIKANDE", fill=white, font=get_font(28, bold=True))

    # Judul berita (auto wrap)
    font_title = get_font(58, bold=True)
    wrapped = textwrap.wrap(title, width=26)[:6]
    y = 340
    for line in wrapped:
        draw.text((70, y), line, fill=white, font=font_title)
        y += 78

    # Garis pemisah & footer sumber
    draw.line([(70, 910), (W - 70, 910)], fill=(70, 70, 80), width=3)
    tanggal = datetime.now().strftime("%d %b %Y")
    draw.text((70, 940), f"Sumber: {source}  |  {tanggal}", fill=gray, font=get_font(28))
    draw.text((70, 985), "Follow @cikande2026 untuk update info seputar Cikande", fill=red_brand, font=get_font(26, bold=True))

    filepath = os.path.join(OUTPUT_DIR, filename)
    img.save(filepath, "JPEG", quality=92)
    return filepath


def main():
    state = load_state()
    posted = set(state.get("posted_hashes", []))

    feed = feedparser.parse(RSS_URL)
    if not feed.entries:
        print("Tidak ada berita baru di RSS.")
        return

    selected = None
    for entry in feed.entries:
        raw_title = entry.title.strip()
        # Google News format biasanya "Judul Berita - Nama Media"
        if " - " in raw_title:
            title, source = raw_title.rsplit(" - ", 1)
        else:
            title, source = raw_title, "Media Lokal"

        item_hash = hashlib.md5(title.lower().encode("utf-8")).hexdigest()[:12]
        if item_hash not in posted:
            selected = {
                "hash": item_hash,
                "title": title,
                "source": source,
                "link": entry.link,
            }
            break

    if not selected:
        print("Semua berita terbaru sudah pernah diposting.")
        if os.path.exists(PENDING_FILE):
            os.remove(PENDING_FILE)
        return

    img_filename = f"post_{selected['hash']}.jpg"
    render_image(selected["title"], selected["source"], img_filename)

    caption = (
        f"🔴 {selected['title']}\n\n"
        f"Sumber: {selected['source']}\n"
        f"Bagaimana menurut warga Cikande? Tulis di kolom komentar 👇\n\n"
        f"#cikande #infocikande #beritacikande #serang #banten #kabupatenserang #cikande2026"
    )

    pending_data = {
        "hash": selected["hash"],
        "image_filename": img_filename,
        "caption": caption,
        "title": selected["title"],
    }

    with open(PENDING_FILE, "w", encoding="utf-8") as f:
        json.dump(pending_data, f, ensure_ascii=False, indent=2)

    print(f"Berhasil generate konten: {img_filename}")


if __name__ == "__main__":
    main()
