# mountpxf
A commandline script to mount the pixel foundry lab shared network folder to X:

## Overview
This script automates the process of mapping the lab's network directory and optionally creating a Windows Scheduled Task so the drive mounts automatically upon system startup (Personal) or user login (Lab).

## Prerequisites
- Windows 10/11
- Python 3.10+
- Box Drive installed and logged in

## Setup and Development

### 1. Initialize Virtual Environment
To ensure all dependencies are managed correctly, use the local
virtual environment:

```
# Activate the venv
.venv\Scripts\activate
```

### 2. Install Dependencies
This project uses pyinstaller for bundling and follows the PEP8 style guide.

```
pip install pyinstaller
```

### 3. Creating the Executable (.exe)
To bundle the script into a standalone executable for distribution:

Activate the .venv as shown above.

Run PyInstaller with the following flags:

```
pyinstaller --onefile mount_pxf.py
```
The resulting .exe will be located in the dist/ folder.

## Usage

### Changing Directory
Make sure to change the directory (below) for personal computer or
```
%USERPROFILE%/Box/PXF
```
to this for a lab machine
```
(drive-letter)/Box/PXF
```

------------------------------------------------------------------------------

### Basic Mounting
Mount the default Box path to the X: drive:
```
mount_drive.exe
```

### Specify a Custom Drive or Path
To use a different drive letter or point to a specific folder:
```
mount_drive.exe --drive Z: --box-dir "C:\Users\Name\Box\Custom_PXF"
```

### Lab Machine
Use the --lab flag for lab workstations. This sets the default path to
F:/Box/PXF and configures persistence to trigger at User Login rather than
System Startup.
```
mount_drive.exe --lab
```

### Enabling Persistence
To ensure the drive mounts automatically every time you start your computer,
use the --persistent flag.

    Note: This will trigger a Windows UAC prompt as it requires administrator
    privileges to register a Scheduled Task.
```
mount_drive.exe --persistent
```

### Unmounting
To remove the virtual drive mapping:
```
mount_drive.exe --unmount --drive X:
```

## Options Summary
| Option | Description | Default |
| :--- | :--- | :--- |
| `--pxf-dir <path>` | Allows users to set a custom path | C:/Userws/Username/Box/PXF |
| `--drive <drive>` | Allows user to set a custom drive letter for mounting | X: |
| `--lab` | Sets path to lab-specific directory | False |
| `--persistent` | Registers a Windows Scheduled Task | False |
| `--unpersist` | Deletes the automation task in task scheduler | False |
| `--unmount` | Unmounts the default or the specified mounted path | False |

    Note: --unmount flag is supposed to be used as a standalone command and if you wish to unmount a drive other from the default X:, use the --drive flag