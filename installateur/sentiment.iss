; Installateur Windows de sentiment-app (Inno Setup 6).
; Compile par build_installateur.ps1, qui passe /DAppVersion=... et /DSourceDir=...

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "build\app"
#endif

[Setup]
; Identifiant fixe : une version 1.0.1 installee par-dessus remplace la 1.0.0
AppId={{8F3C2A51-6D4B-4E8A-9C21-5B7E0D1F4A36}
AppName=sentiment-app
AppVersion={#AppVersion}
AppVerName=sentiment-app {#AppVersion}
AppPublisher=A. Larhlimi
; Pour l'utilisateur courant, sans droits administrateur
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\sentiment-app
DefaultGroupName=sentiment-app
DisableProgramGroupPage=yes
OutputBaseFilename=sentiment-app-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
WizardStyle=modern
UninstallDisplayName=sentiment-app {#AppVersion}

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "ajoutpath"; Description: "Ajouter la commande sentiment au PATH (recommande)"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Analyser un avis"; Filename: "{cmd}"; Parameters: "/k ""{app}\sentiment.cmd"" --help"; WorkingDir: "{userdocs}"
Name: "{group}\Lisez-moi"; Filename: "{app}\LISEZMOI.txt"
Name: "{group}\Desinstaller sentiment-app"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: ajoutpath; Check: DossierAbsentDuPath(ExpandConstant('{app}'))

[UninstallDelete]
; les __pycache__ crees au premier lancement
Type: filesandordirs; Name: "{app}"

[Code]
function DossierAbsentDuPath(Dossier: string): Boolean;
var
  Actuel: string;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Actuel) then
    Result := True
  else
    Result := Pos(';' + Uppercase(Dossier) + ';', ';' + Uppercase(Actuel) + ';') = 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Actuel, Dossier: string;
  P: Integer;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Dossier := ExpandConstant('{app}');
    if RegQueryStringValue(HKCU, 'Environment', 'Path', Actuel) then
    begin
      P := Pos(';' + Uppercase(Dossier), Uppercase(Actuel));
      if P > 0 then
      begin
        Delete(Actuel, P, Length(Dossier) + 1);
        RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Actuel);
      end;
    end;
  end;
end;
