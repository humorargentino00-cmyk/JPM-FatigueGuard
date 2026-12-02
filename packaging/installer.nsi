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

!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\JPM-FatigueGuard"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
Page custom ScopePage ScopeLeave
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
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
      MessageBox MB_OK|MB_ICONEXCLAMATION "La instalación global requiere permisos de administrador."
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
    MessageBox MB_OK|MB_ICONSTOP "Se requiere Windows 10/11 de 64 bits."
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "Se requiere Windows 10/11."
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
      MessageBox MB_OK|MB_ICONEXCLAMATION "Cerrá la interfaz anterior de JPM-FatigueGuard antes de actualizar."
      Abort
    ${EndIf}
  ${EndIf}
  SetOutPath "$INSTDIR"
  File /r "..\dist\JPM-FatigueGuard\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  StrCpy $PathScope "User"
  ${If} $GlobalInstall == "1"
    StrCpy $PathScope "Machine"
  ${EndIf}
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\_internal\scripts\manage-path.ps1" -Action Add -Directory "$INSTDIR" -Scope $PathScope' $0
  ${If} $0 != 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "La instalación no pudo actualizar PATH. Usá la ruta completa del ejecutable."
  ${EndIf}
  CreateDirectory "$SMPROGRAMS\JPM-FatigueGuard"
  Delete "$SMPROGRAMS\JPM-FatigueGuard\JPM-FatigueGuard.lnk"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JPM-FatigueGuard"
  CreateShortcut "$SMPROGRAMS\JPM-FatigueGuard\Estado.lnk" "$INSTDIR\fatigueguard.exe" "status"
  CreateShortcut "$SMPROGRAMS\JPM-FatigueGuard\Desinstalar.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr SHCTX "${REGKEY}" "DisplayName" "JPM-FatigueGuard"
  WriteRegStr SHCTX "${REGKEY}" "DisplayVersion" "1.1.0"
  WriteRegStr SHCTX "${REGKEY}" "Publisher" "JPM-FatigueGuard contributors"
  WriteRegStr SHCTX "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr SHCTX "${REGKEY}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegDWORD SHCTX "${REGKEY}" "NoModify" 1
  WriteRegDWORD SHCTX "${REGKEY}" "NoRepair" 1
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
        MessageBox MB_OK|MB_ICONEXCLAMATION "La desinstalación global requiere permisos de administrador."
        Abort
      ${EndIf}
      Quit
    ${EndIf}
    SetShellVarContext all
    StrCpy $PathScope "Machine"
  ${EndIf}
FunctionEnd

Section "Uninstall"
  ExecWait '"$INSTDIR\fatigueguard.exe" autostart disable' $0
  ExecWait '"$INSTDIR\fatigueguard.exe" daemon --stop' $0
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\_internal\scripts\manage-path.ps1" -Action Remove -Directory "$INSTDIR" -Scope $PathScope' $0
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JPM-FatigueGuard"
  RMDir /r "$SMPROGRAMS\JPM-FatigueGuard"
  DeleteRegKey SHCTX "${REGKEY}"
  RMDir /r "$INSTDIR"
SectionEnd
