; Inno Setup 6 script for PROJ PC-only installer.
; Build via scripts/build_desktop.py --installer or directly:
;   ISCC.exe /DAppVersion=1.0.0 packaging\PROJ.iss

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

#ifndef OneFile
  #define OneFile 0
#endif

#define AppName "PROJ"
#define AppExeName "PROJ.exe"
#define AppPublisher "УО «БГЭУ» — Кафедра «Экономика АПК и природопользования»"
#define AppIdGuid "{{7B7C5B20-3E2A-4E8F-9C1D-2A6E8F4B1C55}"

[Setup]
AppId={#AppIdGuid}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist_installer
OutputBaseFilename=PROJ-Setup-{#AppVersion}
SetupIconFile=icons\PROJ.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
#if OneFile == 1
Source: "..\dist\PROJ.exe"; DestDir: "{app}"; Flags: ignoreversion
#else
Source: "..\dist\PROJ\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
