[Setup]
AppName=Desktop Organizer
AppVersion=1.0.0
DefaultDirName={autopf}\DesktopOrganizer
DefaultGroupName=Desktop Organizer
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=DesktopOrganizer-Setup
Compression=lzma
SolidCompression=yes
UninstallDisplayIcon={app}\DesktopOrganizer.exe

[Tasks]
Name: "autostart"; Description: "เปิดพร้อม Windows"; Flags: checkedonce

[Files]
Source: "..\dist\DesktopOrganizer.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Desktop Organizer"; Filename: "{app}\DesktopOrganizer.exe"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DesktopOrganizer"; ValueData: """{app}\DesktopOrganizer.exe"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\DesktopOrganizer.exe"; Description: "เปิด Desktop Organizer ตอนนี้"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/F /IM DesktopOrganizer.exe"; Flags: runhidden; RunOnceId: "KillApp"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  // Close a running copy (tray app) so the exe can be replaced.
  Exec('taskkill.exe', '/F /IM DesktopOrganizer.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(800);
  Result := '';
end;
