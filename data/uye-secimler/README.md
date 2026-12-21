# Acıpayam.com üye fotoğrafları yayından kaldırma kayıtları

Albüm sayfasının yönetim görünümünü açmak için adresin sonuna **?duzenle=1**
ekleyin. Kareleri seçin veya albümdeki tüm kareleri seçin. Önce
**Seçilenleri yayından kaldır** düğmesine, sonra GitHub'da **Commit changes**
düğmesine basın. Site albümü bir sonraki yayında günceller.
GitHub'a giriş ve ana dala yazma yetkisi gerekir; ziyaretçi sayfaları
herhangi bir yazma anahtarı veya giriş bilgisi taşımaz.

İşlem fotoğrafı galeri ve mevcut yayın dosyalarından çıkarır; kaynaktaki
orijinali ya da geçmişteki kopyaları silmez. Yönetimi kapatmak için
`python3 tools/uye-duzenleme-kapat.py` çalıştırılıp güncellenmiş ayar dosyası
yayımlanır. Kapatma mevcut kaldırmaları korur.
