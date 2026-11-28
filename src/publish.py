import json
import os
import time
import requests

STATE_FILE = "data/state.json"
PENDING_FILE = "output/pending.json"

IG_USER_ID = os.getenv("IG_USER_ID")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN")
GITHUB_REPOSITORY = os.getenv("GITHUB_REPOSITORY")
TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")
AUTO_POST = os.getenv("AUTO_POST", "true").lower() == "true"


def send_telegram(text):
    if not TG_BOT_TOKEN or not TG_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": TG_CHAT_ID, "text": text}, timeout=15)


def publish_to_instagram(image_url, caption):
    base_url = f"https://graph.facebook.com/v21.0/{IG_USER_ID}"

    # 1. Buat media container
    r1 = requests.post(
        f"{base_url}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "access_token": IG_ACCESS_TOKEN,
        },
        timeout=30,
    )
    res1 = r1.json()
    if "id" not in res1:
        raise RuntimeError(f"Gagal buat container IG: {res1}")

    creation_id = res1["id"]
    time.sleep(5)  # Jeda singkat agar Meta selesai memproses gambar

    # 2. Publish container
    r2 = requests.post(
        f"{base_url}/media_publish",
        data={
            "creation_id": creation_id,
            "access_token": IG_ACCESS_TOKEN,
        },
        timeout=30,
    )
    res2 = r2.json()
    if "id" not in res2:
        raise RuntimeError(f"Gagal publish ke IG: {res2}")

    return res2["id"]


def main():
    if not os.path.exists(PENDING_FILE):
        print("Tidak ada file pending untuk dipublish.")
        return

    with open(PENDING_FILE, "r", encoding="utf-8") as f:
        pending = json.load(f)

    image_url = f"https://raw.githubusercontent.com/{GITHUB_REPOSITORY}/main/output/{pending['image_filename']}"

    if not AUTO_POST:
        send_telegram(f"[DRAFT @cikande2026]\n{pending['title']}\n\nGambar: {image_url}")
        print("AUTO_POST=false. Hanya kirim draft ke Telegram.")
        return

    # Tunggu sebentar agar file yang baru di-push terbaca di raw.githubusercontent.com
    time.sleep(10)

    media_id = publish_to_instagram(image_url, pending["caption"])
    print(f"Sukses publish ke IG! Media ID: {media_id}")

    # Update state.json
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        state = json.load(f)

    state.setdefault("posted_hashes", []).append(pending["hash"])
    # Simpan maksimal 500 riwayat terakhir agar file tetap ringan
    state["posted_hashes"] = state["posted_hashes"][-500:]

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    os.remove(PENDING_FILE)
    send_telegram(f"✅ Terposting di @cikande2026!\n\n{pending['title']}\nMedia ID: {media_id}")


if __name__ == "__main__":
    main()
