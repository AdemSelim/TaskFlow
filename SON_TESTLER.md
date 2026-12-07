# Windows son kontrol listesi

Önce eski görev dosyanızı yedekleyin, eski uygulamayı tamamen kapatın. `python -m unittest -v` ile testleri gerçek bağımlılıklar kurulduktan sonra çalıştırın.

- [ ] Yeni pencere açılıyor, 3–5 kısa görev kartı kaydırmadan görülebiliyor; uzun görev adı okunabiliyor.
- [ ] Arama, iki filtre ve üç sıralama seçeneği birlikte çalışıyor; doğru kayıt düzenleniyor/siliniyor.
- [ ] Silme onayında Hayır ve Evet doğru çalışıyor, sayaç ve ilerleme güncelleniyor.
- [ ] Takvimden tarih seçme, saat/dakika fare tekerleği, tarih kaldırma, yeniden düzenleme.
- [ ] Eski JSON kayıtları korunuyor; yeni kayıt `%LOCALAPPDATA%\TaskFlow\gorevler.json` dosyasında.
- [ ] Bir dakika sonrasına görev ekle, X ile gizle; Windows tepsi simgesi var ve zamanında bildirim geliyor.
- [ ] Tepsi menüsünden yeniden aç, yeni görev, ayarlar çalışıyor; aynı görev bildirimi tekrarlanmıyor.
- [ ] Masaüstü kısayolunu iki kez açınca ikinci pencere yerine mevcut pencere açılıyor.
- [ ] Tepsiden Tamamen çık ile simge ve işlem kapanıyor; yeniden açılınca görevler korunuyor.
- [ ] `Windows_Kur.bat` tamamlanıyor; masaüstü kısayolu EXE'yi terminal/VS Code olmadan açıyor.
- [ ] Ayarlardan otomatik başlangıcı aç, Windows oturumunu yeniden açınca çalıştığını doğrula; gizli başlatma seçeneğini ayrı dene.
- [ ] Otomatik başlangıcı kapat ve yeniden oturum açınca başlamadığını doğrula.

Testte sorun olursa hata metnini veya ekran görüntüsünü kaydet. Henüz gerçek Windows sonuçları doğrulanmamıştır.
