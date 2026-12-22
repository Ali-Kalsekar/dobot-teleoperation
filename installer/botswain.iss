; Compiled by build_installer.ps1. Per-user install, no admin rights: the app saves its settings, logs,
; datasets and programs next to its code, so its folder must be writable (not Program Files).
#define AppName "Botswain Dobot Controller"

[Setup]
AppId={{6E0B6C0E-6E0A-4C1B-9B0B-5B7C6D1C5A21}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Botswain
DefaultDirName={localappdata}\Programs\Botswain
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
LicenseFile={#Stage}\app\LICENSE
SetupIconFile=botswain.ico
UninstallDisplayIcon={app}\app\botswain.ico
UninstallDisplayName={#AppName}
AppMutex=BotswainRunning
OutputDir=dist
OutputBaseFilename=Botswain-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
WizardStyle=modern

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[InstallDelete]
; An upgrade replaces the code; settings, logs, data and programs stay.
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app\botswain"

[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\botswain_launcher.py"""; WorkingDir: "{app}\app"; IconFilename: "{app}\app\botswain.ico"; AppUserModelID: "Botswain.DobotController"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\botswain_launcher.py"""; WorkingDir: "{app}\app"; IconFilename: "{app}\app\botswain.ico"; AppUserModelID: "Botswain.DobotController"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\botswain_launcher.py"""; WorkingDir: "{app}\app"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent
