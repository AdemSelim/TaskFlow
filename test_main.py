"""İş mantığı testleri: python -m unittest -v (arayüz açılmaz)."""
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch
import main


def gorev(ad, oncelik="Orta", tarih="", tamamlandi=False, bildirim=False):
    return {"ad": ad, "oncelik": oncelik, "tarih": tarih,
            "tamamlandi": tamamlandi, "bildirim_gonderildi": bildirim}


class GorevTestleri(unittest.TestCase):
    def setUp(self):
        self.simdi = datetime(2026, 12, 7, 12)
        self.veriler = [gorev("Kitap oku", "Düşük"),
                       gorev("İSTATİSTİK çalış", "Yüksek", "08.12.2026 10:00"),
                       gorev("Python çalış", "Yüksek", "06.12.2026 10:00"),
                       gorev("Sunum", "Orta", "05.12.2026 10:00", True)]

    def test_oncelik_siralama(self):
        self.assertEqual([i for i, _ in main.filtrele(self.veriler, "Tüm Görevler", "Tüm Öncelikler", "", "Önceliğe Göre")], [2, 1, 0, 3])

    def test_tarih_siralama(self):
        self.assertEqual([i for i, _ in main.filtrele(self.veriler, "Tüm Görevler", "Tüm Öncelikler", "", "Tarihe Göre")], [2, 1, 0, 3])

    def test_eklenme_sirasi(self):
        self.assertEqual([i for i, _ in main.filtrele(self.veriler, "Tüm Görevler", "Tüm Öncelikler", "", "Eklenme Sırası")], [0, 1, 2, 3])

    def test_birlesik_filtre_ve_arama(self):
        self.assertEqual([i for i, _ in main.filtrele(self.veriler, "Bekleyenler", "Yüksek", "istatistik", "Tarihe Göre")], [1])
        self.assertEqual(main.filtrele(self.veriler, "Tamamlananlar", "Yüksek", "", "Tarihe Göre"), [])

    def test_sayaclar(self):
        self.assertEqual(main.gorev_istatistikleri(self.veriler, self.simdi), (4, 3, 1, 1, .25))
        self.assertEqual(main.gorev_istatistikleri([], self.simdi), (0, 0, 0, 0, 0))

    def test_hatirlatici(self):
        self.assertFalse(main.bildirim_bekliyor(self.veriler[0], self.simdi))
        self.assertFalse(main.bildirim_bekliyor(self.veriler[1], self.simdi))
        self.assertTrue(main.bildirim_bekliyor(self.veriler[2], self.simdi))
        self.assertFalse(main.bildirim_bekliyor(self.veriler[3], self.simdi))
        self.veriler[2]["bildirim_gonderildi"] = True
        self.assertFalse(main.bildirim_bekliyor(self.veriler[2], self.simdi))

    def test_json_ve_eski_kayit(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(main, "DOSYA_ADI", Path(tmp) / "gorevler.json"):
                self.assertEqual(main.gorevleri_yukle(), [])
                eski = [{"ad": "Türkçe", "tamamlandi": False, "oncelik": "Orta"}]
                self.assertTrue(main.gorevleri_kaydet(eski))
                self.assertEqual(main.gorevleri_yukle(), eski)
                self.assertTrue(main.gorevleri_kaydet(self.veriler))
                self.assertEqual(main.gorevleri_yukle(), self.veriler)
                self.assertFalse(main.DOSYA_ADI.with_suffix(".tmp").exists())

    def test_bozuk_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(main, "DOSYA_ADI", Path(tmp) / "gorevler.json"):
                main.DOSYA_ADI.write_text("{", encoding="utf-8")
                with self.assertRaises(ValueError):
                    main.gorevleri_yukle()
                self.assertEqual(main.DOSYA_ADI.read_text(), "{")
                main.DOSYA_ADI.write_text(json.dumps([gorev("Hatalı", tarih="31.02.2026 10:00")]), encoding="utf-8")
                with self.assertRaises(ValueError):
                    main.gorevleri_yukle()

    def test_yazma_hatasi_eski_dosya_korunur(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(main, "DOSYA_ADI", Path(tmp) / "gorevler.json"):
                self.assertTrue(main.gorevleri_kaydet(self.veriler))
                with patch.object(Path, "replace", side_effect=OSError), patch.object(main, "app", Mock(), create=True), patch.object(main.messagebox, "showerror"):
                    self.assertFalse(main.gorevleri_kaydet([]))
                self.assertEqual(main.gorevleri_yukle(), self.veriler)

    def test_kayit_hatasi_bellegi_degistirmez(self):
        with patch.object(main, "gorevler", self.veriler.copy()), patch.object(main, "gorevleri_kaydet", return_value=False), patch.object(main, "gorevleri_goster", create=True):
            self.assertFalse(main.degisikligi_uygula([]))
            self.assertEqual(main.gorevler, self.veriler)

    def test_veri_tasima_eskiyi_korur(self):
        with tempfile.TemporaryDirectory() as tmp:
            kaynak = Path(tmp) / "eski"
            kaynak.mkdir()
            hedef = Path(tmp) / "yeni"
            (kaynak / "gorevler.json").write_text(json.dumps(self.veriler), encoding="utf-8")
            with patch.object(main, "KAYNAK_KLASOR", kaynak), patch.object(main, "VERI_KLASOR", hedef), patch.object(main, "DOSYA_ADI", hedef / "gorevler.json"):
                main.verileri_tasi()
                self.assertEqual(main.gorevleri_yukle(), self.veriler)
                self.assertTrue((kaynak / "gorevler.json").exists())
                main.gorevleri_kaydet([])
                main.verileri_tasi()
                self.assertEqual(main.gorevleri_yukle(), [])

    def test_baslangic_komutu(self):
        with patch.object(main.sys, "frozen", True, create=True), patch.object(main.sys, "executable", r"C:\Program Files\TaskFlow\TaskFlow.exe"):
            self.assertEqual(main.baslangic_komutu(), r'"C:\Program Files\TaskFlow\TaskFlow.exe"')
            self.assertTrue(main.baslangic_komutu(True).endswith(" --hidden"))

    def test_gizleme_ve_tepsi_guvenligi(self):
        with patch.object(main, "app", Mock(), create=True), patch.object(main.messagebox, "showinfo"):
            main.tepsi_hazir.set()
            try:
                main.pencereyi_gizle()
                main.app.withdraw.assert_called_once()
                main.tepsi_hazir.clear()
                main.pencereyi_gizle()
                main.app.iconify.assert_called_once()
            finally:
                main.tepsi_hazir.clear()

    def test_tepsi_komut_kuyrugu(self):
        from queue import Queue
        q = Queue()
        q.put("ac")
        q.put("yeni")
        q.put("ayar")
        a = Mock()
        a.grab_current.return_value = None
        with patch.object(main, "app", a, create=True), patch.object(main, "WINDOWS", False), patch.object(main, "tepsi_komutlari", q), patch.object(main, "gorev_girisi", Mock(), create=True), patch.object(main, "pencereyi_goster") as goster, patch.object(main, "ayarlari_ac") as ayar:
            main.tepsi_komutlarini_kontrol_et()
            self.assertEqual(goster.call_count, 3)
            main.gorev_girisi.focus_set.assert_called_once()
            ayar.assert_called_once()
            a.after.assert_called_once()


if __name__ == "__main__":
    unittest.main()
