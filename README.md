# 🛡️ Tukang Racik Blocklist DNSCrypt-Proxy (Edisi Kentang-Friendly)

Selamat datang di repositori tukang racik daftar blokir (*blocklist*) pribadi untuk **dnscrypt-proxy**! 

Kalau kamu kesal sama iklan yang tiba-tiba nongol nutupin layar, *tracker* yang kepo sama aktivitas browsing, atau situs-situs mencurigakan, kamu berada di tempat yang tepat. Semua aturan di sini diracik khusus mengikuti standar baku *filtering* dari `dnscrypt-proxy`.

---

## 🤔 Apa Ini dan Kenapa Ada?

Sebenarnya, fondasi dan skrip utama di repositori ini adalah hasil "pinjam" (baca: *fork*/adaptasi) dari repositori keren milik [d3cim/block](https://github.com/d3cim/block). 

**Terus, bedanya apa?**
Daftar blokir bawaan dari d3cim itu *hardcore* banget. Saking gedenya, perangkat dengan spesifikasi pas-pasan (*low-end* / spek kentang) bisa ngos-ngosan, RAM penuh, atau router mendadak panas kayak setrikaan pas lagi *loading* daftarnya. 

Jadi, di repo ini:
1. **Skrip Python-nya dimodifikasi** selain skripnya yang indonesia friendly, penggunaan daftar blokir hasil *generate* lebih enteng dan ramah memori
2. **Daftar sumber (*sources*) disortir ulang**—yang terlalu berat dipangkas, disisakan yang paling efektif aja biar perangkat tetap adem ayem tapi internetan tetap bersih.

---

## 🚀 Cara Masak (Generate List Sendiri)

Mau bikin daftar blokir versi kamu sendiri? Gampang banget, pastikan aja Python 3 sudah terpasang di perangkatmu.

1. **Clone repositori ini** dan masuk ke folder `config`:
   ```bash
   git clone https://github.com/KomeaMiehet/TukangRacik-DaftarBlokir.git
   cd TukangRacik-DaftarBlokir
   cd config
   ```

2. **Edit file konfigurasi** (`domains-blocklist.conf`, dll.) sesuai selera dan kekuatan perangkatmu.

3. **Jalankan skrip Python-nya**:

   * **Pengguna Linux / macOS:**
     ```bash
     python3 generate-domains-blocklist.py > blocked-names.txt.tmp && mv -f blocked-names.txt.tmp blocked-names.txt
     ```
   * **Pengguna Windows:**
     ```cmd
     py generate-domains-blocklist.py > blocked-names.txt
     ```

4. **Pasang ke DNSCrypt-Proxy:**
   Arahkan konfigurasi `blocked_names` di file `dnscrypt-proxy.toml` milikmu ke file `blocked-names.txt` yang baru saja jadi, lalu *restart* layanan DNSCrypt-nya. Beres!

---

> [!WARNING]
> **Disclaimer (Baca Dulu Sebelum Pakai!)**
> 
> **Repo ini sejatinya dibuat untuk keperluan *backup* pribadi.** 
> 
> Semua konfigurasi, *shortcut*, dan pilihan *shader* di dalamnya disesuaikan dengan selera dan spesifikasi laptop saya sendiri. Kalau kamu tertarik buat mencobanya, silakan saja! **Namun, jika terjadi *error*, *crash*, atau masalah apa pun di perangkat kamu setelah menggunakan skrip ini, saya tidak bertanggung jawab ya.** *Use at your own risk!* ✌️

## 🙏 Kredit & Apresiasi

* Segala puji bagi Alloh SWT, Tuhan Semesta Alam, atas limpahan rahmat dan kemudahan-Nya sehingga perancangan lingkungan kerja ini bisa selesai dengan baik. Segala bentuk pencapaian, kemudahan, dan kelancaran dalam proses pengembangan konfigurasi ini tidak terlepas dari pertolongan-Nya.
* Terima kasih sebesar-besarnya untuk **[d3cim](https://github.com/d3cim/block)** sebagai pemilik skrip dan konsep awal repositori ini.
* Terima kasih juga untuk para pengelola daftar blokir komunitas (seperti *HaGeZi*, *OISD*, *Developer Dan*, dll.) yang bikin internet jadi tempat yang lebih nyaman.
