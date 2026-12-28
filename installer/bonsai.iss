; BonsAI — Single-file Multilingual Inno Setup Installer (Windows)
; Compile with Inno Setup 6:
;   iscc installer\bonsai.iss
;   iscc /DMyAppVersion=0.2.4-beta.1 installer\bonsai.iss
;
; Produces: dist\installer\BonsAI-Setup.exe
; Writes the selected BCP-47 language to {localappdata}\BonsAI\settings.json
; so BonsAI adopts that language automatically on first launch.

#ifndef MyAppVersion
  #define MyAppVersion "0.2.12-beta.10"
#endif
#ifndef MyAppChannel
  #define MyAppChannel "stable"
#endif
#if MyAppChannel == "beta"
  #define MyAppName "BonsAI Beta"
  #define MyAppId "{{C4E8B912-6A1D-4E5B-8F33-9A2D4C7E5B22}"
  #define MyAppExeName "BonsAI Beta.exe"
  #define MyDataDir "BonsAI-Beta"
  #define MyOutputBase "BonsAI-Beta-Setup"
  #define MySetupIcon "..\assets\brand\bonsai-icon-beta.ico"
#else
  #define MyAppName "BonsAI"
  #define MyAppId "{{B9D3A240-7E3F-4F2B-9A21-6E0C5B9E4A11}"
  #define MyAppExeName "BonsAI.exe"
  #define MyDataDir "BonsAI"
  #define MyOutputBase "BonsAI-Setup"
  #define MySetupIcon "..\assets\brand\bonsai-icon.ico"
#endif
#define MyAppPublisher "BonsAI Local AI"
#define MyAppURL "https://github.com/AntonelloManenti/BonsAI"

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/releases
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Per-user installation: no administrator prompt required and smooth in-place updates
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\installer
OutputBaseFilename={#MyOutputBase}
SetupIconFile={#MySetupIcon}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName},0
ShowLanguageDialog=yes
; Smooth in-place upgrade: automatically close running BonsAI.exe instances
CloseApplications=yes
CloseApplicationsFilter={#MyAppExeName}
RestartApplications=no

[Languages]
; English is the default fallback language
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "chinesesimplified"; MessagesFile: "languages\ChineseSimplified.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "hindi"; MessagesFile: "languages\Hindi.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\{#MyAppName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; English (en.json) is always bundled inside the app.
; Install an additional language pack ONLY if the user chose that language in Setup.
Source: "..\theme\i18n\it.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('it')
Source: "..\theme\i18n\es.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('es')
Source: "..\theme\i18n\fr.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('fr')
Source: "..\theme\i18n\de.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('de')
Source: "..\theme\i18n\pt.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('pt')
Source: "..\theme\i18n\ar.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('ar')
Source: "..\theme\i18n\zh.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('zh')
Source: "..\theme\i18n\ja.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('ja')
Source: "..\theme\i18n\ko.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('ko')
Source: "..\theme\i18n\hi.json"; DestDir: "{localappdata}\{#MyDataDir}\i18n"; Flags: ignoreversion; Check: IsSelectedLang('hi')

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Interactive finish-page option to launch BonsAI immediately
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
; Silent auto-updater relaunch (runs on silent updates with /launch=1 or any silent install)
Filename: "{app}\{#MyAppExeName}"; Flags: nowait postinstall; Check: ShouldLaunchAfterSilentUpdate

[Code]
function ShouldLaunchAfterSilentUpdate(): Boolean;
begin
  Result := WizardSilent;
end;

function MapLangToBcp47(LangName: string): string;
begin
  if LangName = 'italian' then Result := 'it'
  else if LangName = 'spanish' then Result := 'es'
  else if LangName = 'french' then Result := 'fr'
  else if LangName = 'german' then Result := 'de'
  else if LangName = 'portuguese' then Result := 'pt'
  else if LangName = 'arabic' then Result := 'ar'
  else if LangName = 'chinesesimplified' then Result := 'zh'
  else if LangName = 'japanese' then Result := 'ja'
  else if LangName = 'korean' then Result := 'ko'
  else if LangName = 'hindi' then Result := 'hi'
  else Result := 'en';
end;

function IsSelectedLang(LangCode: string): Boolean;
begin
  Result := (not WizardSilent) and (MapLangToBcp47(ActiveLanguage) = LangCode);
end;

procedure WriteLanguageSetting(CfgFile: string; LangCode: string);
var
  Existing: AnsiString;
  Text: string;
  KeyPos: Integer;
  ColonPos: Integer;
  StartQuote: Integer;
  EndQuote: Integer;
  Updated: string;
begin
  if FileExists(CfgFile) and LoadStringFromFile(CfgFile, Existing) then
  begin
    Text := string(Existing);
    KeyPos := Pos('"language"', Text);
    if KeyPos > 0 then
    begin
      ColonPos := Pos(':', Copy(Text, KeyPos + 10, Length(Text)));
      if ColonPos > 0 then
      begin
        ColonPos := KeyPos + 9 + ColonPos;
        StartQuote := Pos('"', Copy(Text, ColonPos + 1, Length(Text)));
        if StartQuote > 0 then
        begin
          StartQuote := ColonPos + StartQuote;
          EndQuote := Pos('"', Copy(Text, StartQuote + 1, Length(Text)));
          if EndQuote > 0 then
          begin
            EndQuote := StartQuote + EndQuote;
            Updated := Copy(Text, 1, StartQuote) + LangCode + Copy(Text, EndQuote, Length(Text));
            SaveStringToFile(CfgFile, Updated, False);
            Exit;
          end;
        end;
      end;
    end;
    { Preserve existing settings when upgrading if language key is missing }
    if Pos('}', Text) > 0 then
      Exit;
  end;

  Updated := '{' + #13#10 + '  "language": "' + LangCode + '"' + #13#10 + '}' + #13#10;
  SaveStringToFile(CfgFile, Updated, False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  CfgDir: string;
  CfgFile: string;
  LangCode: string;
begin
  if CurStep = ssPostInstall then
  begin
    CfgDir := ExpandConstant('{localappdata}\{#MyDataDir}');
    ForceDirectories(CfgDir);
    CfgFile := CfgDir + '\settings.json';
    LangCode := MapLangToBcp47(ActiveLanguage);
    { During silent in-place updates, keep the user's already-configured settings.json }
    if (not WizardSilent) or (not FileExists(CfgFile)) then
      WriteLanguageSetting(CfgFile, LangCode);
  end;
end;
