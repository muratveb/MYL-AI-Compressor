Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"

!ifndef APP_VERSION
  !define APP_VERSION "1.0.0"
!endif
!ifndef APP_BUILD
  !define APP_BUILD 23
!endif
!ifndef APP_DIRECTORY
  !define APP_DIRECTORY "..\dist\MYL AI Compressor"
!endif
!ifndef OUTPUT_FILE
  !define OUTPUT_FILE "..\dist\MYL-AI-Compressor-Setup.exe"
!endif
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\MYL AI Compressor"
Name "MYL AI Compressor"
OutFile "${OUTPUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\MYL AI Compressor"
InstallDirRegKey HKCU "${ARP}" "InstallLocation"
SetCompressor /SOLID lzma
VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "MYL AI Compressor"
VIAddVersionKey "FileDescription" "MYL AI Compressor Setup"
VIAddVersionKey "CompanyName" "Murat Yalçın"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "LegalCopyright" "Murat Yalçın"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\MYL AI Compressor.exe"
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(DesktopChoice)"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION CreateDesktopShortcut
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Turkish"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "Italian"
!insertmacro MUI_LANGUAGE "Portuguese"
!insertmacro MUI_LANGUAGE "PortugueseBR"
!insertmacro MUI_LANGUAGE "Dutch"
!insertmacro MUI_LANGUAGE "Russian"
!insertmacro MUI_LANGUAGE "Ukrainian"
!insertmacro MUI_LANGUAGE "Polish"
!insertmacro MUI_LANGUAGE "Czech"
!insertmacro MUI_LANGUAGE "Romanian"
!insertmacro MUI_LANGUAGE "Hungarian"
!insertmacro MUI_LANGUAGE "Swedish"
!insertmacro MUI_LANGUAGE "Danish"
!insertmacro MUI_LANGUAGE "Finnish"
!insertmacro MUI_LANGUAGE "Greek"
!insertmacro MUI_LANGUAGE "Bulgarian"
!insertmacro MUI_LANGUAGE "Serbian"
!insertmacro MUI_LANGUAGE "Arabic"
!insertmacro MUI_LANGUAGE "Hebrew"
!insertmacro MUI_LANGUAGE "Farsi"
!insertmacro MUI_LANGUAGE "Hindi"
!insertmacro MUI_LANGUAGE "Indonesian"
!insertmacro MUI_LANGUAGE "Vietnamese"
!insertmacro MUI_LANGUAGE "Thai"
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "TradChinese"
!insertmacro MUI_LANGUAGE "Japanese"
!insertmacro MUI_LANGUAGE "Korean"

LangString DesktopChoice ${LANG_ENGLISH} "Create a desktop shortcut"
LangString DesktopChoice ${LANG_TURKISH} "Masaüstüne kısayol oluştur"
LangString DesktopChoice ${LANG_GERMAN} "Desktopverknüpfung erstellen"
LangString DesktopChoice ${LANG_FRENCH} "Créer un raccourci sur le bureau"
LangString DesktopChoice ${LANG_SPANISH} "Crear un acceso directo en el escritorio"
LangString DesktopChoice ${LANG_ITALIAN} "Crea un collegamento sul desktop"
LangString DesktopChoice ${LANG_PORTUGUESE} "Criar atalho no ambiente de trabalho"
LangString DesktopChoice ${LANG_PORTUGUESEBR} "Criar atalho na área de trabalho"
LangString DesktopChoice ${LANG_DUTCH} "Snelkoppeling op het bureaublad maken"
LangString DesktopChoice ${LANG_RUSSIAN} "Создать ярлык на рабочем столе"
LangString DesktopChoice ${LANG_UKRAINIAN} "Створити ярлик на робочому столі"
LangString DesktopChoice ${LANG_POLISH} "Utwórz skrót na pulpicie"
LangString DesktopChoice ${LANG_CZECH} "Vytvořit zástupce na ploše"
LangString DesktopChoice ${LANG_ROMANIAN} "Creează o comandă rapidă pe desktop"
LangString DesktopChoice ${LANG_HUNGARIAN} "Asztali parancsikon létrehozása"
LangString DesktopChoice ${LANG_SWEDISH} "Skapa en genväg på skrivbordet"
LangString DesktopChoice ${LANG_DANISH} "Opret en genvej på skrivebordet"
LangString DesktopChoice ${LANG_FINNISH} "Luo pikakuvake työpöydälle"
LangString DesktopChoice ${LANG_GREEK} "Δημιουργία συντόμευσης στην επιφάνεια εργασίας"
LangString DesktopChoice ${LANG_BULGARIAN} "Създаване на пряк път на работния плот"
LangString DesktopChoice ${LANG_SERBIAN} "Направи пречицу на радној површини"
LangString DesktopChoice ${LANG_ARABIC} "إنشاء اختصار على سطح المكتب"
LangString DesktopChoice ${LANG_HEBREW} "יצירת קיצור דרך בשולחן העבודה"
LangString DesktopChoice ${LANG_FARSI} "ایجاد میانبر روی میز کار"
LangString DesktopChoice ${LANG_HINDI} "डेस्कटॉप शॉर्टकट बनाएँ"
LangString DesktopChoice ${LANG_INDONESIAN} "Buat pintasan di desktop"
LangString DesktopChoice ${LANG_VIETNAMESE} "Tạo lối tắt trên màn hình nền"
LangString DesktopChoice ${LANG_THAI} "สร้างทางลัดบนเดสก์ท็อป"
LangString DesktopChoice ${LANG_SIMPCHINESE} "创建桌面快捷方式"
LangString DesktopChoice ${LANG_TRADCHINESE} "建立桌面捷徑"
LangString DesktopChoice ${LANG_JAPANESE} "デスクトップにショートカットを作成"
LangString DesktopChoice ${LANG_KOREAN} "바탕 화면에 바로가기 만들기"

Function CreateDesktopShortcut
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  ClearErrors
  CreateShortcut "$DESKTOP\MYL AI Compressor.lnk" "$INSTDIR\MYL AI Compressor.exe"
  IfErrors done
  WriteRegDWORD HKCU "${ARP}" "DesktopShortcut" 1
  done:
FunctionEnd

Function .onInit
  SetShellVarContext current
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/UPDATEPID=" $1
  ${IfNot} ${Errors}
    System::Call 'kernel32::OpenProcess(i 0x100000, i 0, i r1) p.r2'
    ${If} $2 != 0
      System::Call 'kernel32::WaitForSingleObject(p r2, i 120000) i.r3'
      System::Call 'kernel32::CloseHandle(p r2)'
      ${If} $3 != 0
        SetErrorLevel 1618
        Quit
      ${EndIf}
    ${EndIf}
  ${EndIf}
  ${IfNot} ${RunningX64}
    SetErrorLevel 1633
    Quit
  ${EndIf}
FunctionEnd

Section "MYL AI Compressor"
  SetOutPath "$INSTDIR"
  File /r "${APP_DIRECTORY}\*"
  FileOpen $2 "$INSTDIR\github-build.txt" w
  FileWrite $2 "${APP_BUILD}"
  FileClose $2
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/TESTINSTALL" $1
  IfErrors register done
  register:
    CreateDirectory "$SMPROGRAMS\MYL AI Compressor"
    CreateShortcut "$SMPROGRAMS\MYL AI Compressor\MYL AI Compressor.lnk" "$INSTDIR\MYL AI Compressor.exe"
    WriteRegStr HKCU "${ARP}" "DisplayName" "MYL AI Compressor"
    WriteRegStr HKCU "${ARP}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${ARP}" "Publisher" "Murat Yalçın"
    WriteRegStr HKCU "${ARP}" "URLInfoAbout" "https://www.muratyalcin.com.tr"
    WriteRegStr HKCU "${ARP}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${ARP}" "DisplayIcon" "$INSTDIR\MYL AI Compressor.exe"
    WriteRegStr HKCU "${ARP}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  done:
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$INSTDIR\MYL AI Compressor.exe"
  Delete "$INSTDIR\github-build.txt"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir /r "$INSTDIR\_internal"
  RMDir "$INSTDIR"
  ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
  StrCmp $0 $INSTDIR 0 done
  ReadRegDWORD $1 HKCU "${ARP}" "DesktopShortcut"
  StrCmp $1 1 0 noDesktopShortcut
  Delete "$DESKTOP\MYL AI Compressor.lnk"
  noDesktopShortcut:
  Delete "$SMPROGRAMS\MYL AI Compressor\MYL AI Compressor.lnk"
  RMDir "$SMPROGRAMS\MYL AI Compressor"
  DeleteRegKey HKCU "${ARP}"
  done:
SectionEnd
