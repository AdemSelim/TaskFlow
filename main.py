import customtkinter as ctk
import json
import os
import sys
import shutil
import subprocess
import threading
from queue import Queue, Empty
from copy import deepcopy
from pathlib import Path
from tkinter import messagebox, StringVar, BooleanVar, Listbox, Frame, Scrollbar
from datetime import datetime, timedelta
from plyer import notification
from tkcalendar import Calendar

# Görünüm ve sabitler
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
KAYNAK_KLASOR = Path(__file__).resolve().parent
WINDOWS = sys.platform == "win32"
VERI_KLASOR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "TaskFlow" if WINDOWS else KAYNAK_KLASOR
DOSYA_ADI = VERI_KLASOR / "gorevler.json"
ICON_DOSYA = KAYNAK_KLASOR / "taskflow.ico"
TARIH_FORMATI = "%d.%m.%Y %H:%M"
KONTROL_SURESI = 10000
TARIH_YOK = "Tarih ve Saat Seç"
ONCELIKLER = ["Düşük", "Orta", "Yüksek"]
ONCELIK_SIRASI = {"Yüksek": 0, "Orta": 1, "Düşük": 2}
oncelik_renkleri = {"Düşük": "#22C55E", "Orta": "#F59E0B", "Yüksek": "#EF4444"}
ARKA_PLAN = "#0B1220"
KART = "#162235"
KART_ACIK = "#1B2A41"
KENAR = "#22324D"
MAVI = "#2563EB"
MAVI_HOVER = "#1D4ED8"
SOLUK = "#94A3B8"
YAZI = "#F8FAFC"
gorevler = []
son_sure_durumu = ()
tepsi = None
tepsi_hazir = threading.Event()
tepsi_komutlari = Queue()
windows_mutex = None
windows_event = None
kapanis = False


def ortak_buton(master, text, command, width=86, fg=MAVI, hover=MAVI_HOVER):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=32,
        corner_radius=10,
        fg_color=fg,
        hover_color=hover,
        font=("Segoe UI", 12, "bold")
    )


# JSON dosya işlemleri
def gorevleri_kaydet(veriler):
    gecici = DOSYA_ADI.with_suffix(".tmp")
    try:
        DOSYA_ADI.parent.mkdir(parents=True, exist_ok=True)
        with open(gecici, "w", encoding="utf-8") as dosya:
            json.dump(veriler, dosya, ensure_ascii=False, indent=4)
        gecici.replace(DOSYA_ADI)
        return True
    except OSError:
        messagebox.showerror(
            "Hata",
            "Değişiklik kaydedilemedi.",
            parent=app.grab_current() or app
        )
        return False



def gorevleri_yukle():
    try:
        with open(DOSYA_ADI, "r", encoding="utf-8") as dosya:
            veriler = json.load(dosya)
    except FileNotFoundError:
        return []

    if not isinstance(veriler, list):
        raise ValueError("Görev listesi geçersiz.")

    for gorev in veriler:
        if (not isinstance(gorev, dict)
                or not isinstance(gorev.get("ad"), str)
                or type(gorev.get("tamamlandi")) is not bool
                or gorev.get("oncelik") not in ONCELIKLER
                or not isinstance(gorev.get("tarih", ""), str)
                or type(gorev.get("bildirim_gonderildi", False)) is not bool):
            raise ValueError("Görev kaydı geçersiz.")
        tarih_nesnesi(gorev)

    return veriler



def degisikligi_uygula(yeni_liste):
    if gorevleri_kaydet(yeni_liste):
        gorevler[:] = yeni_liste
        gorevleri_goster()
        return True
    gorevleri_goster()
    return False



def tarih_nesnesi(gorev):
    tarih = gorev.get("tarih", "")
    if tarih:
        return datetime.strptime(tarih, TARIH_FORMATI)
    return None



def siralama_anahtari(eleman):
    index, gorev = eleman
    return gorev["tamamlandi"], tarih_nesnesi(gorev) or datetime.max



def oncelik_siralama_anahtari(eleman):
    index, gorev = eleman
    return (
        gorev["tamamlandi"],
        ONCELIK_SIRASI[gorev["oncelik"]],
        tarih_nesnesi(gorev) or datetime.max
    )



def suresi_gecti(gorev, simdi):
    tarih = tarih_nesnesi(gorev)
    return not gorev["tamamlandi"] and tarih is not None and simdi >= tarih


# Fare tekerleği ve kaydırma çubuğu ile saat/dakika seçimi
def kaydirilabilir_sayi_listesi(alan, adet, secili):
    cerceve = Frame(alan, bg="#242424")
    cerceve.pack(side="left", padx=5)
    liste = Listbox(
        cerceve,
        height=5,
        width=5,
        font=("Arial", 12),
        bg="#343638",
        fg="white",
        selectbackground="#1F6AA5",
        selectforeground="white",
        exportselection=False,
        activestyle="none",
        relief="flat",
        highlightthickness=0
    )
    kaydirma = Scrollbar(cerceve, orient="vertical", command=liste.yview)
    liste.configure(yscrollcommand=kaydirma.set)
    liste.pack(side="left", fill="both", expand=True)
    kaydirma.pack(side="right", fill="y")

    for i in range(adet):
        liste.insert("end", f"{i:02d}")
    liste.selection_set(secili)
    liste.activate(secili)
    liste.see(secili)

    def fare_tekerlegi(event):
        if event.num == 4:
            adim = -1
        elif event.num == 5:
            adim = 1
        elif event.delta > 0:
            adim = -max(1, abs(event.delta) // 120)
        elif event.delta < 0:
            adim = max(1, abs(event.delta) // 120)
        else:
            return "break"
        liste.yview_scroll(adim, "units")
        return "break"

    liste.bind("<MouseWheel>", fare_tekerlegi)
    liste.bind("<Button-4>", fare_tekerlegi)
    liste.bind("<Button-5>", fare_tekerlegi)
    return liste


# Takvim ve saat seçimi (ekleme ve düzenlemede ortak kullanılır)
def tarih_secici(ust_pencere, tarih_degeri):
    onceki_grab = ust_pencere.grab_current()
    if tarih_degeri.get() != TARIH_YOK:
        baslangic = datetime.strptime(tarih_degeri.get(), TARIH_FORMATI)
    else:
        baslangic = datetime.now() + timedelta(hours=1)

    pencere = ctk.CTkToplevel(ust_pencere)
    pencere.title("Tarih ve Saat Seç")
    pencere.geometry("370x510")
    pencere.resizable(False, False)
    pencere.transient(ust_pencere)

    ctk.CTkLabel(pencere, text="Tarih ve Saat Seç", font=("Arial", 18, "bold")).pack(pady=(15, 8))
    takvim = Calendar(
        pencere,
        selectmode="day",
        locale="tr_TR",
        year=baslangic.year,
        month=baslangic.month,
        day=baslangic.day,
        background="#1F538D",
        foreground="white",
        headersbackground="#333333",
        headersforeground="white",
        normalbackground="#292929",
        normalforeground="white",
        weekendbackground="#353535",
        weekendforeground="white",
        selectbackground="#2563EB",
        selectforeground="white",
        othermonthbackground="#222222",
        othermonthforeground="#888888",
        othermonthwebackground="#222222",
        othermonthweforeground="#888888",
        bordercolor="#333333",
        showweeknumbers=False
    )
    takvim.pack(fill="both", expand=True, padx=20, pady=5)

    ctk.CTkLabel(pencere, text="Saat ve dakika (24 saat)").pack(pady=(8, 3))
    saat_alani = ctk.CTkFrame(pencere, fg_color="transparent")
    saat_alani.pack()
    saat = kaydirilabilir_sayi_listesi(saat_alani, 24, baslangic.hour)
    ctk.CTkLabel(saat_alani, text=":").pack(side="left")
    dakika = kaydirilabilir_sayi_listesi(saat_alani, 60, baslangic.minute)
    ctk.CTkLabel(
        pencere,
        text="Tekerlekle kaydır, istediğin değere tıkla.",
        text_color="gray",
        font=("Arial", 11)
    ).pack(pady=(4, 0))

    def kapat():
        pencere.destroy()
        if onceki_grab is not None and onceki_grab.winfo_exists():
            onceki_grab.grab_set()

    def secimi_kaydet():
        if not saat.curselection() or not dakika.curselection():
            messagebox.showwarning("Uyarı", "Saat ve dakika seçiniz.", parent=pencere)
            return
        secilen_gun = takvim.selection_get()
        secilen_tarih = datetime(
            secilen_gun.year,
            secilen_gun.month,
            secilen_gun.day,
            int(saat.get(saat.curselection()[0])),
            int(dakika.get(dakika.curselection()[0]))
        )
        tarih_degeri.set(secilen_tarih.strftime(TARIH_FORMATI))
        kapat()

    def tarihi_kaldir():
        tarih_degeri.set(TARIH_YOK)
        kapat()

    butonlar = ctk.CTkFrame(pencere, fg_color="transparent")
    butonlar.pack(pady=15)
    ortak_buton(butonlar, "Kaydet", secimi_kaydet, width=110).pack(side="left", padx=4)
    ortak_buton(
        butonlar,
        "Temizle",
        tarihi_kaldir,
        width=110,
        fg="#475569",
        hover="#334155"
    ).pack(side="left", padx=4)
    pencere.protocol("WM_DELETE_WINDOW", kapat)
    pencere.wait_visibility()
    pencere.grab_set()



def tarih_butonu(alan, ust_pencere, tarih_degeri):
    return ctk.CTkButton(
        alan,
        width=190,
        height=36,
        textvariable=tarih_degeri,
        fg_color="#334155",
        hover_color="#475569",
        corner_radius=10,
        font=("Segoe UI", 12, "bold"),
        command=lambda: tarih_secici(ust_pencere, tarih_degeri)
    )



def secilen_tarihi_al(tarih_degeri):
    if tarih_degeri.get() == TARIH_YOK:
        return ""
    return tarih_degeri.get()


# Bildirim sistemi
def bildirim_gonder(gorev):
    mesaj = f"{gorev['ad']}\nÖncelik: {gorev['oncelik']}\nGörevin zamanı geldi!"
    try:
        notification.notify(
            title="Görev Hatırlatıcı",
            message=mesaj,
            app_name="TaskFlow",
            timeout=10
        )
    except Exception:
        pencereyi_goster()
        messagebox.showinfo("Görev Hatırlatıcı", mesaj, parent=app.grab_current() or app)



def bildirim_bekliyor(gorev, simdi):
    return not gorev.get("bildirim_gonderildi", False) and suresi_gecti(gorev, simdi)



def hatirlaticilari_kontrol_et():
    global son_sure_durumu
    simdi = datetime.now()
    degisiklik_var = False

    for gorev in gorevler:
        if bildirim_bekliyor(gorev, simdi):
            bildirim_gonder(gorev)
            gorev["bildirim_gonderildi"] = True
            degisiklik_var = True

    if degisiklik_var:
        gorevleri_kaydet(gorevler)

    yeni_sure_durumu = tuple(suresi_gecti(g, simdi) for g in gorevler)
    if degisiklik_var or yeni_sure_durumu != son_sure_durumu:
        gorevleri_goster()

    if not kapanis:
        app.after(KONTROL_SURESI, hatirlaticilari_kontrol_et)



def arama_metni(metin):
    return metin.replace("I", "ı").replace("İ", "i").casefold()



def filtrele(veriler, durum, oncelik, arama, siralama):
    sonuc = []
    for i, gorev in enumerate(veriler):
        if durum == "Bekleyenler" and gorev["tamamlandi"]:
            continue
        if durum == "Tamamlananlar" and not gorev["tamamlandi"]:
            continue
        if oncelik != "Tüm Öncelikler" and gorev["oncelik"] != oncelik:
            continue
        if arama_metni(arama.strip()) not in arama_metni(gorev["ad"]):
            continue
        sonuc.append((i, gorev))

    if siralama == "Tarihe Göre":
        sonuc = sorted(sonuc, key=siralama_anahtari)
    elif siralama == "Önceliğe Göre":
        sonuc = sorted(sonuc, key=oncelik_siralama_anahtari)
    return sonuc



def gorev_istatistikleri(veriler, simdi):
    toplam = len(veriler)
    tamamlanan = sum(1 for g in veriler if g["tamamlandi"])
    geciken = sum(1 for g in veriler if suresi_gecti(g, simdi))
    oran = tamamlanan / toplam if toplam else 0
    return toplam, toplam - tamamlanan, tamamlanan, geciken, oran



def sayaclari_guncelle(simdi):
    toplam, bekleyen, tamamlanan, geciken, oran = gorev_istatistikleri(gorevler, simdi)
    for etiket, deger in zip(sayac_etiketleri, [toplam, bekleyen, tamamlanan, geciken]):
        etiket.configure(text=str(deger))
    ilerleme.set(oran)
    oran_etiketi.configure(text=f"%{oran * 100:.1f}".replace(".", ","))


# Listeleme, filtreleme ve sıralama
def gorevleri_goster():
    global son_sure_durumu
    for widget in gorev_alani.winfo_children():
        widget.destroy()

    simdi = datetime.now()
    son_sure_durumu = tuple(suresi_gecti(g, simdi) for g in gorevler)
    sayaclari_guncelle(simdi)

    listelenecek_gorevler = filtrele(
        gorevler,
        durum_filtresi.get(),
        oncelik_filtresi.get(),
        arama_degeri.get(),
        siralama_secimi.get()
    )

    gosterilen_gorev = len(listelenecek_gorevler)

    for i, gorev in listelenecek_gorevler:
        # Grid ile tek satır: renk çubuğunun varsayılan 200 px yüksekliği yok.
        satir = ctk.CTkFrame(gorev_alani, fg_color=KART, corner_radius=10,
                             border_width=1, border_color=KENAR, height=72)
        satir.pack(fill="x", padx=2, pady=3)
        satir.grid_columnconfigure(2, weight=1)
        satir.grid_rowconfigure(0, weight=1)
        renk = oncelik_renkleri[gorev["oncelik"]]
        ctk.CTkFrame(satir, width=3, height=1, fg_color=renk,
                     corner_radius=2).grid(row=0, column=0, sticky="ns", padx=(7, 0), pady=8)
        kutucuk = ctk.CTkCheckBox(satir, text="", width=22, height=22,
                                  checkbox_width=20, checkbox_height=20,
                                  border_width=2, fg_color=MAVI,
                                  command=lambda index=i: gorev_tamamla(index))
        kutucuk.grid(row=0, column=1, padx=(10, 4), pady=8)
        if gorev["tamamlandi"]:
            kutucuk.select()

        bilgi = ctk.CTkFrame(satir, fg_color="transparent", height=1)
        bilgi.grid(row=0, column=2, sticky="ew", padx=(2, 8), pady=7)
        ctk.CTkLabel(bilgi, text=gorev["ad"], anchor="w", justify="left",
                     wraplength=420, height=22, font=("Segoe UI", 14, "bold"),
                     text_color=SOLUK if gorev["tamamlandi"] else YAZI).pack(fill="x", anchor="w")
        tarih = gorev.get("tarih", "")
        tarih_metni = tarih if tarih else "Tarih yok"
        tarih_rengi = SOLUK
        if gorev["tamamlandi"]:
            tarih_metni += "  •  Tamamlandı"
        elif tarih:
            if suresi_gecti(gorev, simdi):
                tarih_metni += "  •  Gecikti"
                tarih_rengi = "#FCA5A5"
            if gorev.get("bildirim_gonderildi", False):
                tarih_metni += "  •  Bildirildi"
            else:
                tarih_metni += "  •  Hatırlatıcı açık"
        ctk.CTkLabel(bilgi, text=tarih_metni, text_color=tarih_rengi,
                     height=18, font=("Segoe UI", 11), anchor="w",
                     justify="left", wraplength=420).pack(fill="x", anchor="w")
        rozet_bg = {"Yüksek": "#462630", "Orta": "#42351F", "Düşük": "#17382D"}
        ctk.CTkLabel(satir, text=gorev["oncelik"], text_color=renk,
                     fg_color=rozet_bg[gorev["oncelik"]], corner_radius=12,
                     width=68, height=25, font=("Segoe UI", 11, "bold")
                     ).grid(row=0, column=3, padx=5, pady=6)
        ctk.CTkButton(satir, text="Düzenle", width=76, height=30,
                      corner_radius=8, fg_color="#23354F", hover_color="#314968",
                      border_width=1, border_color="#3A5071", text_color="#E0EAFB",
                      font=("Segoe UI", 11, "bold"),
                      command=lambda index=i: gorev_duzenle(index)).grid(row=0, column=4, padx=4, pady=6)
        ctk.CTkButton(satir, text="Sil", width=52, height=30,
                      corner_radius=8, fg_color="#35232D", hover_color="#562B38",
                      border_width=1, border_color="#623340", text_color="#FCA5A5",
                      font=("Segoe UI", 11, "bold"),
                      command=lambda index=i: gorev_sil(index)).grid(row=0, column=5, padx=(4, 10), pady=6)

    if gosterilen_gorev == 0:
        bos = ctk.CTkFrame(gorev_alani, fg_color=KART, corner_radius=14, border_width=1, border_color=KENAR)
        bos.pack(fill="x", padx=4, pady=10)
        ctk.CTkLabel(
            bos,
            text="Filtreye uygun görev bulunamadı.",
            text_color=SOLUK,
            font=("Arial", 13)
        ).pack(pady=24)

    gorev_sayisi.configure(text=f"Gösterilen: {gosterilen_gorev} / {len(gorevler)}")



def filtre_degisti(secim=None):
    gorevleri_goster()
    # Arama veya filtre değişince listenin başına dön.
    canvas = getattr(gorev_alani, "_parent_canvas", None)
    if canvas is not None:
        canvas.yview_moveto(0)


# Görev yönetimi
def gorev_ekle():
    yeni_gorev = gorev_girisi.get().strip()
    if not yeni_gorev:
        messagebox.showwarning("Uyarı", "Görev adı boş bırakılamaz.", parent=app)
        return

    gorev = {
        "ad": yeni_gorev,
        "tamamlandi": False,
        "oncelik": oncelik_secimi.get(),
        "tarih": secilen_tarihi_al(tarih_degeri),
        "bildirim_gonderildi": False
    }
    yeni_liste = gorevler + [gorev]
    if degisikligi_uygula(yeni_liste):
        gorev_girisi.delete(0, "end")
        tarih_degeri.set(TARIH_YOK)
        gorev_girisi.focus_set()



def gorev_sil(index):
    if not messagebox.askyesno(
        "Görevi sil",
        f"'{gorevler[index]['ad']}' silinsin mi?",
        parent=app
    ):
        return
    yeni_liste = gorevler.copy()
    yeni_liste.pop(index)
    degisikligi_uygula(yeni_liste)



def gorev_tamamla(index):
    yeni_liste = deepcopy(gorevler)
    yeni_liste[index]["tamamlandi"] = not yeni_liste[index]["tamamlandi"]
    degisikligi_uygula(yeni_liste)



def gorev_duzenle(index):
    pencere = ctk.CTkToplevel(app)
    pencere.title("Görevi Düzenle")
    pencere.geometry("420x330")
    pencere.transient(app)

    ctk.CTkLabel(pencere, text="Görev Adı").pack(pady=(15, 5))
    yeni_ad = ctk.CTkEntry(pencere, width=300)
    yeni_ad.pack(pady=5)
    yeni_ad.insert(0, gorevler[index]["ad"])

    ctk.CTkLabel(pencere, text="Öncelik").pack(pady=(10, 5))
    yeni_oncelik = modern_menu(pencere, ONCELIKLER, 150)
    yeni_oncelik.pack(pady=5)
    yeni_oncelik.set(gorevler[index]["oncelik"])

    ctk.CTkLabel(pencere, text="Son Tarih ve Saat (isteğe bağlı)").pack(pady=(10, 5))
    yeni_tarih = StringVar(master=pencere, value=gorevler[index].get("tarih", "") or TARIH_YOK)
    tarih_butonu(pencere, pencere, yeni_tarih).pack(pady=5)

    def kaydet():
        if not yeni_ad.get().strip():
            messagebox.showwarning("Uyarı", "Görev adı boş bırakılamaz.", parent=pencere)
            return

        tarih = secilen_tarihi_al(yeni_tarih)
        yeni_liste = deepcopy(gorevler)
        gorev = yeni_liste[index]
        if tarih != gorev.get("tarih", ""):
            gorev["bildirim_gonderildi"] = False
        gorev["ad"] = yeni_ad.get().strip()
        gorev["oncelik"] = yeni_oncelik.get()
        gorev["tarih"] = tarih
        if degisikligi_uygula(yeni_liste):
            pencere.destroy()

    ortak_buton(pencere, "Kaydet", kaydet, width=120).pack(pady=20)
    pencere.wait_visibility()
    pencere.grab_set()


# Windows masaüstü entegrasyonu
# Tk işlemleri yalnızca ana iş parçacığında; tepsi menüsü Queue kullanır.
def verileri_tasi():
    VERI_KLASOR.mkdir(parents=True, exist_ok=True)
    if not DOSYA_ADI.exists():
        eski = KAYNAK_KLASOR / "gorevler.json"
        if eski != DOSYA_ADI and eski.is_file():
            gecici = DOSYA_ADI.with_suffix(".migration.tmp")
            shutil.copy2(eski, gecici)
            gecici.replace(DOSYA_ADI)


def tek_ornek_kontrolu():
    global windows_mutex, windows_event
    if not WINDOWS:
        return True
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    api.CreateEventW.restype = wintypes.HANDLE
    api.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    api.CreateMutexW.restype = wintypes.HANDLE
    api.SetEvent.argtypes = [wintypes.HANDLE]
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    windows_event = api.CreateEventW(None, False, False, "Local\\TaskFlow_Goster_v1")
    if not windows_event:
        raise OSError(ctypes.get_last_error(), "TaskFlow olay nesnesi oluşturulamadı")
    windows_mutex = api.CreateMutexW(None, False, "Local\\TaskFlow_TekOrnek_v1")
    hata = ctypes.get_last_error()
    if not windows_mutex:
        api.CloseHandle(windows_event)
        raise OSError(hata, "TaskFlow kilidi oluşturulamadı")
    if hata == 183:  # ERROR_ALREADY_EXISTS
        api.SetEvent(windows_event)
        api.CloseHandle(windows_event)
        api.CloseHandle(windows_mutex)
        return False
    return True


def pencereyi_goster():
    app.deiconify()
    app.lift()
    app.focus_force()


def pencereyi_gizle():
    if tepsi_hazir.is_set():
        app.withdraw()
    else:
        messagebox.showinfo("TaskFlow", "Sistem tepsisi hazır değil. Pencere küçültülecek; hatırlatıcı çalışmaya devam eder.", parent=app)
        app.iconify()


def tamamen_cik():
    global kapanis
    kapanis = True
    if tepsi is not None:
        try:
            tepsi.stop()
        except Exception:
            pass
    app.destroy()
    # Windows işletim sistemi çıkışta mutex ve event nesnelerini serbest bırakır.


def tepsiyi_baslat():
    global tepsi
    if not WINDOWS:
        return
    try:
        import pystray
        from PIL import Image
        resim = Image.open(ICON_DOSYA).convert("RGBA")
        tepsi = pystray.Icon("TaskFlow", resim, "TaskFlow — Görevler",
            menu=pystray.Menu(
                pystray.MenuItem("Uygulamayı aç", lambda icon, item: tepsi_komutlari.put("ac"), default=True),
                pystray.MenuItem("Yeni görev", lambda icon, item: tepsi_komutlari.put("yeni")),
                pystray.MenuItem("Ayarlar", lambda icon, item: tepsi_komutlari.put("ayar")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Tamamen çık", lambda icon, item: tepsi_komutlari.put("cik"))))
        def hazir(icon):
            icon.visible = True
            tepsi_hazir.set()
        def calistir():
            try:
                tepsi.run(setup=hazir)
            except Exception:
                pass
            finally:
                tepsi_hazir.clear()
                if not kapanis:
                    tepsi_komutlari.put("hata")
        threading.Thread(target=calistir, daemon=True).start()
    except Exception:
        tepsi_komutlari.put("hata")


def tepsi_komutlarini_kontrol_et():
    if kapanis:
        return
    if WINDOWS and windows_event:
        import ctypes
        from ctypes import wintypes
        api = ctypes.WinDLL("kernel32", use_last_error=True)
        api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        api.WaitForSingleObject.restype = wintypes.DWORD
        if api.WaitForSingleObject(windows_event, 0) == 0:
            pencereyi_goster()
    while True:
        try:
            komut = tepsi_komutlari.get_nowait()
        except Empty:
            break
        if komut == "cik":
            tamamen_cik()
            return
        if komut == "hata":
            tepsi_hazir.clear()
            pencereyi_goster()
            messagebox.showwarning("TaskFlow", "Sistem tepsisi başlatılamadı. Pencereyi küçülterek hatırlatıcıyı kullanabilirsin.", parent=app)
        elif komut in ("ac", "yeni", "ayar"):
            pencereyi_goster()
            if app.grab_current() is not None:
                app.grab_current().lift()
            elif komut == "yeni":
                gorev_girisi.focus_set()
            elif komut == "ayar":
                ayarlari_ac()
    if not kapanis:
        app.after(200, tepsi_komutlarini_kontrol_et)


def baslangic_komutu(gizli=False):
    if getattr(sys, "frozen", False):
        parcalar = [sys.executable]
    else:
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        parcalar = [str(pythonw if pythonw.is_file() else Path(sys.executable)), str(Path(__file__).resolve())]
    if gizli:
        parcalar.append("--hidden")
    return subprocess.list2cmdline(parcalar)


def baslangic_ayarini_oku():
    if not WINDOWS:
        return False, False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as anahtar:
            deger, _ = winreg.QueryValueEx(anahtar, "TaskFlow")
        return True, "--hidden" in deger
    except FileNotFoundError:
        return False, False


def baslangic_ayarini_yaz(aktif, gizli):
    if not WINDOWS:
        raise OSError("Otomatik başlangıç yalnızca Windows için tasarlandı.")
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as anahtar:
        if aktif:
            winreg.SetValueEx(anahtar, "TaskFlow", 0, winreg.REG_SZ, baslangic_komutu(gizli))
        else:
            try:
                winreg.DeleteValue(anahtar, "TaskFlow")
            except FileNotFoundError:
                pass


def ayarlari_ac():
    if app.grab_current() is not None:
        return
    try:
        aktif, gizli = baslangic_ayarini_oku()
    except OSError as hata:
        messagebox.showerror("Ayarlar", str(hata), parent=app)
        return
    pencere = ctk.CTkToplevel(app, fg_color=ARKA_PLAN)
    pencere.title("TaskFlow • Ayarlar")
    pencere.geometry("440x300")
    pencere.transient(app)
    ctk.CTkLabel(pencere, text="Başlangıç ve bildirimler", font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=24, pady=(20, 14))
    otomatik = BooleanVar(master=pencere, value=aktif)
    gizli_deger = BooleanVar(master=pencere, value=gizli)
    ctk.CTkCheckBox(pencere, text="Windows açıldığında otomatik başlat", variable=otomatik,
                    state="normal" if WINDOWS else "disabled").pack(anchor="w", padx=24, pady=8)
    ctk.CTkCheckBox(pencere, text="Otomatik başlangıçta pencereyi gizle", variable=gizli_deger,
                    state="normal" if WINDOWS else "disabled").pack(anchor="w", padx=24, pady=8)
    ctk.CTkLabel(pencere, text="X pencereyi gizler. Tamamen çıkmak için\nsistem tepsisi menüsünü veya aşağıdaki düğmeyi kullan.",
                 text_color=SOLUK, justify="left").pack(anchor="w", padx=24, pady=10)
    def kaydet():
        try:
            if WINDOWS:
                baslangic_ayarini_yaz(otomatik.get(), gizli_deger.get())
        except OSError as hata:
            messagebox.showerror("Ayarlar kaydedilemedi", str(hata), parent=pencere)
            return
        pencere.destroy()
    alt = ctk.CTkFrame(pencere, fg_color="transparent")
    alt.pack(fill="x", padx=24, pady=8)
    ortak_buton(alt, "Tamamen çık", tamamen_cik, width=120, fg="#562B38", hover="#703445").pack(side="left")
    ortak_buton(alt, "Kaydet", kaydet, width=100).pack(side="right")
    pencere.wait_visibility()
    pencere.grab_set()


def gizli_baslangic_kontrolu(deneme=0):
    if tepsi_hazir.is_set():
        app.withdraw()
    elif deneme < 25:
        app.after(200, lambda: gizli_baslangic_kontrolu(deneme + 1))
    # Tepsi hazır olmazsa erişilemeyen gizli pencere oluşturma.


def modern_menu(master, values, width, command=None):
    return ctk.CTkOptionMenu(master, values=values, width=width, height=34,
        corner_radius=8, fg_color="#24344C", button_color="#24344C",
        button_hover_color="#354B69", dropdown_fg_color="#1B2A41",
        dropdown_hover_color="#314968", text_color=YAZI,
        font=("Segoe UI", 12), dropdown_font=("Segoe UI", 12), command=command)


# Ana pencere ve arayüz
def uygulamayi_baslat():
    global app, gorevler, gorev_girisi, oncelik_secimi, tarih_degeri
    global durum_filtresi, oncelik_filtresi, siralama_secimi, arama_degeri
    global gorev_sayisi, gorev_alani, sayac_etiketleri, ilerleme, oran_etiketi

    app = ctk.CTk(fg_color=ARKA_PLAN)
    app.title("TaskFlow | Görev ve Hatırlatıcı")
    app.geometry("1080x720")
    app.minsize(880, 600)
    if ICON_DOSYA.is_file():
        try:
            app.iconbitmap(str(ICON_DOSYA))
        except Exception:
            pass
    app.protocol("WM_DELETE_WINDOW", pencereyi_gizle)
    ust = ctk.CTkFrame(app, fg_color="transparent")
    ust.pack(fill="x", padx=24, pady=(12, 4))
    ctk.CTkLabel(ust, text="TaskFlow", font=("Segoe UI", 26, "bold"),
                 height=34, text_color=YAZI).pack(side="left")
    ortak_buton(ust, "Ayarlar", ayarlari_ac, width=84, fg="#24344C", hover="#354B69").pack(side="right")

    kartlar = ctk.CTkFrame(app, fg_color="transparent", height=1)
    kartlar.pack(fill="x", padx=20, pady=5)
    sayac_etiketleri = []
    for baslik, renk in [("Toplam", "#60A5FA"), ("Bekleyen", "#FBBF24"),
                         ("Tamamlanan", "#22C55E"), ("Geciken", "#F87171")]:
        kart = ctk.CTkFrame(kartlar, fg_color=KART, corner_radius=10, border_width=1, border_color=KENAR, height=1)
        kart.pack(side="left", expand=True, fill="both", padx=4)
        ctk.CTkLabel(kart, text=baslik, text_color=SOLUK, height=20,
                     font=("Segoe UI", 11)).pack(anchor="w", padx=13, pady=(6, 0))
        etiket = ctk.CTkLabel(kart, text="0", text_color=renk, height=30, font=("Segoe UI", 24, "bold"))
        etiket.pack(anchor="w", padx=13, pady=(0, 6))
        sayac_etiketleri.append(etiket)

    ilerleme_alani = ctk.CTkFrame(app, fg_color=KART, corner_radius=10, height=1)
    ilerleme_alani.pack(fill="x", padx=24, pady=4)
    ust_satir = ctk.CTkFrame(ilerleme_alani, fg_color="transparent", height=1)
    ust_satir.pack(fill="x", padx=12, pady=(3, 0))
    ctk.CTkLabel(ust_satir, text="Tamamlanma", font=("Segoe UI", 11), height=19, text_color=SOLUK).pack(side="left")
    oran_etiketi = ctk.CTkLabel(ust_satir, text="%0", height=19, text_color="#22C55E", font=("Segoe UI", 11, "bold"))
    oran_etiketi.pack(side="right")
    ilerleme = ctk.CTkProgressBar(ilerleme_alani, progress_color="#22C55E", fg_color="#334155", corner_radius=5, height=7)
    ilerleme.pack(fill="x", padx=12, pady=(3, 8))
    ilerleme.set(0)

    giris_alani = ctk.CTkFrame(app, fg_color=KART, corner_radius=10, height=1)
    giris_alani.pack(fill="x", padx=24, pady=(6, 4))
    gorev_girisi = ctk.CTkEntry(giris_alani, placeholder_text="Yeni görev yaz...", height=34,
        fg_color="#0F1B2C", border_color=KENAR, corner_radius=8, font=("Segoe UI", 12))
    gorev_girisi.pack(side="left", fill="x", expand=True, padx=(10, 5), pady=8)
    gorev_girisi.bind("<Return>", lambda event: gorev_ekle())
    oncelik_secimi = modern_menu(giris_alani, ONCELIKLER, 100)
    oncelik_secimi.pack(side="left", padx=4)
    oncelik_secimi.set("Orta")
    tarih_degeri = StringVar(master=app, value=TARIH_YOK)
    tarih_butonu(giris_alani, app, tarih_degeri).pack(side="left", padx=4)
    ortak_buton(giris_alani, "+ Görev ekle", gorev_ekle, width=110).pack(side="left", padx=(4, 10))

    filtre_alani = ctk.CTkFrame(app, fg_color="transparent", height=1)
    filtre_alani.pack(fill="x", padx=24, pady=6)
    ctk.CTkLabel(filtre_alani, text="Ara", text_color=SOLUK, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(0, 7))
    arama_degeri = StringVar(master=app)
    ctk.CTkEntry(filtre_alani, textvariable=arama_degeri, height=34,
        fg_color="#0F1B2C", border_color=KENAR, corner_radius=8, font=("Segoe UI", 12)
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))
    durum_filtresi = modern_menu(filtre_alani, ["Tüm Görevler", "Bekleyenler", "Tamamlananlar"], 132, filtre_degisti)
    durum_filtresi.pack(side="left", padx=4)
    durum_filtresi.set("Tüm Görevler")
    oncelik_filtresi = modern_menu(filtre_alani, ["Tüm Öncelikler"] + ONCELIKLER, 138, filtre_degisti)
    oncelik_filtresi.pack(side="left", padx=4)
    oncelik_filtresi.set("Tüm Öncelikler")
    siralama_secimi = modern_menu(filtre_alani, ["Eklenme Sırası", "Tarihe Göre", "Önceliğe Göre"], 138, filtre_degisti)
    siralama_secimi.pack(side="left", padx=(4, 0))
    siralama_secimi.set("Tarihe Göre")

    liste_basligi = ctk.CTkFrame(app, fg_color="transparent", height=1)
    liste_basligi.pack(fill="x", padx=24, pady=(4, 0))
    ctk.CTkLabel(liste_basligi, text="Görevler", font=("Segoe UI", 17, "bold"), height=26, text_color=YAZI).pack(side="left")
    gorev_sayisi = ctk.CTkLabel(liste_basligi, text="0 / 0 görev", text_color=SOLUK, height=26, font=("Segoe UI", 11))
    gorev_sayisi.pack(side="right")
    gorev_alani = ctk.CTkScrollableFrame(app, fg_color="transparent", corner_radius=8,
        scrollbar_button_color="#334155", scrollbar_button_hover_color="#526681")
    gorev_alani.pack(fill="both", expand=True, padx=19, pady=(2, 12))
    arama_degeri.trace_add("write", lambda *args: filtre_degisti())

    try:
        verileri_tasi()
        gorevler = gorevleri_yukle()
    except (OSError, ValueError):
        messagebox.showerror(
            "Hata",
            "Görev dosyası okunamadı. Mevcut dosya korunuyor.",
            parent=app
        )
        app.destroy()
    else:
        gorevleri_goster()
        tepsiyi_baslat()
        app.after(200, tepsi_komutlarini_kontrol_et)
        app.after(1000, hatirlaticilari_kontrol_et)
        if "--hidden" in sys.argv:
            app.after(200, gizli_baslangic_kontrolu)
        app.mainloop()


if __name__ == "__main__":
    if tek_ornek_kontrolu():
        uygulamayi_baslat()
