Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"

!ifndef APP_VERSION
  !define APP_VERSION "0.3.0"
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

Function .onInit
  SetShellVarContext current
  ${IfNot} ${RunningX64}
    SetErrorLevel 1633
    Quit
  ${EndIf}
FunctionEnd

Section "MYL AI Compressor"
  SetOutPath "$INSTDIR"
  File /r "${APP_DIRECTORY}\*"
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
  Delete "$INSTDIR\Uninstall.exe"
  RMDir /r "$INSTDIR\_internal"
  RMDir "$INSTDIR"
  ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
  StrCmp $0 $INSTDIR 0 done
  Delete "$SMPROGRAMS\MYL AI Compressor\MYL AI Compressor.lnk"
  RMDir "$SMPROGRAMS\MYL AI Compressor"
  DeleteRegKey HKCU "${ARP}"
  done:
SectionEnd
