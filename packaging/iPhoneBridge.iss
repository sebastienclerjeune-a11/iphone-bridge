; Inno Setup script for iPhoneBridge.
; Build with scripts\build_exe.ps1 (it passes /DAppVersion=<version>).
; Requires Inno Setup 6 (free): https://jrsoftware.org/isinfo.php

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

#define AppName "iPhoneBridge"
#define AppPublisher "iPhoneBridge"
#define AppExeName "iPhoneBridge.exe"
#define ProjectRoot ".."

[Setup]
AppId={{9C2F6B4E-7F3A-4B5C-8D1E-2A6B9C0D4E71}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
VersionInfoVersion={#AppVersion}.0
VersionInfoDescription={#AppName} Setup
VersionInfoCompany={#AppPublisher}
VersionInfoCopyright=Copyright (c) 2026 iPhoneBridge
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir={#ProjectRoot}\release
OutputBaseFilename=iPhoneBridge-Setup
SetupIconFile={#ProjectRoot}\assets\iPhoneBridge.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#ProjectRoot}\dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#ProjectRoot}\release\README.txt"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "{#ProjectRoot}\assets\iPhoneBridge.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
