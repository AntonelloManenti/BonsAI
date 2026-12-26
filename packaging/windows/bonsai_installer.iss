; BonsAI — Inno Setup Installer Script (Windows)
; Compilabile con Inno Setup 6 (iscc packaging\windows\bonsai_installer.iss)

#define MyAppName "BonsAI"
#define MyAppVersion "0.2.3-beta.1"
#define MyAppPublisher "BonsAI Local AI"
#define MyAppExeName "BonsAI.exe"

[Setup]
AppId={{B9D3A240-7E3F-4F2B-9A21-6E0C5B9E4A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\dist\installer
OutputBaseFilename=BonsAI-Setup-{#MyAppVersion}
SetupIconFile=..\..\assets\brand\bonsai.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crea un'icona sul Desktop"; GroupDescription: "Collegamenti:"

[Files]
Source: "..\..\dist\BonsAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Avvia {#MyAppName}"; Flags: nowait postinstall skipifsilent
