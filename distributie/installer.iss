; Installer Windows pentru EcoRoute Dispatcher (Inno Setup 6).
; Rulat de construieste.ps1 după PyInstaller:  ISCC /DAppVersion=0.1.0 distributie\installer.iss
; Rezultat: distributie\dist\EcoRoute-Dispatcher-<versiune>-Setup.exe

#define AppName "EcoRoute Dispatcher"
#define AppExe "EcoRoute Dispatcher.exe"
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Identificatorul aplicației: rămâne același între versiuni, ca actualizările să înlocuiască instalarea veche.
AppId={{8F3C2A51-6B1E-4C77-9A2D-5E0B7D4C1A90}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=EcoSpeed Courier
AppPublisherURL=https://github.com/dankad06/Proiect-P3
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Se instalează fără drepturi de administrator (în profilul utilizatorului); se poate alege și „pentru toți”.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=EcoRoute-Dispatcher-{#AppVersion}-Setup
SetupIconFile=generat\ecoroute.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\{#AppName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
