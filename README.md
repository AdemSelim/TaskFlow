# TaskFlow — Python ile Görev ve Hatırlatıcı Uygulaması

Bilgisayar Programlama dönem sunum ödevi için hazırlanan, internet bağlantısı gerektirmeyen Windows masaüstü uygulaması. Temel görev yönetimi Python listeleri, sözlükleri, fonksiyonlar, koşullar ve dosya işlemleriyle gerçekleştirilir.

## Özellikler

- Görev ekleme, düzenleme, onaylı silme, tamamlandı işaretleme.
- Öncelik seçimi, takvim ve kaydırılabilir saat/dakika seçimi.
- Arama, durum ve öncelik filtreleri; eklenme sırası, tarih ve öncelik sıralaması.
- Dört görev sayacı ve tamamlanma çubuğu; kompakt iki satırlı görev kartları.
- JSON kayıtları, güvenli geçici dosya yazımı ve mevcut kayıtların taşınması.
- Zamanı gelen görevler için 10 saniye aralıkla kontrol ve masaüstü bildirimi.
- Windows sistem tepsisi: X ile pencere gizlenir, hatırlatıcı çalışmaya devam eder. Menüden yeniden aç, yeni görev, ayarlar veya tamamen çık seçenekleri.
- İsteğe bağlı Windows oturum açılışında otomatik başlatma ve başlangıçta pencereyi gizleme.
- Windows'ta aynı anda ikinci örneği açmak yerine mevcut pencereyi gösterme.
- Özel uygulama simgesi ve PyInstaller ile EXE paketleme/masaüstü kısayolu betiği.

## 1. Eski sürümden geçiş

Eski uygulamayı tamamen kapatın. Eski `gorevler.json` dosyanızı yedekleyin ve bu klasöre (main.py yanına) kopyalayın. İlk açılışta ya da kurulum sırasında Windows'ta `%LOCALAPPDATA%\TaskFlow\gorevler.json` konumuna kopyalanır. Hedef dosya zaten varsa üzerine yazılmaz; eski dosya da silinmez. İki farklı kayıt dosyanız varsa otomatik birleştirme yapılmaz. Önce yedekleyin, hangi dosyanın kullanılacağını kontrol edin.

## 2. Kaynak koddan çalıştırma (Windows)

Python 3.10–3.13 önerilir; Tkinter dahil olmalıdır. Terminali bu klasörde açın:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Uygulamada X, sistem tepsisi hazırsa pencereyi gizler. Gizli simgeler için Windows sağ altındaki yukarı oka bakın. Tepsi simgesine çift tıklama veya sağ tık → Uygulamayı aç ile geri dönülür. Ayarlar veya tepsi menüsünden **Tamamen çık** seçilince hatırlatıcı da durur. Tepsi başlatılamazsa pencere gizlenmek yerine küçültülür. Uygulama kapalıyken veya bilgisayar kapalıyken bildirim gelmez; açılışta önceki bildirilmemiş gecikmeler kontrol edilir. Windows bildirim izinleri ve uyku modu davranışını etkiler.

## 3. EXE ve masaüstü kısayolu

1. Zip dosyasını çıkartın, eski uygulamayı tamamen kapatın.
2. Eski görev dosyanızı bu klasöre kopyalayın (varsa).
3. `Windows_Kur.bat` dosyasına çift tıklayın. Python ortamı ve kütüphaneleri kurar, otomatik testleri çalıştırır, EXE paketini oluşturur ve Windows masaüstüne TaskFlow kısayolu ekler. İlk kurulum internet gerektirir. PowerShell betiği yalnızca bu süreçte `-ExecutionPolicy Bypass` ile çağrılır; sistem genelindeki ilke değiştirilmez. İsterseniz önce iki betiği inceleyin.
4. Masaüstündeki TaskFlow simgesinden açın. EXE son kullanıcı için Python/VS Code kurulumu gerektirmez.

PyInstaller Windows üzerinde çalıştırılır; bu teslim paketinde hazır EXE bulunmaz. `--onedir` kullanıldığı için EXE'nin yanındaki destek klasörü de gereklidir. Kurulum, tam paketi `%LOCALAPPDATA%\TaskFlow\app` altına kopyalar. EXE'yi tek başına başka yere taşımayın. Güncellemeden önce uygulamayı tamamen kapatın. Windows güvenlik uyarısı çıkarsa kaynağı inceleyin; uygulama imzalı değildir.

Otomatik başlatma varsayılan olarak kapalıdır. Ayarlar menüsünde etkinleştirirseniz yalnızca mevcut kullanıcının HKCU Run kaydına TaskFlow eklenir. İsterseniz aynı yerden kapatabilirsiniz. Oturum açılışında gizli başlama ayrı bir seçimdir. EXE kurulumundan sonra önceki etkin ayar varsa yeni EXE yoluna yönlendirilir.

## 4. Test

```powershell
python -m unittest -v
```

14 otomatik mantık testi başarıyla çalıştırıldı; hazırlama ortamında eksik GUI modülleri ve bazı Windows davranışları taklit edildi. Gerçek Windows arayüzü, PyInstaller çıktısı, sistem tepsisi ve başlangıç ayarları henüz doğrulanmadı. `SON_TESTLER.md` listesini kullanın. Sonuçlar `TEST_SONUCU.txt` dosyasında.

## 5. GitHub

Yeni bir `TaskFlow` deposu oluşturun, ardından bu klasördeki kaynak dosyaları yükleyin. Kişisel `gorevler.json`, `.venv`, build/dist ve geçici dosyaları paylaşmayın. `.gitignore` Git üzerinden bunları hariç tutar; web arayüzüyle manuel yüklemede kendiniz seçmeyin. Depo görünürlüğünü kendiniz belirleyin. Mevcut Hava_Durumu deposunu değiştirmeyin.

## 6. Kod yapısı ve kaynaklar

`gorevleri_kaydet` ve `gorevleri_yukle` dosya işlemleri; `filtrele` ve sıralama anahtarları liste yönetimi; `gorev_istatistikleri` sayaçlar; `hatirlaticilari_kontrol_et` tarih karşılaştırması ve `after()`; `tepsiyi_baslat` ve `tepsi_komutlarini_kontrol_et` Windows entegrasyonu. Sistem tepsisi ayrı iş parçacığında çalışır, Tk işlemleri ana iş parçacığında kuyruk üzerinden yürütülür.

- Python Software Foundation, Data Structures ve Control Flow Tools: https://docs.python.org/3/tutorial/datastructures.html ve https://docs.python.org/3/tutorial/controlflow.html
- Python, JSON: https://docs.python.org/3/library/json.html
- Python, datetime: https://docs.python.org/3/library/datetime.html
- Python, Sorting HOW TO: https://docs.python.org/3/howto/sorting.html
- Python, tkinter: https://docs.python.org/3/library/tkinter.html
- Python, threading ve queue: https://docs.python.org/3/library/threading.html ve https://docs.python.org/3/library/queue.html
- CustomTkinter: https://customtkinter.tomschimansky.com/documentation/
- tkcalendar: https://tkcalendar.readthedocs.io/en/stable/
- Plyer: https://plyer.readthedocs.io/en/latest/api.html
- pystray: https://pystray.readthedocs.io/en/latest/usage.html
- PyInstaller: https://pyinstaller.org/en/stable/operating-mode.html
- CustomTkinter paketleme: https://customtkinter.tomschimansky.com/documentation/packaging/

## 7. Yapay zekâ kullanımı

OpenAI ChatGPT, proje planı, kod taslakları ve düzenlemeler, kod açıklamaları, testler, simgenin programatik hazırlanması ve sunum taslağı için kullanılmıştır. Öğrenci önceki sürümleri kendi bilgisayarında çalıştırarak geliştirme sürecini kontrol etmiştir. Son sürümün yerel testlerini öğrenci tamamlamalı, sonuçları sunumda gerçek duruma göre aktarmalıdır.
