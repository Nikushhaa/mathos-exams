; Inno Setup script — per-user installer with Desktop + Start-menu shortcuts.
; Requires Inno Setup 6 (https://jrsoftware.org/isinfo.php). build_windows.bat calls it automatically
; if ISCC.exe is found. User progress lives in %APPDATA%\MathOS and is NEVER touched by
; install, upgrade or uninstall.

#define AppName "MathOS"
#define AppVersion "1.24.0"

[Setup]
AppId={{6E3B2D4A-6C1F-4E7A-9B0D-5A4F2C8E1D73}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Nikoloz Nakashidze
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=MathOS-Setup-{#AppVersion}
SetupIconFile=assets\mathos.ico
UninstallDisplayIcon={app}\MathOS.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
; an open MathOS window is closed before files are replaced (upgrade in place keeps the same AppId)
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#AppVersion}

[Tasks]
Name: "desktopicon"; Description: "დესკტოპზე ხატულის შექმნა"; Flags: checkedonce

[Files]
Source: "..\dist\MathOS\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\MathOS.exe"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\MathOS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MathOS.exe"; Description: "MathOS-ის გაშვება"; Flags: nowait postinstall skipifsilent

[Code]
{ MathOS draws its window with Microsoft Edge WebView2 (built into Windows 11 and current Windows 10).
  If the runtime is missing the app still works — it opens in the default browser — but we tell the user. }
function WebView2Installed(): Boolean;
var
  Version: String;
begin
  Result :=
    RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) or
    RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) or
    RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version);
  Result := Result and (Version <> '') and (Version <> '0.0.0.0');
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  if not WebView2Installed() then
    MsgBox('Microsoft Edge WebView2 Runtime ვერ მოიძებნა.' + #13#10 +
           'MathOS მაინც იმუშავებს (გაიხსნება ბრაუზერში), მაგრამ საკუთარი ფანჯრისთვის დააყენე WebView2:' + #13#10 +
           'https://developer.microsoft.com/microsoft-edge/webview2/', mbInformation, MB_OK);
end;
