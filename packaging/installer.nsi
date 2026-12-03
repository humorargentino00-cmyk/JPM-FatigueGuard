Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "nsDialogs.nsh"
!include "x64.nsh"
!include "WinVer.nsh"

Name "JPM-FatigueGuard"
OutFile "..\dist\JPM-FatigueGuard-1.1.0-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\JPM-FatigueGuard"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Var GlobalInstall
Var ScopeUser
Var ScopeAll
Var PathScope

!macro InstallStage TEXT
  FileOpen $R8 "$INSTDIR\installer-progress.log" a
  FileWrite $R8 "${TEXT}$\r$\n"
  FileClose $R8
!macroend

!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
Page custom ScopePage ScopeLeave
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\fatigueguard-desktop.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Abrir JPM-FatigueGuard (cámara apagada hasta autorizar)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"

Function ElevateGlobal
  UserInfo::GetAccountType
  Pop $0
  ${If} $0 != "Admin"
    ClearErrors
    ExecShell "runas" "$EXEPATH" '/ALLUSERS'
    ${If} ${Errors}
      MessageBox MB_OK|MB_ICONEXCLAMATION "La instalación global requiere permisos de administrador." /SD IDOK
      Abort
    ${EndIf}
    Quit
  ${EndIf}
  StrCpy $GlobalInstall "1"
  SetShellVarContext all
  StrCpy $INSTDIR "$PROGRAMFILES64\JPM-FatigueGuard"
FunctionEnd

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "Se requiere Windows 10/11 de 64 bits." /SD IDOK
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "Se requiere Windows 10/11." /SD IDOK
    Abort
  ${EndIf}
  SetRegView 64
  StrCpy $GlobalInstall "0"
  SetShellVarContext current
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/ALLUSERS" $1
  ${IfNot} ${Errors}
    Call ElevateGlobal
  ${EndIf}
FunctionEnd

Function ScopePage
  nsDialogs::Create 1018
  Pop $0
  ${NSD_CreateLabel} 0 0 100% 24u "Elegí quién podrá usar JPM-FatigueGuard. La cámara queda desactivada. El comando fatigueguard se agrega al PATH."
  Pop $0
  ${NSD_CreateRadioButton} 0 34u 100% 12u "Solo mi usuario (sin permisos de administrador)"
  Pop $ScopeUser
  ${NSD_CreateRadioButton} 0 56u 100% 12u "Todos los usuarios de esta PC (requiere administrador)"
  Pop $ScopeAll
  ${If} $GlobalInstall == "1"
    ${NSD_Check} $ScopeAll
  ${Else}
    ${NSD_Check} $ScopeUser
  ${EndIf}
  nsDialogs::Show
FunctionEnd

Function ScopeLeave
  ${NSD_GetState} $ScopeAll $0
  ${If} $0 == ${BST_CHECKED}
    ${If} $GlobalInstall != "1"
      Call ElevateGlobal
    ${EndIf}
  ${Else}
    ${If} $GlobalInstall == "1"
      StrCpy $GlobalInstall "0"
      SetShellVarContext current
      StrCpy $INSTDIR "$LOCALAPPDATA\Programs\JPM-FatigueGuard"
    ${EndIf}
  ${EndIf}
FunctionEnd

Section "Aplicación" SecApp
  ${If} ${FileExists} "$INSTDIR\JPM-FatigueGuard.exe"
    ClearErrors
    Delete "$INSTDIR\JPM-FatigueGuard.exe"
    ${If} ${Errors}
      MessageBox MB_OK|MB_ICONEXCLAMATION "Cerrá la interfaz anterior de JPM-FatigueGuard antes de actualizar." /SD IDOK
      Abort
    ${EndIf}
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\fatigueguard.exe"
    ${If} ${FileExists} "$INSTDIR\fatigueguard-desktop.exe"
    nsExec::ExecToStack /TIMEOUT=20000 '"$INSTDIR\fatigueguard.exe" desktop --stop'
    Pop $0
    Pop $1
    ${If} $0 != 0
      MessageBox MB_OK|MB_ICONSTOP "No se pudo cerrar JPM-FatigueGuard. Cerralo desde la bandeja y reintentá." /SD IDOK
      SetErrorLevel 1
      Abort
    ${EndIf}
    ${EndIf}
    nsExec::ExecToStack /TIMEOUT=20000 '"$INSTDIR\fatigueguard.exe" daemon --stop'
    Pop $0
    Pop $1
    ${If} $0 != 0
      MessageBox MB_OK|MB_ICONSTOP "No se pudo detener el motor anterior. Reiniciá Windows y reintentá." /SD IDOK
      SetErrorLevel 1
      Abort
    ${EndIf}
  ${EndIf}
  SetOutPath "$INSTDIR"
  !insertmacro InstallStage "extract_begin"
  File /r "..\dist\JPM-FatigueGuard\*"
  !insertmacro InstallStage "extract_end"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  StrCpy $PathScope "User"
  ${If} $GlobalInstall == "1"
    StrCpy $PathScope "Machine"
  ${EndIf}
  !insertmacro InstallStage "path_helper_begin"
  nsExec::ExecToStack /TIMEOUT=30000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NonInteractive -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\_internal\scripts\manage-path.ps1" -Action Add -Directory "$INSTDIR" -Scope $PathScope -LogPath "$INSTDIR\installer-path.log"'
  Pop $0
  Pop $1
  FileOpen $R8 "$INSTDIR\installer-progress.log" a
  FileWrite $R8 "path_helper_exit=$0$\r$\n$1$\r$\n"
  FileClose $R8
  ${If} $0 != 0
    SetErrorLevel 1
    MessageBox MB_OK|MB_ICONEXCLAMATION "La instalación no pudo actualizar PATH. Revisá installer-path.log e installer-progress.log." /SD IDOK
    Abort
  ${EndIf}
  !insertmacro InstallStage "registration_begin"
  CreateDirectory "$SMPROGRAMS\JPM-FatigueGuard"
  Delete "$SMPROGRAMS\JPM-FatigueGuard\JPM-FatigueGuard.lnk"
  CreateShortcut "$SMPROGRAMS\JPM-FatigueGuard\JPM-FatigueGuard.lnk" "$INSTDIR\fatigueguard-desktop.exe"
  ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JPM-FatigueGuard"
  ${If} $0 != ""
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JPM-FatigueGuard" '$\"$INSTDIR\fatigueguard-desktop.exe$\"'
  ${EndIf}
  Delete "$SMPROGRAMS\JPM-FatigueGuard\Estado.lnk"
  CreateShortcut "$SMPROGRAMS\JPM-FatigueGuard\Desinstalar.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr SHCTX "${REGKEY}" "DisplayName" "JPM-FatigueGuard"
  WriteRegStr SHCTX "${REGKEY}" "DisplayVersion" "1.1.0-rc.2"
  WriteRegStr SHCTX "${REGKEY}" "Publisher" "JPM-FatigueGuard contributors"
  WriteRegStr SHCTX "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr SHCTX "${REGKEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegDWORD SHCTX "${REGKEY}" "NoModify" 1
  WriteRegDWORD SHCTX "${REGKEY}" "NoRepair" 1
  !insertmacro InstallStage "install_complete"
SectionEnd

Function un.onInit
  SetRegView 64
  SetShellVarContext current
  StrCpy $PathScope "User"
  ReadRegStr $0 HKLM "${REGKEY}" "InstallLocation"
  ${If} $0 == $INSTDIR
    UserInfo::GetAccountType
    Pop $0
    ${If} $0 != "Admin"
      ClearErrors
      ExecShell "runas" "$EXEPATH"
      ${If} ${Errors}
        MessageBox MB_OK|MB_ICONEXCLAMATION "La desinstalación global requiere permisos de administrador." /SD IDOK
        Abort
      ${EndIf}
      Quit
    ${EndIf}
    SetShellVarContext all
    StrCpy $PathScope "Machine"
  ${EndIf}
FunctionEnd

Section "Uninstall"
  !insertmacro InstallStage "uninstall_begin"
  nsExec::ExecToStack /TIMEOUT=20000 '"$INSTDIR\fatigueguard.exe" desktop --stop'
  Pop $0
  Pop $1
  ${If} $0 != 0
    SetErrorLevel 1
    MessageBox MB_OK|MB_ICONSTOP "No se pudo detener JPM-FatigueGuard. Cerralo desde la bandeja y reintentá." /SD IDOK
    Abort
  ${EndIf}
  nsExec::ExecToStack /TIMEOUT=20000 '"$INSTDIR\fatigueguard.exe" autostart disable'
  Pop $0
  Pop $1
  ${If} $0 != 0
    SetErrorLevel 1
    MessageBox MB_OK|MB_ICONSTOP "No se pudo detener JPM-FatigueGuard. Cerralo desde la bandeja y reintentá." /SD IDOK
    Abort
  ${EndIf}
  nsExec::ExecToStack /TIMEOUT=20000 '"$INSTDIR\fatigueguard.exe" daemon --stop'
  Pop $0
  Pop $1
  ${If} $0 != 0
    SetErrorLevel 1
    MessageBox MB_OK|MB_ICONSTOP "No se pudo detener JPM-FatigueGuard. Cerralo desde la bandeja y reintentá." /SD IDOK
    Abort
  ${EndIf}
  nsExec::ExecToStack /TIMEOUT=30000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NonInteractive -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\_internal\scripts\manage-path.ps1" -Action Remove -Directory "$INSTDIR" -Scope $PathScope'
  Pop $0
  Pop $1
  FileOpen $R8 "$INSTDIR\installer-progress.log" a
  FileWrite $R8 "uninstall_path_helper_exit=$0$\r$\n$1$\r$\n"
  FileClose $R8
  ${If} $0 != 0
    SetErrorLevel 1
    MessageBox MB_OK|MB_ICONEXCLAMATION "No se pudo quitar la entrada PATH. Los archivos se conservan para reintentar." /SD IDOK
    Abort
  ${EndIf}
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JPM-FatigueGuard"
  RMDir /r "$SMPROGRAMS\JPM-FatigueGuard"
  DeleteRegKey SHCTX "${REGKEY}"
  RMDir /r "$INSTDIR"
SectionEnd
