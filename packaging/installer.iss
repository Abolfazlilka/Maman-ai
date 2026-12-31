[Setup]
AppId=Abolfazlilka.MamanAI
AppName=Maman AI
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\MamanAI
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=..\dist
OutputBaseFilename=MamanAI-{#Version}-Windows-x64-setup
SetupIconFile=..\assets\maman.ico
UninstallDisplayIcon={app}\MamanAI.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\dist\MamanAI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Maman AI"; Filename: "{app}\MamanAI.exe"

[UninstallDelete]
Type: files; Name: "{app}\portable.flag"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command: String;
begin
  if CurUninstallStep = usUninstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'MamanAI', Command) then
      if Pos(ExpandConstant('{app}\MamanAI.exe'), Command) > 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'MamanAI');
end;
