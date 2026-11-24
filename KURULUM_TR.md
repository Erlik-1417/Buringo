# Claude + Blender + Unity başlangıç rehberi (Türkçe)

## Ne var?
- `design.md`: senin orijinal, ayrıntılı favela şartnamen (değiştirilmedi).
- `CLAUDE.md`: Claude Code'un her oturumda okuması gereken kısa proje kuralları.
- `.claude/skills/favela-stage1/SKILL.md`: `/favela-stage1` ile ilk 15 x 15 m prototipi yaptıran detaylı iş akışı.
- `.claude/skills/unity-import/SKILL.md`: `/unity-import` ile gerçek Unity URP aktarım kontrol listesi.
- `docs/PROJECT_STATUS.md`: geçmişi hatırlamak ve eksik işleri saklamak için dürüst durum dosyası.
- `tools/validate_blend.py`: Blender'da çalıştırılabilen temel yapısal doğrulama (sanat kalitesini test etmez).

## Nasıl kurulur?
1. ZIP içeriğini tamamen aynı klasöre aç. `CLAUDE.md` ile `design.md` **aynı klasörde** olmalı; `.claude` klasörü gizli olabilir, onu da kopyala.
2. **Claude Code** terminal, VS Code veya Claude Desktop'ın Code oturumu ile **bu klasörü proje kökü olarak** aç. Sadece normal Claude web sohbetine dosyayı göndermek otomatik proje hafızası kurmaz. Claude'un yerel bilgisayara erişmesi, kullandığın ürüne/izinlere bağlıdır.
3. Claude Code'da `/context all` ile `CLAUDE.md` dosyasının yüklenip yüklenmediğini kontrol et. Gerekirse yeni oturum aç.
4. Projeni ilk kez tanıtmak için aşağıdaki mesajı gönder; sonra `/favela-stage1` komutunu kullan. Skill bazı yüzeylerde kullanılamıyorsa Claude'a ilgili `SKILL.md` dosyasını açıkça okut.
5. Blender kurulu ama PATH'te değilse Claude'dan doğru `blender.exe` konumunu bulmasını iste. Önce `blender --version` veya tam yol ile sürümü doğrulasın.
6. İlk aşamada gerçek `.blend` + ekran görüntüsü iste. Görsel kaliteyi onaylamadan 150 x 150 m haritaya geçme.

### İlk mesaj (Claude'a yapıştır)

```text
Bu proje klasöründeki CLAUDE.md, design.md ve docs/PROJECT_STATUS.md dosyalarını incele.
Şu an sadece STAGE 1 üzerinde çalışıyoruz: 15x15 metre yüksek kaliteli Blender prototipi.
Önce bilgisayarımda Blender'ı bul, gerçek sürümünü ve terminalden çalıştırma yetkini doğrula.
Ardından /favela-stage1 iş akışını uygula: önce tek bir çok kaliteli cephe ve
gezilebilir dar sokağı üret, bpy kodunu kaydet, Blender'ı gerçekten çalıştır,
.blend dosyasını oluştur ve gündüz ışığında 3 önizleme renderı al.
Üretimin her aşamasında neyin gerçekten çalıştığını ve neyin çalışmadığını açıkça belirt.
Daha büyük alanı ancak prototipin görsellerini onayladıktan sonra üret.
```

## Test komutları (yalnızca Blender gerçekten kuruluysa)

Blender PATH'teyse, oluşturulmuş Stage1 sahnesini Windows PowerShell üzerinden kontrol et:

```powershell
blender --version
blender --background "output/Favela_Stage1.blend" --python-exit-code 1 --python "tools/validate_blend.py" -- --stage stage1
```

PATH'te yoksa `blender` kelimesi yerine kurulu `blender.exe` dosyasının tam yolunu kullan. Dosya veya program henüz yoksa komut doğal olarak başarısız olur; bu paket Blender sahnesini **oluşturmuyor**, onu Claude'un üretmesi için proje düzeni oluşturuyor.

## Neleri ŞİMDİ yapmıyoruz?
- 150 x 150 metre haritayı, onlarca binayı ve tüm iç mekanları tek seferde üretmek.
- Denenmemiş `.fbx` çıktısını Unity'ye uyumlu diye onaylamak.
- Gerçek test olmadan kalite, draw call ya da FPS garantisi vermek.
- Keyfi eklenti/MCP kurmak veya tüm işlemleri izinsiz otomatikleştirmek.

## Geliştirme önerileri
- Sahne için `bpy` scriptleri ve tekrar edilebilir seed kullan; Blender penceresini tıklayarak yüzlerce tekil işlem yaptırmak yerine bir scripti tekrar çalıştırmak daha güvenilir.
- Her görsel onayda küçük bir milestone kaydet. Mümkünse Git, büyük `.blend`/`.fbx` dosyaları için Git LFS veya ayrı yedekleme kullan.
- Bir işlerlik sorununu iki kez yaşarsan `CLAUDE.md`'yi şişirmek yerine ilgili Skill veya validator dosyasına yeni kontrol ekle.
- `design.md` içindeki dünya büyüklüğü **150x150 metre**, santimetre değil.

## Kaynaklar
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/best-practices
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/desktop
- https://docs.blender.org/manual/en/5.2/advanced/command_line/arguments.html
- https://docs.unity3d.com/kr/6000.0/Manual/urp/shaders-in-universalrp-channel-packed-texture.html
