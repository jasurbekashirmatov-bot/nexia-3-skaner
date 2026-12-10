"""ELM327 (Wi-Fi) bilan to'g'ridan-to'g'ri TCP orqali gaplashadi. Faqat o'qiydi, o'chirmaydi."""
import re
import socket
import time

from tarjima import TARJIMA

CAN_PROTOKOLLAR = "6789ABC"


class Xato(Exception):
    pass


def kod_matni(kod):
    izoh = TARJIMA.get(kod, "Izoh yo'q, kodni internetdan qidiring")
    return f"  {kod}  -  {izoh}"


def _oqi(s, kutish):
    buf = b""
    tugash = time.time() + kutish
    s.settimeout(0.5)
    while time.time() < tugash:
        try:
            d = s.recv(1024)
        except socket.timeout:
            continue
        except OSError:
            break
        if not d:
            break
        buf += d
        if buf.rstrip().endswith(b">"):
            break
    return buf.decode("ascii", "ignore")


def _yubor(s, buyruq, kutish=3):
    s.sendall(buyruq.encode("ascii") + b"\r")
    return _oqi(s, kutish)


def _kod(b1, b2):
    harf = "PCBU"[b1 >> 6]
    return f"{harf}{(b1 >> 4) & 3}{b1 & 15:X}{b2:02X}"


def dtc_oqi(matn, javob_bayti, can):
    """Javob matnidan xato kodlari ro'yxatini chiqaradi (takrorlarsiz)."""
    kadrlar = []
    for qator in matn.replace("\r", "\n").split("\n"):
        q = qator.strip().upper().rstrip(">").strip()
        if not q or q.startswith("SEARCHING"):
            continue
        ko_p = re.match(r"^\d+:\s*(.*)$", q)
        if ko_p:  # CAN ko'p kadrli javobning davomi
            qism = ko_p.group(1).split()
            if ko_p.group(0).startswith("0:") or not kadrlar:
                kadrlar.append([])
            kadrlar[-1] += [int(x, 16) for x in qism if re.fullmatch(r"[0-9A-F]{2}", x)]
            continue
        tokenlar = q.split()
        if len(tokenlar) == 1 and re.fullmatch(r"[0-9A-F]{3}", tokenlar[0]):
            continue  # ko'p kadrli javob uzunligi
        if all(re.fullmatch(r"[0-9A-F]{2}", t) for t in tokenlar):
            kadrlar.append([int(t, 16) for t in tokenlar])
    kodlar = []
    for k in kadrlar:
        if not k or k[0] != javob_bayti:
            continue
        k = k[1:]
        if can and k:
            k = k[1:]  # xatolar soni baytini tashlaymiz
        for i in range(0, len(k) - 1, 2):
            if k[i] == 0 and k[i + 1] == 0:
                continue
            kod = _kod(k[i], k[i + 1])
            if kod not in kodlar:
                kodlar.append(kod)
    return kodlar


def skaner_qil(host="192.168.0.10", port=35000):
    try:
        s = socket.create_connection((host, int(port)), timeout=6)
    except (OSError, ValueError):
        return ("Adapterga ulanib bo'lmadi.\n"
                "1) Telefon Wi-Fi'sida adapterning tarmog'iga (WiFi_OBDII, V-LINK...) ulaning.\n"
                "2) Mobil internetni vaqtincha o'chiring.\n"
                "3) IP va portni tekshiring (odatda 192.168.0.10 va 35000).")
    try:
        _yubor(s, "ATZ", 4)
        for b in ("ATE0", "ATL0", "ATH0", "ATS1", "ATSP0"):
            _yubor(s, b)
        javob = _yubor(s, "0100", 15).upper()
        if "UNABLE" in javob or "ERROR" in javob:
            return ("Mashinaga ulanib bo'lmadi.\n"
                    "Adapter razyomga to'liq kirganini va kalit yoqilganini tekshiring.")
        dpn = _yubor(s, "ATDPN").replace(">", "").strip().upper()
        can = bool(dpn) and dpn[-1] in CAN_PROTOKOLLAR
        qatorlar = [f"Ulandi: protokol {dpn or '?'}"]
        for nom, buyruq, bayt in (
            ("Saqlangan xatolar", "03", 0x43),
            ("Kutilayotgan (hali tasdiqlanmagan) xatolar", "07", 0x47),
        ):
            matn = _yubor(s, buyruq, 8)
            qatorlar.append(f"\n{nom}:")
            if "UNABLE" in matn.upper() or "ERROR" in matn.upper():
                qatorlar.append("  O'qib bo'lmadi")
                continue
            kodlar = dtc_oqi(matn, bayt, can)
            if kodlar:
                qatorlar += [kod_matni(k) for k in kodlar]
            elif "NO DATA" in matn.upper():
                qatorlar.append("  Blok javob bermadi (xato kodi yo'q bo'lishi mumkin)")
            else:
                qatorlar.append("  Xato kodi yo'q")
        return "\n".join(qatorlar)
    except OSError as e:
        return f"Aloqa uzildi: {e}"
    finally:
        s.close()
