; BonsAI — Multilingual Inno Setup Installer Script (Windows)
; Compilable with Inno Setup 6: iscc packaging\windows\bonsai_installer.iss
; Writes selected BCP-47 language to {localappdata}\BonsAI\settings.json for Setup -> App handoff.

#define MyAppName "BonsAI"
#define MyAppVersion "0.2.4-beta.1"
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
ShowLanguageDialog=yes

[Languages]
; English is the default fallback language
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\..\dist\BonsAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
function MapLangToBcp47(LangName: string): string;
begin
  if LangName = 'italian' then Result := 'it'
  else if LangName = 'spanish' then Result := 'es'
  else if LangName = 'french' then Result := 'fr'
  else if LangName = 'german' then Result := 'de'
  else if LangName = 'portuguese' then Result := 'pt'
  else if LangName = 'arabic' then Result := 'ar'
  else if LangName = 'japanese' then Result := 'ja'
  else if LangName = 'korean' then Result := 'ko'
  else Result := 'en';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  CfgDir: string;
  CfgFile: string;
  LangCode: string;
  JsonText: string;
begin
  if CurStep = ssPostInstall then
  begin
    CfgDir := ExpandConstant('{localappdata}\BonsAI');
    ForceDirectories(CfgDir);
    CfgFile := CfgDir + '\settings.json';
    LangCode := MapLangToBcp47(ActiveLanguage);
    JsonText := '{' + #13#10 + '  "language": "' + LangCode + '"' + #13#10 + '}' + #13#10;
    SaveStringToFile(CfgFile, JsonText, False);
  end;
end;
