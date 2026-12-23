# Mağaza gönderimi

## Mac App Store

Mevcut paket kimliği `tr.com.muratyalcin.myl-ai-compressor` ve macOS tabanı 15.0. Apple Developer hesabında aynı kimliğe bağlı macOS uygulama kaydı ve Mac App Store dağıtım profili gerekir. Apple Distribution ve Mac Installer Distribution kimliklerinin özel anahtarları derlemeyi yapan Mac’in Keychain’inde bulunmalıdır. Bu anahtarları veya profil dosyalarını GitHub kaynak ağacına eklemeyin.

```sh
python package_app.py \
  --mac-distribution 'Apple Distribution: TEAM NAME (TEAMID)' \
  --mac-installer-identity '3rd Party Mac Developer Installer: TEAM NAME (TEAMID)' \
  --mac-profile /path/to/mac-store.provisionprofile \
  --mac-build-number 1
```

Komut eşleşen App Sandbox yetkilerini ve profilini içeren ve `productbuild` ile imzalanan `dist/MYL-AI-Compressor-Mac-App-Store.pkg` dosyasını oluşturur. Bu paket Transporter ile etkin Apple hesabından App Store Connect'e yüklenebilir. Gerçek macOS ekran görüntüleri, yaş derecelendirmesi, dağıtım bölgeleri, uygulama erişim notları ve üçüncü taraf lisansları gönderim öncesinde gözden geçirilmelidir.

GitHub’dan doğrudan dağıtılan ZIP paketi ayrı bir kanaldır. Apple’ın güvenilir doğrudan dağıtımı için Developer ID imzası ve noter onayı gerekir. [Apple dağıtım kılavuzu](https://developer.apple.com/macos/distribution/)

## Microsoft Store

Partner Center üzerinden uygulama adını ayırın. Ürün kimliği sayfasındaki `Package/Identity/Name`, `Package/Identity/Publisher` ve `Publisher display name` değerlerini kullanın. İlk iki değer MSIX manifestiyle bire bir eşleşmelidir.

```powershell
# Kaynak derleme komutu
python package_app.py
# Ürün kimliğine göre Store paketi
python tools/build_msix.py --source 'dist/MYL AI Compressor' --output 'dist/MYL-AI-Compressor.msix' --makeappx 'C:\path\to\makeappx.exe' --identity 'PARTNER-CENTER-NAME' --publisher 'CN=PARTNER-CENTER-PUBLISHER' --publisher-display-name 'PUBLISHER DISPLAY NAME'
```

Windows uygulaması Qt masaüstü işlemi olarak çalışır. Partner Center'da `runFullTrust` özelliğini belgeleyin ve paketi Microsoft’un sertifikasyonuna gönderin. Store, kabul edilen MSIX’i imzalar. [Microsoft Store MSIX hazırlık listesi](https://learn.microsoft.com/windows/apps/publish/store-readiness-checklist)

Mağaza listeleri için [gizlilik politikası](https://muratveb.github.io/MYL-AI-Compressor/privacy.html) ve [destek sitesi](https://www.muratyalcin.com.tr) kullanılır.
