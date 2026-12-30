#!/usr/bin/env python3

import argparse
import re
import sys


# ============================================================
# Penyesuaian urllib (biar akur sama Python jadul & baru)
# ============================================================

try:
    import urllib2 as urllib

    URLLIB_NEW = False

except (ImportError, ModuleNotFoundError):
    import urllib.request as urllib

    URLLIB_NEW = True


# ============================================================
# Kumpulan Mantra Regex
# ============================================================

# Domain biasa pada umumnya.
#
# Contoh:
#
#   example.com
#   https://example.com
#
DOMAIN = r"[a-z0-9][a-z0-9.-]*[.][a-z]{2,}"


RX_DOMAIN = re.compile(
    r"^(" + DOMAIN + r")$"
)


# Wildcard DNS (sapu jagat subdomain).
#
# Contoh:
#
#   *.example.com
#   *.https://example.com
#
RX_WILDCARD = re.compile(
    r"^(\*\." + DOMAIN + r")$"
)


# Format ala uBlock / AdGuard:
#
#   ||example.com^
#   ||example.com^$popup
#   ||example.com^$third-party
#
RX_UBLOCK = re.compile(
    r"^@*\|\|(" + DOMAIN + r")\^?"
    r"(\$(popup|third-party))?$"
)


# Format file Hosts klasik:
#
#   0.0.0.0 example.com
#   127.0.0.1 example.com
#
RX_HOSTS = re.compile(
    r"^[0-9]{1,3}[.][0-9]{1,3}[.]"
    r"[0-9]{1,3}[.][0-9]{1,3}"
    r"\s+(" + DOMAIN + r")$"
)


# Sumber yang gayanya mirip JSON/CSV:
#
#   "sesuatu","example.com",
#
RX_MDL = re.compile(
    r'^"[^"]+","(' + DOMAIN + r')",'
)


# Sumber bergaya CSV.
RX_B = re.compile(
    r"^(" + DOMAIN + r"),.+,[0-9: /-]+,"
)


# Format dnsmasq:
#
#   address=/https://example.com
#
RX_DNSMASQ = re.compile(
    r"^address=/(" + DOMAIN + r")/."
)


# ============================================================
# Regex Khusus Pola (Pattern)
# ============================================================

# Karakter yang diizinkan masuk ke file pola/wildcard lokal.
#
# Contoh:
#
#   *adcenter*
#   *-ad.*
#   *-ads*
#   *.ads*
#   *clicks.*
#
RX_PATTERN = re.compile(
    r"^[a-z0-9.*?{}\[\]_-]+$"
)


# ============================================================
# Rapikan Penulisan (Normalisasi)
# ============================================================

def normalize_name(name):
    """
    Bikin nama domain atau pola jadi rapi dan huruf kecil semua.

    Contoh:

        Example.COM      -> example.com
        *.Example.COM    -> *.example.com
        example.com.     -> example.com
    """

    name = str.strip(name).lower()

    if not name:
        return ""

    # Hapus titik nyasar di ujung paling belakang (FQDN).
    if name.endswith("."):
        name = name[:-1]

    return name


# ============================================================
# Urusan File Lokal & URL
# ============================================================

def make_url(value):
    """
    Sulap nama file lokal jadi format URL file:.

    Contoh:

        domains-allowlist.txt
            ->
        file:domains-allowlist.txt

    Kalau sudah berbentuk URL asli, biarkan saja apa adanya.
    """

    if not value:
        return value

    if re.match(r"^[a-z0-9]+:", value, re.IGNORECASE):
        return value

    return "file:" + value


def load_from_url(url):
    """
    Ambil data dari file lokal atau tautan HTTP/HTTPS.
    """

    sys.stderr.write(
        "Lagi nyedot data dari [{}]...\n".format(url)
    )

    url = make_url(url)

    req = urllib.Request(
        url=url,
        headers={
            "User-Agent": "dnscrypt-proxy"
        }
    )

    if URLLIB_NEW:
        req_type = req.type
    else:
        req_type = req.get_type()

    trusted = req_type == "file"

    try:

        response = urllib.urlopen(
            req,
            timeout=int(args.timeout)
        )

    except Exception as err:

        raise Exception(
            "Waduh, [{}] gagal dimuat nih: {}\n".format(
                url,
                err
            )
        )

    if not trusted:

        if response.getcode() != 200:

            raise Exception(
                "Yah, [{}] ngasih kode error HTTP {}\n".format(
                    url,
                    response.getcode()
                )
            )

    content = response.read()

    if URLLIB_NEW:

        content = content.decode(
            "utf-8",
            errors="replace"
        )

    return content


# ============================================================
# Bersihkan Komentar di Ujung Baris
# ============================================================

def remove_inline_comment(line):
    """
    Potong komentar iseng yang nempel di sebelah kanan domain.

    Contoh:

        example.com # komentar iseng

    berubah jadi:

        example.com
    """

    return re.sub(
        r"\s+#\s*[a-z0-9-].*$",
        "",
        line,
        flags=re.IGNORECASE
    )


# ============================================================
# Bedah & Ekstrak Domain
# ============================================================

def parse_domains(content):
    """
    Saring HANYA domain normal dan domain wildcard DNS.

    Yang diterima masuk:

        example.com
        *.example.com

        ||example.com^
        0.0.0.0 example.com
        address=/https://example.com

    Yang DITOLAK mentah-mentah di sini:

        *adcenter*
        *-ad.*
        *.ads*
        *click*
    """

    names = set()

    for raw_line in content.splitlines():

        line = str.strip(raw_line)

        if not line:
            continue

        if line.startswith("#"):
            continue

        line = remove_inline_comment(line)

        line = normalize_name(line)

        if not line:
            continue


        # ----------------------------------------------------
        # Domain polos
        # ----------------------------------------------------

        match = RX_DOMAIN.match(line)

        if match:

            names.add(
                match.group(1)
            )

            continue


        # ----------------------------------------------------
        # Wildcard DNS
        #
        # *.example.com
        # ----------------------------------------------------

        match = RX_WILDCARD.match(line)

        if match:

            names.add(
                match.group(1)
            )

            continue


        # ----------------------------------------------------
        # Gaya uBlock / AdGuard
        # ----------------------------------------------------

        match = RX_UBLOCK.match(line)

        if match:

            names.add(
                normalize_name(
                    match.group(1)
                )
            )

            continue


        # ----------------------------------------------------
        # Gaya file Hosts
        # ----------------------------------------------------

        match = RX_HOSTS.match(line)

        if match:

            names.add(
                normalize_name(
                    match.group(1)
                )
            )

            continue


        # ----------------------------------------------------
        # Gaya JSON/CSV
        # ----------------------------------------------------

        match = RX_MDL.match(line)

        if match:

            names.add(
                normalize_name(
                    match.group(1)
                )
            )

            continue


        # ----------------------------------------------------
        # Gaya CSV
        # ----------------------------------------------------

        match = RX_B.match(line)

        if match:

            names.add(
                normalize_name(
                    match.group(1)
                )
            )

            continue


        # ----------------------------------------------------
        # Gaya dnsmasq
        # ----------------------------------------------------

        match = RX_DNSMASQ.match(line)

        if match:

            names.add(
                normalize_name(
                    match.group(1)
                )
            )

            continue


    return names


# ============================================================
# Bedah & Ekstrak Pola (Pattern)
# ============================================================

def parse_patterns(content):
    """
    Kumpulkan HANYA entri berupa pola atau wildcard bebas.

    Contoh:

        *-ad.*
        *-ads*
        *-click*
        *adcenter*
        *doubleclick*
        *.ads*
        *.click*
    """

    patterns = set()

    for raw_line in content.splitlines():

        line = str.strip(raw_line)

        if not line:
            continue

        if line.startswith("#"):
            continue

        line = remove_inline_comment(line)

        line = normalize_name(line)

        if not line:
            continue


        # Cuma ambil yang punya karakter bintang (*) atau tanda tanya (?).
        if "*" not in line and "?" not in line:
            continue


        # Pastikan karakternya sah dan nggak aneh-aneh.
        if RX_PATTERN.fullmatch(line):

            patterns.add(line)


    return patterns

# ============================================================
# Daftar Putih (Allowlist)
# ============================================================

def load_allowlist(filename):
    """
    Muat daftar domain sakti yang kebal blokir (allowlist).
    """

    if not filename:
        return set()

    url = make_url(filename)

    content = load_from_url(url)

    names = parse_domains(content)

    sys.stderr.write(
        "Jumlah domain kebal blokir (allowlist): {}\n".format(
            len(names)
        )
    )

    return names


# ============================================================
# Cek Status Kebal Blokir (Allowlist)
# ============================================================

def is_allowed(domain, allowlist):
    """
    Cek apakah domain ini masuk daftar aman atau ikut dilindungi
    oleh induk domainnya di allowlist.

    Contoh:

        allowlist:
            example.com

        domain:
            https://example.com

        hasilnya:
            True (Aman, lolos sensor!)
    """

    if domain in allowlist:
        return True


    # Cek allowlist versi wildcard.
    if domain.startswith("*."):

        base = domain[2:]

        if base in allowlist:
            return True

        parts = base.split(".")

        while len(parts) > 2:

            parts = parts[1:]

            candidate = "*." + ".".join(parts)

            if candidate in allowlist:
                return True

        return False


    # Cek domain normal.
    parts = domain.split(".")

    while len(parts) > 2:

        parts = parts[1:]

        parent = ".".join(parts)

        if parent in allowlist:
            return True

        wildcard_parent = "*." + parent

        if wildcard_parent in allowlist:
            return True


    return False


# ============================================================
# Buang Domain Normal yang Mubazir
# ============================================================

def remove_redundant_normal_domains(domains):
    """
    Kalau di daftar sudah ada:

        example.com
        https://example.com
        https://example.com

    Cukup simpan induknya saja:

        example.com

    Trik ini pakai pencarian 'set' biar ngebut dan nggak perlu
    ngebandingin satu per satu kayak siput.
    """

    # Urutkan dari domain yang paling pendek dulu.
    sorted_domains = sorted(
        domains,
        key=lambda x: (
            x.count("."),
            len(x),
            x
        )
    )

    final = set()

    removed = 0

    for domain in sorted_domains:

        parts = domain.split(".")

        covered = False

        # Cek apakah induk domainnya sudah ada.
        #
        # Contoh:
        #
        # https://example.com
        #
        # ngecek ke:
        #
        # example.com
        #

        for index in range(
            1,
            len(parts) - 1
        ):

            parent = ".".join(
                parts[index:]
            )

            if parent in final:

                covered = True

                break


        if covered:

            removed += 1

        else:

            final.add(domain)


    return final, removed


# ============================================================
# Buang Wildcard yang Mubazir
# ============================================================

def remove_redundant_wildcards(wildcards):
    """
    Kalau sudah ada:

        *.example.com
        *.https://example.com

    Cukup simpan yang paling luas cakupannya:

        *.example.com
    """

    sorted_wildcards = sorted(
        wildcards,
        key=lambda x: (
            x.count("."),
            len(x),
            x
        )
    )

    final = set()

    removed = 0

    for wildcard in sorted_wildcards:

        base = wildcard[2:]

        parts = base.split(".")

        covered = False

        for index in range(
            1,
            len(parts) - 1
        ):

            parent = "*." + ".".join(
                parts[index:]
            )

            if parent in final:

                covered = True

                break


        if covered:

            removed += 1

        else:

            final.add(wildcard)


    return final, removed


# ============================================================
# Urutkan Domain Biar Rapi
# ============================================================

def domain_sort_key(name):

    if name.startswith("*."):
        base = name[2:]
        wildcard = 1
    else:
        base = name
        wildcard = 0

    parts = base.split(".")

    return (
        tuple(reversed(parts)),
        wildcard,
        base
    )


# ============================================================
# Urutkan Pola Biar Rapi
# ============================================================

def pattern_sort_key(pattern):

    return (
        pattern.count("*"),
        pattern.count("?"),
        pattern
    )

# ============================================================
# Mesin Utama Pembuat Daftar
# ============================================================

def generate():

    # ========================================================
    # FASE 1
    #
    # Baca semua sumber domain dari file konfigurasi.
    # ========================================================

    all_domains = set()

    with open(
        args.config,
        encoding="utf-8"
    ) as fd:

        for raw_line in fd:

            source = str.strip(raw_line)

            if not source:
                continue

            if source.startswith("#"):
                continue


            try:

                content = load_from_url(
                    source
                )

                domains = parse_domains(
                    content
                )

                all_domains.update(
                    domains
                )

                sys.stderr.write(
                    "  -> Dapat {} domain\n".format(
                        len(domains)
                    )
                )

            except Exception as err:

                sys.stderr.write(
                    str(err)
                )

                if not args.ignore_retrieval_failure:

                    sys.exit(1)


    sys.stderr.write(
        "\nTotal domain/wildcard unik terkumpul: {}\n".format(
            len(all_domains)
        )
    )


    # ========================================================
    # FASE 2
    #
    # Pisahkan antara domain biasa dan domain wildcard.
    # ========================================================

    normal_domains = set()
    wildcard_domains = set()

    for name in all_domains:

        if name.startswith("*."):

            wildcard_domains.add(name)

        else:

            normal_domains.add(name)


    # ========================================================
    # FASE 3
    #
    # Terapkan daftar putih (Allowlist).
    # ========================================================

    allowlist = load_allowlist(
        args.allowlist
    )


    if allowlist:

        before = (
            len(normal_domains)
            + len(wildcard_domains)
        )


        normal_domains = {
            domain
            for domain in normal_domains
            if not is_allowed(
                domain,
                allowlist
            )
        }


        wildcard_domains = {
            wildcard
            for wildcard in wildcard_domains
            if not is_allowed(
                wildcard,
                allowlist
            )
        }


        after = (
            len(normal_domains)
            + len(wildcard_domains)
        )


        sys.stderr.write(
            "Dilepas karena masuk allowlist: {}\n".format(
                before - after
            )
        )


    # ========================================================
    # FASE 4
    #
    # Bersih-bersih domain yang mubazir/tumpang tindih.
    #
    # Kecepatannya O(jumlah label), bukan O(n²) yang lemot.
    # ========================================================

    normal_domains, removed_normal = (
        remove_redundant_normal_domains(
            normal_domains
        )
    )


    wildcard_domains, removed_wildcard = (
        remove_redundant_wildcards(
            wildcard_domains
        )
    )


    sys.stderr.write(
        "Domain normal mubazir yang dibuang: {}\n".format(
            removed_normal
        )
    )

    sys.stderr.write(
        "Domain wildcard mubazir yang dibuang: {}\n".format(
            removed_wildcard
        )
    )


    # ========================================================
    # FASE 5
    #
    # Muat file pola (patterns) PALING TERAKHIR.
    #
    # CATATAN PENTING:
    #
    # Pencocokan pola TIDAK dijalankan ke 500 ribu+ domain
    # biar prosesnya nggak makan waktu berjam-jam.
    #
    # Pola langsung dikumpulkan dan ditempel di akhir.
    # ========================================================

    patterns = set()

    if args.pattern_file:

        pattern_source = make_url(
            args.pattern_file
        )

        try:

            content = load_from_url(
                pattern_source
            )

            patterns = parse_patterns(
                content
            )

        except Exception as err:

            sys.stderr.write(
                str(err)
            )

            if not args.ignore_retrieval_failure:

                sys.exit(1)


    sys.stderr.write(
        "Pola unik yang terkumpul: {}\n".format(
            len(patterns)
        )
    )


    # ========================================================
    # FASE 6
    #
    # Cetak hasil akhir!
    #
    # Domain biasa duluan.
    # Domain wildcard menyusul.
    # Pola (patterns) paling buncit.
    # ========================================================

    sorted_normal = sorted(
        normal_domains,
        key=domain_sort_key
    )

    sorted_wildcards = sorted(
        wildcard_domains,
        key=domain_sort_key
    )

    sorted_patterns = sorted(
        patterns,
        key=pattern_sort_key
    )


    # --------------------------------------------------------
    # Domain normal
    # --------------------------------------------------------

    for domain in sorted_normal:

        print(domain)


    # --------------------------------------------------------
    # Wildcard domains
    # --------------------------------------------------------

    for wildcard in sorted_wildcards:

        print(wildcard)


    # --------------------------------------------------------
    # Patterns
    # --------------------------------------------------------

    for pattern in sorted_patterns:

        print(pattern)


    # ========================================================
    # Laporan Statistik Akhir
    # ========================================================

    total_domains = (
        len(normal_domains)
        + len(wildcard_domains)
    )

    total = (
        total_domains
        + len(patterns)
    )


    sys.stderr.write(
        "\n"
    )

    sys.stderr.write(
        "========================================\n"
    )

    sys.stderr.write(
        "Total domain normal akhir    : {}\n".format(
            len(normal_domains)
        )
    )

    sys.stderr.write(
        "Total domain wildcard akhir  : {}\n".format(
            len(wildcard_domains)
        )
    )

    sys.stderr.write(
        "Total pola (patterns) akhir  : {}\n".format(
            len(patterns)
        )
    )

    sys.stderr.write(
        "Total keseluruhan siap saji  : {}\n".format(
            total
        )
    )

    sys.stderr.write(
        "========================================\n"
    )


# ============================================================
# Pengaturan Argumen Baris Perintah (CLI)
# ============================================================

argp = argparse.ArgumentParser(
    description=(
        "Meracik blocklist DNS terpadu. "
        "Domain biasa dan wildcard diproses duluan; "
        "aturan pola ditempel belakangan."
    )
)


argp.add_argument(
    "-c",
    "--config",
    default="domains-blocklist.conf",
    help=(
        "file berisi daftar sumber blocklist domain"
    )
)


argp.add_argument(
    "-a",
    "--allowlist",
    default="domains-allowlist.txt",
    help=(
        "file berisi domain kebal blokir yang dikecualikan"
    )
)


argp.add_argument(
    "-p",
    "--pattern-file",
    default="domains-blocklist-local-additions.txt",
    help=(
        "file berisi aturan wildcard/pola tambahan"
    )
)


argp.add_argument(
    "-i",
    "--ignore-retrieval-failure",
    action="store_true",
    help=(
        "tetap bikin daftar walaupun ada sumber yang gagal diunduh"
    )
)


argp.add_argument(
    "-t",
    "--timeout",
    default=30,
    help="batas waktu tunggu (detik) saat membuka URL"
)


args = argp.parse_args()


# ============================================================
# Gas Jalankan!
# ============================================================

generate()
